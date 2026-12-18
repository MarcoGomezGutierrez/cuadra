"""Signed update metadata (The Update Framework). Shared by the owner tool, the CI tool and the tests.

It works on a folder and never uses the network. Keys come only through arguments: nothing here reads or writes a
private key to disk. Layout of the folder (the `update-metadata` branch):

    N.root.json          every version of the root, kept for good (the client walks the chain)
    timestamp.json       the newest snapshot version
    M.snapshot.json      the targets version
    M.targets.json       the releases: <version>/<bundle> with length and SHA-256, and latest.json
    targets/<sha256>.latest.json   the content of latest.json, named after its hash
"""
from __future__ import annotations

import base64
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from securesystemslib.signer import CryptoSigner
from tuf.api.metadata import (
    Metadata,
    MetaFile,
    Root,
    Snapshot,
    TargetFile,
    Targets,
    Timestamp,
)
from tuf.api.serialization.json import JSONSerializer

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.integrations.update.layout import LATEST, latest_content, target_path  # noqa: E402
from app.utils.versions import normalize, version_key  # noqa: E402

DAYS = {"root": 365, "targets": 30, "snapshot": 14, "timestamp": 7}
KEEP_VERSIONS = 3
_SERIALIZER = JSONSerializer(compact=False)


def now_utc() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


# --- keys -------------------------------------------------------------------------------------------------------

def new_signer() -> CryptoSigner:
    return CryptoSigner(Ed25519PrivateKey.generate())


KEY_PREFIX = "cuadra-key-1:"


def signer_to_text(signer: CryptoSigner) -> str:
    """The private key as one line of text, to be shown once and kept in a password manager. Never written to disk here."""
    raw = signer._private_key.private_bytes(  # noqa: SLF001
        serialization.Encoding.Raw, serialization.PrivateFormat.Raw, serialization.NoEncryption())
    return KEY_PREFIX + base64.urlsafe_b64encode(raw).decode().rstrip("=")


def signer_from_text(text: str) -> CryptoSigner:
    """Reads the line printed by signer_to_text. Spaces, tabs and line breaks anywhere are ignored, because password
    managers and terminals add them when text is copied."""
    compact = "".join(text.split())
    if not compact.startswith(KEY_PREFIX):
        raise ValueError("not a Cuadra key")
    body = compact[len(KEY_PREFIX):]
    try:
        raw = base64.urlsafe_b64decode(body + "=" * (-len(body) % 4))
        return CryptoSigner(Ed25519PrivateKey.from_private_bytes(raw))
    except (ValueError, TypeError) as exc:
        raise ValueError("not a Cuadra key") from exc


def key_id(signer: CryptoSigner) -> str:
    return signer.public_key.keyid


def check_signs(signer: CryptoSigner, public_key_id: str) -> bool:
    """True when this private key is the one a root lists, and it really signs and verifies."""
    if key_id(signer) != public_key_id:
        return False
    probe = Metadata(Timestamp(expires=now_utc() + timedelta(days=1)))
    probe.sign(signer)
    signer.public_key.verify_signature(probe.signatures[signer.public_key.keyid], probe.signed_bytes)
    return True


# --- reading ----------------------------------------------------------------------------------------------------

def _path(repo: Path, name: str) -> Path:
    return Path(repo) / name


def latest_version(repo: Path, role: str) -> int:
    """Highest published version of a role (0 when there is none)."""
    repo = Path(repo)
    if role == "timestamp":
        return Metadata.from_file(str(_path(repo, "timestamp.json"))).signed.version if _path(repo, "timestamp.json").exists() else 0
    found = [int(p.name.split(".")[0]) for p in repo.glob(f"*.{role}.json") if p.name.split(".")[0].isdigit()]
    return max(found, default=0)


def load(repo: Path, role: str) -> Metadata:
    repo = Path(repo)
    name = "timestamp.json" if role == "timestamp" else f"{latest_version(repo, role)}.{role}.json"
    return Metadata.from_file(str(_path(repo, name)))


def root_bytes(repo: Path, version: int | None = None) -> bytes:
    return _path(repo, f"{version or latest_version(repo, 'root')}.root.json").read_bytes()


def generation(root: Metadata) -> int:
    """Number of the root key line. It grows only when a new root key is created from scratch (`init`),
    so an app can tell "the owner started over" from "the owner rotated"."""
    return int(root.signed.unrecognized_fields.get("generation", 1))


def status(repo: Path, now: datetime | None = None) -> dict[str, dict]:
    """Version, expiry and days left of every role."""
    now = now or now_utc()
    report = {}
    for role in ("root", "targets", "snapshot", "timestamp"):
        if latest_version(Path(repo), role) == 0:
            continue
        signed = load(repo, role).signed
        report[role] = {"version": signed.version, "expires": signed.expires,
                        "days_left": (signed.expires - now).total_seconds() / 86400}
    return report


# --- the root ---------------------------------------------------------------------------------------------------

def _root(version: int, root_signer: CryptoSigner, ci_signer: CryptoSigner, days: int, now: datetime, gen: int) -> Metadata:
    root = Metadata(Root(version=version, expires=now + timedelta(days=days), unrecognized_fields={"generation": gen}))
    root.signed.add_key(root_signer.public_key, "root")
    for role in ("targets", "snapshot", "timestamp"):
        root.signed.add_key(ci_signer.public_key, role)
    return root


def new_root(root_signer: CryptoSigner, ci_signer: CryptoSigner, *, days: int = DAYS["root"], now: datetime | None = None,
             generation_number: int = 1) -> Metadata:
    """The first root of a new key line, signed by its root key."""
    root = _root(1, root_signer, ci_signer, days, now or now_utc(), generation_number)
    root.sign(root_signer, append=False)
    return root


def next_root(previous: Metadata, root_signer: CryptoSigner, ci_signer: CryptoSigner, *, new_root_signer: CryptoSigner | None = None,
              days: int = DAYS["root"], now: datetime | None = None) -> Metadata:
    """The next version of the root: a new CI key (`rotate`, `revoke-ci-key`) and, when `new_root_signer` is given, a
    new root key too (`rotate-root`). It is signed by the previous root key, which is what makes apps trust it, and
    also by the new root key when that changes."""
    signers = [root_signer] + ([new_root_signer] if new_root_signer and key_id(new_root_signer) != key_id(root_signer) else [])
    root = _root(previous.signed.version + 1, new_root_signer or root_signer, ci_signer, days, now or now_utc(), generation(previous))
    for position, signer in enumerate(signers):
        root.sign(signer, append=position > 0)
    return root


# --- targets, snapshot, timestamp --------------------------------------------------------------------------------

def _write(repo: Path, name: str, metadata: Metadata) -> None:
    metadata.to_file(str(_path(repo, name)), _SERIALIZER)


def _sign_top(repo: Path, ci_signer: CryptoSigner, targets: Targets, now: datetime, days: dict[str, int], keep_latest: tuple[str, ...] = ()) -> None:
    """Signs targets, snapshot and timestamp with the CI key, each with a new version, and drops what is no longer needed.
    `keep_latest` are hashes of older latest.json files to keep next to the current one."""
    repo = Path(repo)
    targets_version = latest_version(repo, "targets") + 1
    signed_targets = Metadata(Targets(version=targets_version, expires=now + timedelta(days=days["targets"]),
                                      targets=targets.targets))
    signed_targets.sign(ci_signer, append=False)
    _write(repo, f"{targets_version}.targets.json", signed_targets)

    snapshot_version = latest_version(repo, "snapshot") + 1
    snapshot = Metadata(Snapshot(version=snapshot_version, expires=now + timedelta(days=days["snapshot"]),
                                 meta={"targets.json": MetaFile(version=targets_version)}))
    snapshot.sign(ci_signer, append=False)
    _write(repo, f"{snapshot_version}.snapshot.json", snapshot)

    timestamp_version = latest_version(repo, "timestamp") + 1
    timestamp = Metadata(Timestamp(version=timestamp_version, expires=now + timedelta(days=days["timestamp"]),
                                   snapshot_meta=MetaFile(version=snapshot_version)))
    timestamp.sign(ci_signer, append=False)
    _write(repo, "timestamp.json", timestamp)
    current = targets.targets.get(LATEST)
    _prune(repo, targets_version, snapshot_version, {*keep_latest, *([current.hashes["sha256"]] if current else [])})


def _prune(repo: Path, targets_version: int, snapshot_version: int, keep_latest: set[str]) -> None:
    """Keeps the newest three versions of targets and snapshot (the roots are all kept) and the latest.json files in `keep_latest`."""
    for role, newest in (("targets", targets_version), ("snapshot", snapshot_version)):
        for path in Path(repo).glob(f"*.{role}.json"):
            if path.name.split(".")[0].isdigit() and int(path.name.split(".")[0]) <= newest - KEEP_VERSIONS:
                path.unlink()
    for path in (Path(repo) / "targets").glob(f"*.{LATEST}"):
        if path.name.split(".")[0] not in keep_latest:
            path.unlink()


def _days(days: dict[str, int] | None) -> dict[str, int]:
    return {**DAYS, **(days or {})}


def init_repo(repo: Path, root: Metadata, ci_signer: CryptoSigner, *, now: datetime | None = None, days: dict[str, int] | None = None) -> None:
    """Publishes the first root and empty targets: apps see "no release" until the first one is added."""
    repo = Path(repo)
    repo.mkdir(parents=True, exist_ok=True)
    _write(repo, f"{root.signed.version}.root.json", root)
    _sign_top(repo, ci_signer, Targets(), now or now_utc(), _days(days))


def publish_root(repo: Path, root: Metadata, ci_signer: CryptoSigner, *, now: datetime | None = None, days: dict[str, int] | None = None) -> None:
    """Publishes a new root and signs everything below it again, because the CI key may have changed."""
    repo = Path(repo)
    _write(repo, f"{root.signed.version}.root.json", root)
    _sign_top(repo, ci_signer, load(repo, "targets").signed, now or now_utc(), _days(days))


def renew(repo: Path, ci_signer: CryptoSigner, *, now: datetime | None = None, days: dict[str, int] | None = None) -> None:
    """Same releases, new expiries and versions. Needs only the CI key, so it can run every day in the workflow."""
    _sign_top(Path(repo), ci_signer, load(repo, "targets").signed, now or now_utc(), _days(days))


def add_release(repo: Path, ci_signer: CryptoSigner, version: str, bundles: dict[str, Path], *, now: datetime | None = None,
                days: dict[str, int] | None = None) -> None:
    """Adds `<version>/<bundle>` for every bundle file and makes `latest.json` point to this version.
    `bundles` maps the published file name to the local file whose length and SHA-256 are recorded."""
    repo = Path(repo)
    version = normalize(version)
    targets = load(repo, "targets").signed
    previous = targets.targets.get(LATEST)
    for name, path in bundles.items():
        target = target_path(version, name)
        targets.targets[target] = TargetFile.from_file(target, str(path))
    keep = sorted({t.split("/")[0] for t in targets.targets if t != LATEST}, key=version_key)[-KEEP_VERSIONS:]
    targets.targets = {t: f for t, f in targets.targets.items() if t != LATEST and t.split("/")[0] in keep}
    content = latest_content(version)
    latest = TargetFile.from_data(LATEST, content)
    targets.targets[LATEST] = latest
    (repo / "targets").mkdir(exist_ok=True)
    (repo / "targets" / f"{latest.hashes['sha256']}.{LATEST}").write_bytes(content)
    _sign_top(repo, ci_signer, targets, now or now_utc(), _days(days), (previous.hashes["sha256"],) if previous else ())
