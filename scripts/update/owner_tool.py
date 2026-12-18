#!/usr/bin/env python3
"""Owner tool for the signed updates. It runs on the owner's computer, never in CI.

    uv run --with-requirements backend/requirements.txt python scripts/update/owner_tool.py <command>

Commands: init, status, rotate, revoke-ci-key, rotate-root, deploy-key. The guide is docs/key-rotation.md.

Keys: a key is typed or pasted with hidden input, never taken as an argument (arguments stay in the shell history),
never written to disk and never printed, except the new root key, shown once by `init` and `rotate-root` so it can be
saved in a password manager (the tool then makes the owner paste it back and checks that it signs). The CI key is
created here and goes straight to the repository secret; it is never shown. The deploy key (the SSH key the workflows push
the metadata with) is shown once as well, only so it can be kept in the password manager: it can always be replaced.
"""
from __future__ import annotations

import argparse
import getpass
import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Callable

import tufkit
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from tuf.api.metadata import Metadata

REPO_ROOT = Path(__file__).resolve().parents[2]
ATTEMPTS = 3
DEPLOY_SECRET = "UPDATE_DEPLOY_KEY"  # repository secret with the private half of the deploy key
DEPLOY_TITLE = "Cuadra update metadata, pushed by CI. Rotate with: owner_tool.py deploy-key (docs/key-rotation.md)"
DEPLOY_ROTATE_DAYS = 365
DEPLOY_PREFIX = "Cuadra update metadata"  # tells the keys of this tool from any other deploy key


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

    def replace_deploy_key(self, title: str, public_key: str, private_key: str) -> str:
        """Registers the new deploy key, stores its private half, then removes the older ones. Returns the repository name."""
        raise NotImplementedError


def _run(*command: str, cwd: Path | None = None, stdin: str | None = None) -> str:
    # Bytes in and out: in text mode Windows turns every \n of the input into \r\n, and a key with those cannot be read by ssh.
    result = subprocess.run(command, cwd=cwd, input=stdin.encode() if stdin is not None else None, capture_output=True, check=False)
    out, err = result.stdout.decode(errors="replace"), result.stderr.decode(errors="replace")
    if result.returncode != 0:
        raise ToolError(f"`{' '.join(command[:3])}` failed: {err.strip() or out.strip()}")
    return out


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

    def replace_deploy_key(self, title: str, public_key: str, private_key: str) -> str:
        repo = _run("gh", "repo", "view", "--json", "nameWithOwner", "--jq", ".nameWithOwner", cwd=self.repo_dir).strip()
        older = [key["id"] for key in json.loads(_run("gh", "api", f"repos/{repo}/keys", cwd=self.repo_dir))
                 if key["title"].startswith(DEPLOY_PREFIX)]
        _run("gh", "api", "-X", "POST", f"repos/{repo}/keys", "-f", f"title={title}", "-f", f"key={public_key}", "-F", "read_only=false",
             cwd=self.repo_dir)
        _run("gh", "secret", "set", DEPLOY_SECRET, stdin=private_key, cwd=self.repo_dir)
        for key_id in older:  # only after the new one works, so there is never a moment without a key
            _run("gh", "api", "-X", "DELETE", f"repos/{repo}/keys/{key_id}", cwd=self.repo_dir)
        return repo


@dataclass
class Context:
    channel: Channel
    publisher: Publisher
    ask: Callable[[str], str]      # hidden input: for keys
    pick: Callable[[str], str]     # visible input: for plain answers
    out: Callable[[str], None]
    repo_dir: Path
    days: dict[str, int]
    lang: str = ""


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


def dates_today() -> date:
    return date.today()


def today_plus(days: int) -> date:
    return dates_today() + timedelta(days=days)


LANGUAGES = ("es", "en")
# The names of the notes in the password manager. The same in every language, so they are always found by the same name.
DEPLOY_KEY_TITLE = "CUADRA UPDATE DEPLOY KEY (SSH)"
RENEW = "uv run --with-requirements backend/requirements.txt python scripts/update/owner_tool.py"

NOTES = {
    "en": {
        "root_channel_test": "Channel: TEST. Only for pre-releases (v1.2.3-rc1). It is NOT the key of the real releases.",
        "root_channel_prod": "Channel: PRODUCTION. It signs the updates that real users receive.",
        "root_what": "What: the root signing key of the Cuadra self-updates. It only ever lives here, never in GitHub, a file or a chat.",
        "root_dates": "Created: {today}. EXPIRES: {expires}. Renew it before that date; GitHub opens an issue at 60/30/14/7 days.",
        "root_used": "Used by: the owner tool, which asks for it with hidden input in rotate, revoke-ci-key and rotate-root.",
        "root_renew": "Renew (from the repository folder): {command}",
        "root_lost": "Guide: docs/key-rotation.md. If it is lost: init --start-over, and every user reinstalls once.",
        "deploy_what": "What: the SSH key the GitHub workflows use to write the update metadata branches. It does not sign anything:\n"
                       "a metadata file that is not signed with the CI or root key is rejected by every app.",
        "deploy_dates": "Created: {today}. It does not expire by itself. Rotate it by {rotate} (once a year), or at once if it may have leaked.",
        "deploy_where": "Registered in: {repo} > Settings > Deploy keys, titled \"{title}\" (write access).\n"
                        "Private half also in: {repo} > Settings > Secrets and variables > Actions > {secret}.",
        "deploy_renew": "Renew (from the repository folder): {command}\n"
                        "It replaces both halves and deletes the old key. This copy is optional: if it is lost, run the command again.",
        "deploy_guide": "Guide: docs/key-rotation.md",
    },
    "es": {
        "root_channel_test": "Canal: PRUEBAS. Solo para pre-releases (v1.2.3-rc1). NO es la clave de las versiones reales.",
        "root_channel_prod": "Canal: PRODUCCIÓN. Firma las actualizaciones que reciben los usuarios reales.",
        "root_what": "Qué es: la clave raíz con la que se firman las actualizaciones de Cuadra. Solo vive aquí, nunca en GitHub, un fichero o un chat.",
        "root_dates": "Creada: {today}. CADUCA: {expires}. Renuévala antes de esa fecha; GitHub abre un issue a los 60/30/14/7 días.",
        "root_used": "La usa: la herramienta del propietario, que la pide con entrada oculta en rotate, revoke-ci-key y rotate-root.",
        "root_renew": "Renovar (desde la carpeta del repositorio): {command}",
        "root_lost": "Guía: docs/key-rotation.md. Si se pierde: init --start-over, y todos los usuarios reinstalan una vez.",
        "deploy_what": "Qué es: la clave SSH con la que los workflows de GitHub escriben las ramas de metadatos. No firma nada:\n"
                       "un metadato que no esté firmado con la clave de CI o la raíz lo rechaza cualquier app.",
        "deploy_dates": "Creada: {today}. No caduca sola. Rótala antes del {rotate} (una vez al año), o ya si puede haberse filtrado.",
        "deploy_where": "Registrada en: {repo} > Settings > Deploy keys, con el título \"{title}\" (con escritura).\n"
                        "La mitad privada también está en: {repo} > Settings > Secrets and variables > Actions > {secret}.",
        "deploy_renew": "Renovar (desde la carpeta del repositorio): {command}\n"
                        "Reemplaza las dos mitades y borra la clave antigua. Esta copia es opcional: si se pierde, vuelve a ejecutar el comando.",
        "deploy_guide": "Guía: docs/key-rotation.md",
    },
}


def root_key_title(channel: Channel) -> str:
    """The test channel has its own root key, so it gets its own name; the production one is just the plain name."""
    return "CUADRA UPDATE ROOT KEY" + (" (TEST)" if channel.name == "test" else "")


def root_key_note(channel: Channel, key_line: str, today: date, root_days: int, lang: str = "en") -> str:
    """The text for the password manager: the key plus what it is, where it is used and how to renew it."""
    n = NOTES[lang]
    command = f"{RENEW} rotate --channel {channel.name} --lang {lang}"
    return "\n\n".join([
        root_key_title(channel),
        key_line,
        "\n".join([n["root_channel_" + channel.name], n["root_what"], n["root_dates"].format(today=f"{today:%Y-%m-%d}", expires=f"{today + timedelta(days=root_days):%Y-%m-%d}"),
                   n["root_used"], n["root_renew"].format(command=command), n["root_lost"]]),
    ]) + "\n"


def deploy_key_note(private_key: str, repo: str, title: str, today: date, lang: str = "en") -> str:
    n = NOTES[lang]
    return "\n\n".join([
        DEPLOY_KEY_TITLE,
        private_key.strip(),
        "\n".join([n["deploy_what"], n["deploy_dates"].format(today=f"{today:%Y-%m-%d}", rotate=f"{today + timedelta(days=DEPLOY_ROTATE_DAYS):%Y-%m-%d}"),
                   n["deploy_where"].format(repo=repo, title=title, secret=DEPLOY_SECRET),
                   n["deploy_renew"].format(command=f"{RENEW} deploy-key --lang {lang}"), n["deploy_guide"]]),
    ]) + "\n"


def note_language(ctx: Context) -> str:
    """The language of the notes: the --lang option, or asked once (visible input, it is not a secret)."""
    if ctx.lang:
        return ctx.lang
    for _ in range(ATTEMPTS):
        answer = ctx.pick("Language of the notes for the password manager, es or en (idioma de las notas, es o en): ").strip().lower()
        if answer in LANGUAGES:
            ctx.lang = answer
            return answer
    return "en"


def _show_new_root_key(ctx: Context, signer) -> None:
    """The only place a key is printed: once, to be saved in the password manager, and checked by pasting it back."""
    ctx.out("\nThe new ROOT KEY. Save the text between the two long lines (-----) in a secure note of your password manager.")
    ctx.out("Copy ALL of it: the title, the key line (cuadra-key-1:...) and the text below.\n")
    ctx.out("-" * 72)
    ctx.out(root_key_note(ctx.channel, tufkit.signer_to_text(signer), dates_today(), ctx.days.get("root", tufkit.DAYS["root"]), note_language(ctx)))
    ctx.out("-" * 72)
    ctx.out(f"This key signs a root that expires on {today_plus(ctx.days.get('root', tufkit.DAYS['root'])):%Y-%m-%d}: write that date down (it is in the note).")
    ctx.out("The key is not saved anywhere else and cannot be shown again.")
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
    expires = tufkit.status(work)["root"]["expires"]
    ctx.out(f"\nThe root now expires on {expires:%Y-%m-%d}: update the EXPIRES date in the note of the root key in your password manager.")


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


def cmd_deploy_key(ctx: Context, args: argparse.Namespace) -> None:
    """Creates or replaces the deploy key. It is the same for both channels, so the channel does not matter."""
    private = Ed25519PrivateKey.generate()
    private_text = private.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.OpenSSH, serialization.NoEncryption()).decode()
    public_text = private.public_key().public_bytes(serialization.Encoding.OpenSSH, serialization.PublicFormat.OpenSSH).decode()
    today = dates_today()
    title = f"{DEPLOY_TITLE} [{today:%Y-%m-%d}]"
    repo = ctx.publisher.replace_deploy_key(title, public_text, private_text)
    ctx.out("The deploy key is registered, its private half is in the repository secret and the old key (if any) is deleted.")
    ctx.out("\nIf you want a copy, save the text between the two long lines (-----) in a secure note of your password manager.")
    ctx.out("Copy ALL of it: the title, the key with its -----BEGIN OPENSSH PRIVATE KEY----- and -----END OPENSSH PRIVATE KEY----- lines, and the text below.\n")
    ctx.out("-" * 72)
    ctx.out(deploy_key_note(private_text, repo, title, today, note_language(ctx)))
    ctx.out("-" * 72)
    ctx.out(f"Rotate it by {today_plus(DEPLOY_ROTATE_DAYS):%Y-%m-%d}. Nothing else is saved on this computer. The copy is optional: this key can always be replaced by running the command again.")


def cmd_status(ctx: Context, args: argparse.Namespace) -> None:
    work = ctx.publisher.fetch()
    root = _current_root(work)
    _report(ctx, work, f"Root key line {tufkit.generation(root)}.")


def _report(ctx: Context, directory: Path, headline: str) -> None:
    ctx.out(headline)
    for role, info in tufkit.status(directory).items():
        ctx.out(f"  {role:<10} version {info['version']:<4} expires {info['expires']:%Y-%m-%d} ({info['days_left']:.0f} days left)")


COMMANDS = {"init": cmd_init, "status": cmd_status, "rotate": cmd_rotate, "revoke-ci-key": cmd_revoke, "rotate-root": cmd_rotate_root,
            "deploy-key": cmd_deploy_key}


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
    parser.add_argument("--lang", choices=LANGUAGES, default="", help="language of the notes for the password manager (asked if omitted)")
    parser.add_argument("--start-over", action="store_true", help="init only: the root key was lost, begin a new key line")
    return parser


def main(argv: list[str] | None = None, *, publisher: Publisher | None = None, ask: Callable[[str], str] = getpass.getpass, pick: Callable[[str], str] = input,
         out: Callable[[str], None] = print, repo_dir: Path = REPO_ROOT) -> int:
    args = build_parser().parse_args(argv)
    try:
        channel = CHANNELS[args.channel]
        ctx = Context(channel, publisher or GitHubPublisher(channel, repo_dir), ask, pick, out, repo_dir, parse_days(args.days), args.lang)
        COMMANDS[args.command](ctx, args)
    except ToolError as error:
        out(f"error: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
