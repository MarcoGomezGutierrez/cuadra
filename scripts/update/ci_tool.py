#!/usr/bin/env python3
"""CI tool for the signed updates. It runs in the workflows, with the CI key in the environment variable UPDATE_SIGNING_KEY.

    ci_tool.py add-release --dir METADATA --version v2.2.0 [--allow-prerelease] BUNDLE...
    ci_tool.py renew --dir METADATA
    ci_tool.py check-expiry --dir METADATA --repo OWNER/NAME [--channel prod|test] [--mention LOGIN]

It can only do what the CI key may do: sign targets, snapshot and timestamp. It cannot touch the root, which is signed by
the owner (see docs/key-rotation.md). Before signing it checks that the key is the one the published root lists, so a
wrong or revoked key fails here with a clear message instead of publishing metadata no app would accept.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Callable

import tufkit

from app.integrations.update.layout import LATEST, parse_latest
from app.utils.versions import is_newer, is_prerelease, normalize

KEY_VARIABLE = "UPDATE_SIGNING_KEY"
THRESHOLDS = (60, 30, 14, 7)
GUIDE = "docs/key-rotation.md"
COMMAND = "uv run --with-requirements backend/requirements.txt python scripts/update/owner_tool.py rotate"
# What each channel is, so a warning says which keys it is about and who is affected.
CHANNELS = {
    "prod": ("PRODUCTION", "", "This is the **production** channel: the one real users receive their updates from."),
    "test": ("TEST", " --channel test", "This is the **test** channel, used only by pre-releases (for example v1.2.3-rc1). Real users are not affected. "
             "If the tests are over, delete the test channel instead of renewing it (see docs/key-rotation.md)."),
}


class ToolError(Exception):
    """A problem to show without a traceback."""


def ci_signer(environment: dict[str, str], directory: Path):
    text = environment.get(KEY_VARIABLE, "")
    if not text:
        raise ToolError(f"{KEY_VARIABLE} is not set. The signing key is a repository secret, available only to the release and update-metadata workflows.")
    try:
        signer = tufkit.signer_from_text(text)
    except ValueError as error:
        raise ToolError(f"{KEY_VARIABLE} is not a Cuadra key.") from error
    root = tufkit.load(directory, "root").signed
    if any(tufkit.key_id(signer) not in root.roles[role].keyids for role in ("targets", "snapshot", "timestamp")):
        raise ToolError("The CI key is not the one the published root lists (it was rotated or revoked). "
                        "Run `rotate` from the owner's computer; see docs/key-rotation.md.")
    return signer


def cmd_add_release(args: argparse.Namespace, environment: dict[str, str], out: Callable[[str], None]) -> int:
    directory = Path(args.dir)
    version = normalize(args.version)
    if is_prerelease(version) and not args.allow_prerelease:
        raise ToolError(f"{version} is a prerelease and never becomes the latest version.")
    bundles = {Path(path).name: Path(path) for path in args.bundles}
    missing = [name for name, path in bundles.items() if not path.is_file()]
    if missing or not bundles:
        raise ToolError(f"Bundle files not found: {', '.join(missing) or '(none given)'}")
    targets = tufkit.load(directory, "targets").signed.targets
    if LATEST in targets:
        current = parse_latest(_latest_content(directory, targets[LATEST]), allow_prerelease=True)
        if is_newer(current, version):
            raise ToolError(f"The latest published version is {current}, which is newer than {version}.")
    signer = ci_signer(environment, directory)
    tufkit.add_release(directory, signer, version, bundles, days=_days(args))
    out(f"Added {version}: {', '.join(sorted(bundles))}")
    return 0


def _latest_content(directory: Path, target) -> bytes:
    return (directory / "targets" / f"{target.hashes['sha256']}.{LATEST}").read_bytes()


def cmd_renew(args: argparse.Namespace, environment: dict[str, str], out: Callable[[str], None]) -> int:
    directory = Path(args.dir)
    tufkit.renew(directory, ci_signer(environment, directory), days=_days(args))
    for role, info in tufkit.status(directory).items():
        out(f"{role:<10} version {info['version']:<4} expires {info['expires']:%Y-%m-%d}")
    return 0


class Issues:
    """Where the expiry warnings go. The real one is GitHub issues; the tests use a fake."""

    def exists(self, title: str) -> bool:
        raise NotImplementedError

    def create(self, title: str, body: str) -> None:
        raise NotImplementedError


class GitHubIssues(Issues):
    def __init__(self, repo: str):
        self.repo = repo

    def exists(self, title: str) -> bool:
        found = subprocess.run(["gh", "issue", "list", "--repo", self.repo, "--state", "all", "--search", f'"{title}" in:title',
                                "--json", "title", "--limit", "50"], capture_output=True, text=True, check=True)
        return any(item["title"] == title for item in json.loads(found.stdout))

    def create(self, title: str, body: str) -> None:
        subprocess.run(["gh", "issue", "create", "--repo", self.repo, "--title", title, "--body", body], check=True, capture_output=True, text=True)


def due_threshold(days_left: float, thresholds: tuple[int, ...] = THRESHOLDS) -> int | None:
    """The smallest threshold the root is within, or None while it is farther away than all of them."""
    inside = [t for t in thresholds if days_left <= t]
    return min(inside) if inside else None


def _warning(title: str, detail: str, repo: str, mention: str, channel: str) -> tuple[str, str]:
    label, flag, what = CHANNELS[channel]
    guide = f"https://github.com/{repo}/blob/HEAD/{GUIDE}"
    who = f"@{mention} " if mention else ""
    return (f"Update metadata ({label} channel): {title}",
            f"{who}{detail}\n\n{what}\n\nHow to do it, step by step: {guide}\n\nThe command, from the repository folder:\n\n```\n{COMMAND}{flag}\n```\n")


def cmd_check_expiry(args: argparse.Namespace, issues: Issues, out: Callable[[str], None]) -> int:
    """Opens one issue per threshold crossed (never twice for the same root version) and fails when it is urgent."""
    status = tufkit.status(Path(args.dir))
    thresholds = tuple(sorted(args.thresholds))
    root = status["root"]
    failing = False
    for role in ("timestamp", "snapshot", "targets"):
        if status[role]["days_left"] < 0:
            failing = True
            title, body = _warning("the short expiries are not being renewed",
                                   f"The {role} metadata has expired, so apps cannot check for updates. The daily renewal in "
                                   "`update-metadata.yml` is not running (GitHub disables scheduled workflows after 60 days "
                                   "without activity), or its signing key was rotated without updating the secret.", args.repo, args.mention, args.channel)
            if not issues.exists(title):
                issues.create(title, body)
            out(f"{role} has expired")
            break
    threshold = due_threshold(root["days_left"], thresholds)
    out(f"[{args.channel}] root v{root['version']} expires in {root['days_left']:.0f} days")
    if threshold is not None:
        expired = root["days_left"] < 0
        title, body = _warning(
            f"the root has EXPIRED (root v{root['version']})" if expired
            else f"the root expires within {threshold} days (root v{root['version']})",
            "Apps stop updating when the root expires (nothing unverified is ever installed). Renew it before that date."
            if not expired else "Apps can no longer check for updates until the root is renewed.", args.repo, args.mention, args.channel)
        if not issues.exists(title):
            issues.create(title, body)
            out(f"Opened: {title}")
        failing = failing or threshold <= min(thresholds)
    return 2 if failing else 0


def _days(args: argparse.Namespace) -> dict[str, int]:
    days = {}
    for item in args.days:
        role, _, number = item.partition("=")
        if role not in tufkit.DAYS or not number.lstrip("-").isdigit():
            raise ToolError(f"--days wants role=number, with role one of {', '.join(tufkit.DAYS)}: {item!r}")
        days[role] = int(number)
    return days


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("add-release", "renew", "check-expiry"):
        command = sub.add_parser(name)
        command.add_argument("--dir", required=True, help="folder with the published metadata")
        command.add_argument("--days", action="append", default=[], metavar="ROLE=N", help="expiry in days of a role (the test channel)")
    sub.choices["add-release"].add_argument("--version", required=True)
    sub.choices["add-release"].add_argument("--allow-prerelease", action="store_true", help="the test channel only")
    sub.choices["add-release"].add_argument("bundles", nargs="+")
    sub.choices["check-expiry"].add_argument("--repo", required=True)
    sub.choices["check-expiry"].add_argument("--mention", default="")
    sub.choices["check-expiry"].add_argument("--channel", choices=list(CHANNELS), default="prod", help="which channel the metadata belongs to; it goes in the warning")
    sub.choices["check-expiry"].add_argument("--thresholds", type=lambda text: [int(x) for x in text.split(",")], default=list(THRESHOLDS))
    return parser


def main(argv: list[str] | None = None, *, environment: dict[str, str] | None = None, issues: Issues | None = None,
         out: Callable[[str], None] = print) -> int:
    args = build_parser().parse_args(argv)
    environment = os.environ if environment is None else environment
    try:
        if args.command == "add-release":
            return cmd_add_release(args, environment, out)
        if args.command == "renew":
            return cmd_renew(args, environment, out)
        return cmd_check_expiry(args, issues or GitHubIssues(args.repo), out)
    except ToolError as error:
        out(f"error: {error}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
