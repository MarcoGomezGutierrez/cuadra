#!/usr/bin/env python3
"""Owner tool for the signed updates. It runs on the owner's computer, never in CI.

    uv run --with-requirements backend/requirements.txt python scripts/update/owner_tool.py <command>

Commands: init, status, rotate, revoke-ci-key, rotate-root. The guide is docs/key-rotation.md.

Keys: a key is typed or pasted with hidden input, never taken as an argument (arguments stay in the shell history),
never written to disk and never printed, except the new root key, shown once by `init` and `rotate-root` so it can be
saved in a password manager (the tool then makes the owner paste it back and checks that it signs). The CI key is
created here and goes straight to the repository secret; it is never shown.
"""
from __future__ import annotations

import argparse
import getpass
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import tufkit
from tuf.api.metadata import Metadata

REPO_ROOT = Path(__file__).resolve().parents[2]
ATTEMPTS = 3


@dataclass(frozen=True)
class Channel:
    name: str
    branch: str       # where the metadata is published
    secret: str       # repository secret that holds the CI key
    root_file: str    # the first root, shipped inside the app (public)


CHANNELS = {
    "prod": Channel("prod", "update-metadata", "UPDATE_SIGNING_KEY", "backend/app/constants/update_root.json"),
    "test": Channel("test", "update-metadata-test", "UPDATE_SIGNING_KEY_TEST", "backend/app/constants/update_root_test.json"),
}


class ToolError(Exception):
    """A problem the owner can understand and fix; shown without a traceback."""


class Publisher:
    """Where the metadata and the CI key go. The real one is GitHub; the tests use a fake."""

    def fetch(self) -> Path:
        raise NotImplementedError

    def publish(self, directory: Path, message: str) -> None:
        raise NotImplementedError

    def set_secret(self, value: str) -> None:
        raise NotImplementedError


def _run(*command: str, cwd: Path | None = None, stdin: str | None = None) -> str:
    result = subprocess.run(command, cwd=cwd, input=stdin, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise ToolError(f"`{' '.join(command[:3])}` failed: {result.stderr.strip() or result.stdout.strip()}")
    return result.stdout


class GitHubPublisher(Publisher):
    """The metadata lives in a branch with one commit (the history is replaced each time so it does not grow)."""

    def __init__(self, channel: Channel, repo_dir: Path = REPO_ROOT):
        self.channel = channel
        self.repo_dir = repo_dir
        self.remote = _run("git", "remote", "get-url", "origin", cwd=repo_dir).strip()

    def fetch(self) -> Path:
        target = Path(tempfile.mkdtemp(prefix="cuadra-update-")) / "metadata"
        found = subprocess.run(["git", "clone", "--quiet", "--depth", "1", "--branch", self.channel.branch, self.remote, str(target)],
                               capture_output=True, text=True, check=False)
        if found.returncode != 0:
            target.mkdir(parents=True)  # the branch does not exist yet
        return target

    def publish(self, directory: Path, message: str) -> None:
        stage = Path(tempfile.mkdtemp(prefix="cuadra-update-")) / "stage"
        shutil.copytree(directory, stage, ignore=shutil.ignore_patterns(".git"))
        _run("git", "init", "--quiet", "-b", self.channel.branch, cwd=stage)
        _run("git", "add", "-A", cwd=stage)
        _run("git", "commit", "--quiet", "-m", message, cwd=stage)
        _run("git", "push", "--quiet", "--force", self.remote, f"HEAD:refs/heads/{self.channel.branch}", cwd=stage)

    def set_secret(self, value: str) -> None:
        _run("gh", "secret", "set", self.channel.secret, stdin=value, cwd=self.repo_dir)


@dataclass
class Context:
    channel: Channel
    publisher: Publisher
    ask: Callable[[str], str]
    out: Callable[[str], None]
    repo_dir: Path
    days: dict[str, int]


def _current_root(directory: Path) -> Metadata:
    if tufkit.latest_version(directory, "root") == 0:
        raise ToolError("There is no published root yet. Run `init` first.")
    return Metadata.from_bytes(tufkit.root_bytes(directory))


def _ask_key(ctx: Context, prompt: str, wanted: str | None = None):
    """Asks for a key with hidden input until it reads, and, when `wanted` is given, until it is that key."""
    for _ in range(ATTEMPTS):
        try:
            signer = tufkit.signer_from_text(ctx.ask(prompt))
        except ValueError:
            ctx.out("That is not a Cuadra key. Copy the whole line, starting with cuadra-key-1:")
            continue
        if wanted is None or tufkit.check_signs(signer, wanted):
            return signer
        ctx.out("That key is not the root key listed in the published root.")
    raise ToolError("Could not read the key. Nothing was changed.")


def _show_new_root_key(ctx: Context, signer) -> None:
    """The only place a key is printed: once, to be saved in the password manager, and checked by pasting it back."""
    ctx.out("\nThe new ROOT KEY. Save it now in a secure note in your password manager:\n")
    ctx.out(f"    {tufkit.signer_to_text(signer)}\n")
    ctx.out("Only the line above is needed. It is not saved anywhere else and cannot be shown again.")
    ctx.out("Now copy it back FROM the password manager to check the copy works.")
    _ask_key(ctx, "Paste the root key (input hidden): ", tufkit.key_id(signer))
    ctx.out("The copy works.\n")


def _root_listed_key(root: Metadata) -> str:
    return root.signed.roles["root"].keyids[0]


def cmd_init(ctx: Context, args: argparse.Namespace) -> None:
    root_file = ctx.repo_dir / ctx.channel.root_file
    generation = 1
    if root_file.exists():
        if not args.start_over:
            raise ToolError(f"{ctx.channel.root_file} already exists. Use `rotate` to renew. Only if the root key is LOST, "
                            "start again with `init --start-over`: every user must then reinstall once.")
        generation = tufkit.generation(Metadata.from_bytes(root_file.read_bytes())) + 1
    published = ctx.publisher.fetch()
    if tufkit.latest_version(published, "root") and not args.start_over:
        raise ToolError(f"Branch {ctx.channel.branch} already has metadata. Use `rotate`, or `init --start-over`.")
    root_key, ci_key = tufkit.new_signer(), tufkit.new_signer()
    _show_new_root_key(ctx, root_key)
    work = Path(tempfile.mkdtemp(prefix="cuadra-update-")) / "metadata"
    tufkit.init_repo(work, tufkit.new_root(root_key, ci_key, days=ctx.days.get("root", tufkit.DAYS["root"]), generation_number=generation),
                     ci_key, days=ctx.days)
    ctx.publisher.set_secret(tufkit.signer_to_text(ci_key))
    ctx.publisher.publish(work, "Publish the first update metadata")
    root_file.parent.mkdir(parents=True, exist_ok=True)
    root_file.write_bytes(tufkit.root_bytes(work, 1))
    ctx.out(f"Done. Commit {ctx.channel.root_file} (it is public). The CI key was stored as the secret {ctx.channel.secret}.")


def cmd_rotate(ctx: Context, args: argparse.Namespace, revoke: bool = False) -> None:
    work = ctx.publisher.fetch()
    previous = _current_root(work)
    root_key = _ask_key(ctx, "Paste the root key (input hidden): ", _root_listed_key(previous))
    new_ci = tufkit.new_signer()
    root = tufkit.next_root(previous, root_key, new_ci, days=ctx.days.get("root", tufkit.DAYS["root"]))
    ctx.publisher.set_secret(tufkit.signer_to_text(new_ci))
    tufkit.publish_root(work, root, new_ci, days=ctx.days)
    ctx.publisher.publish(work, f"Root version {root.signed.version}: new CI key" + (" (revocation)" if revoke else ""))
    _report(ctx, work, "The leaked CI key no longer works." if revoke else "Renewed.")


def cmd_revoke(ctx: Context, args: argparse.Namespace) -> None:
    cmd_rotate(ctx, args, revoke=True)


def cmd_rotate_root(ctx: Context, args: argparse.Namespace) -> None:
    work = ctx.publisher.fetch()
    previous = _current_root(work)
    old_key = _ask_key(ctx, "Paste the CURRENT root key (input hidden): ", _root_listed_key(previous))
    new_key, new_ci = tufkit.new_signer(), tufkit.new_signer()
    _show_new_root_key(ctx, new_key)
    root = tufkit.next_root(previous, old_key, new_ci, new_root_signer=new_key, days=ctx.days.get("root", tufkit.DAYS["root"]))
    ctx.publisher.set_secret(tufkit.signer_to_text(new_ci))
    tufkit.publish_root(work, root, new_ci, days=ctx.days)
    ctx.publisher.publish(work, f"Root version {root.signed.version}: new root key")
    _report(ctx, work, "The root key was replaced. Delete the note with the old one.")


def cmd_status(ctx: Context, args: argparse.Namespace) -> None:
    work = ctx.publisher.fetch()
    root = _current_root(work)
    _report(ctx, work, f"Root key line {tufkit.generation(root)}.")


def _report(ctx: Context, directory: Path, headline: str) -> None:
    ctx.out(headline)
    for role, info in tufkit.status(directory).items():
        ctx.out(f"  {role:<10} version {info['version']:<4} expires {info['expires']:%Y-%m-%d} ({info['days_left']:.0f} days left)")


COMMANDS = {"init": cmd_init, "status": cmd_status, "rotate": cmd_rotate, "revoke-ci-key": cmd_revoke, "rotate-root": cmd_rotate_root}


def parse_days(items: list[str]) -> dict[str, int]:
    days = {}
    for item in items:
        role, _, number = item.partition("=")
        if role not in tufkit.DAYS or not number.lstrip("-").isdigit():
            raise ToolError(f"--days wants role=number, with role one of {', '.join(tufkit.DAYS)}: {item!r}")
        days[role] = int(number)
    return days


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("--channel", choices=CHANNELS, default="prod", help="prod (default) or test, for pre-releases")
    parser.add_argument("--days", action="append", default=[], metavar="ROLE=N", help="expiry in days of a role, e.g. root=8 (tests)")
    parser.add_argument("--start-over", action="store_true", help="init only: the root key was lost, begin a new key line")
    return parser


def main(argv: list[str] | None = None, *, publisher: Publisher | None = None, ask: Callable[[str], str] = getpass.getpass,
         out: Callable[[str], None] = print, repo_dir: Path = REPO_ROOT) -> int:
    args = build_parser().parse_args(argv)
    try:
        channel = CHANNELS[args.channel]
        ctx = Context(channel, publisher or GitHubPublisher(channel, repo_dir), ask, out, repo_dir, parse_days(args.days))
        COMMANDS[args.command](ctx, args)
    except ToolError as error:
        out(f"error: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
