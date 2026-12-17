# Update from inside the app (design notes)

Draft for review. Nothing here is implemented yet.

## Goal

An installed Cuadra checks on its own whether a newer published version exists and, if the user agrees, updates itself
without the installer command. The data (`data/`) is never touched (rules 24 and 26), no administrator rights are needed
and the computer is never restarted (rule 23).

## What the user sees

- **On opening the app** (when the check is enabled, which it is by default): if a newer release exists, a dialog shows
  the version, its release notes and three choices:
  - **Update**: downloads, verifies and installs it, then the app reloads on the new version.
  - **Remind me later**: nothing is stored. It asks again the next time the app is opened (a new window or tab), not on
    every reload.
  - **Do not update and do not remind me**: that version is stored as dismissed. The automatic dialog never shows it
    again. A newer version shows the dialog again.
- **Settings > Updates** (new tab):
  - installed version and the time of the last check;
  - **Check for updates** button, which always asks GitHub and, when something newer exists, offers to install it,
    also when that version was dismissed;
  - switch **Check when the app opens** (on by default);
  - while a version is dismissed, a line says so.
- A prerelease is never offered. A version older than or equal to the installed one is never offered (no downgrade).
- A development build (the `VERSION` file says `dev` or is missing) shows "development version" and does not check.

## How it works

### Knowing the version and the repository

`packaging/build.sh` already writes `VERSION` into the bundle. It also writes `REPO` (`owner/name`, from
`GITHUB_REPOSITORY`), so the source code never holds the address. `/api/health` adds `version`.

### Checking

`services/update_service.py` refreshes the signed metadata with the `python-tuf` client (see Trust model) from the
`update-metadata` branch of `<REPO>`, with a 5 second timeout. Any failure (no network, expired metadata) is silent for the
automatic check and a clear message for the manual one. It sends no data about the user. The result is kept in memory for the
session so reloading the page does not repeat the request. The release notes are read from the GitHub release of that tag
(`integrations/github/releases.py`) and are only displayed.

Pure logic (compare versions, choose the bundle of this system, read `latest.json`) lives in `services/update_engine.py` and
is tested without network.

### Dismissed version and settings

Stored in the `settings` table as the key `updates` (JSON, no schema change, no migration):
`{"check_on_start": true, "dismissed_version": ""}`. "Remind me later" lives in the browser `sessionStorage`: a new window
is a new session, which is exactly "the next time the app is opened".

### Installing

1. `POST /api/update/install` takes **no address and no version**: it installs what the signed metadata says is the latest.
2. The server refreshes the signed metadata (see Trust model), reads the target `latest.json` and, if its version is greater
   than the installed one, asks for the target `<version>/<bundle of this system>`. The metadata gives that bundle's length
   and SHA-256. The bundle itself is downloaded from the GitHub release asset (HTTPS, `github.com` and its asset hosts only)
   into a private temporary folder with limits on size and free disk space, and checked against that length and hash before
   it is opened. Any failure aborts and nothing changes.
3. It extracts into `app.new` next to `app/` with a safe extraction (no path leaving the folder, no links, a cap on the
   total uncompressed size).
4. It copies the updater **of the installed version** (already trusted) to a private temporary folder, since it cannot
   live in the `app/` that is about to be replaced, and starts it detached from the server (`start_new_session` on Unix,
   a detached hidden process on Windows), then answers 202.
5. The updater: stops the app, backs up the database (`backup`), moves `app` to `app.old`, moves `app.new` to `app`, starts
   the new version without opening a window and waits for `/api/health` to answer with the new version.
   - If it answers: removes `app.old` and finishes.
   - If it does not answer in 60 seconds: stops it, moves `app.old` back to `app`, starts the old version and writes
     the reason to `data/update.log`.
6. The web shows a full-screen update view (logo, versions, progress bar, list of steps, time left) and, once the app is
   stopped, polls `/api/health`; when the version changes it shows 100 % and reloads. If the old version comes back, it
   shows the failure and where the log is.

   What the bar knows: while `POST /api/update/install` downloads and prepares, the page reads `GET /api/update/progress`
   (phase, bytes received and total) and estimates speed and time left from it. Once the updater has the app stopped nothing can
   answer, so its steps (backup, replace, start) advance by time, with an expected total of about 25 seconds, until the new
   version answers. The time left is an estimate, and the bar never reaches 100 % before the new version really responds.

The migration of the database is not new: the new version backs up and migrates when it starts, and refuses data from a
newer version (rule 26).

## Trust model (The Update Framework)

The update runs code downloaded from the internet, so trust must not rest on the download channel, and it must survive the
loss or leak of a signing key. The design follows The Update Framework (TUF, the standard for this problem) and uses its
reference library `python-tuf` for the client and for signing. Writing the protocol by hand is exactly where security
mistakes happen, so it is not done.

### Keys and metadata

| Key | Where it lives | What it signs | Lifetime |
|---|---|---|---|
| **Root key** (one) | Offline, in the owner's password manager. Never on GitHub, never in a file on disk. | Only `root.json`: which keys may sign the other roles. | Rotated about once a year with the rest of the ceremony. |
| **CI key** (one) | Repository secret `UPDATE_SIGNING_KEY`. This is the key that can leak. | `targets`, `snapshot` and `timestamp`. | Replaced every year, and at once if it leaks. |

The metadata files, in a dedicated branch `update-metadata` (served for free by GitHub, a few KB, history squashed to one
commit so it does not grow):

| File | Says | Expires | Renewed |
|---|---|---|---|
| `root.json` (versioned `N.root.json`) | Which keys are valid for each role. | 1 year | By the owner, in the yearly ceremony. |
| `targets` | The releases: for each bundle, its length and SHA-256; plus `latest.json`, whose content is the latest version. Only the last three versions are kept. | 30 days | Daily, by a scheduled workflow. |
| `snapshot` | The version of `targets`. | 14 days | Daily, by the same workflow. |
| `timestamp` | The version of `snapshot`. | 7 days | Daily, by the same workflow. |

The app checks the metadata **every time it looks for updates**, not only when it installs. That is what makes a revocation
reach it: the client first walks the chain of `root.json` versions (`1.root.json`, `2.root.json`, ...) and each one must be
signed by the previous root key, so a new root that removes a leaked CI key is trusted automatically and the old key stops
working at once, with no update of the app.

The first `root.json` ships inside the app (`constants/update_root.json`, public by nature). The app keeps the newest
metadata it has seen in `data/update/` (never touched by updates) and refuses any version lower than the one it already
saw, so an old validly signed file cannot be replayed to hide a revocation or to force a downgrade.

### What the app checks, in this order

1. The metadata chain (root chain, timestamp, snapshot, targets) verifies and none of it is expired.
2. `latest.json` is a target of the signed metadata, with the right hash, and its version is **greater** than the installed one.
3. The bundle of this system is a target of that version, and its downloaded length and SHA-256 equal the metadata.
4. Only a version tag without suffix ever becomes `latest.json`: a prerelease is never offered.

The release notes shown in the dialog come from the GitHub release page and are **untrusted text**: they are displayed as
plain text and never influence what is installed.

### Other defences

- **Safe extraction.** No entry may leave the target folder, no symbolic or hard links, a cap on files and uncompressed
  size (zip bombs). The archive is verified before it is opened, and the same file is the one extracted.
- **Who may trigger it.** Every route needs the session cookie and the `x-cuadra` header like the rest of the API, and
  `install` takes no address and no version.
- **Never silent.** Nothing is installed without the user pressing **Update**.
- **Fails closed.** If the metadata is expired, unreachable or does not verify, the app keeps working, installs nothing and
  says that updates cannot be verified.

### Limits that remain (said plainly)

- **Before a leak is noticed**, whoever holds the CI key **and** can also write to the `update-metadata` branch can publish
  a release that apps accept. Holding the key alone is not enough: the metadata has to be served from the repository. This
  was checked with a prototype: the same forged release is accepted before the revocation and refused after it. It is
  reduced by using the CI key only in workflows on `main` and on tags, and by restricting who can push to the branch (the
  owner's decision, in the repository settings).
- **The root key is in one place** (the owner's password manager, with two-step verification and emergency access). Whoever
  gets it can decide which keys are valid. If it is lost, apps keep working and keep updating until the root expires; after
  that they stop updating (they never install anything unverified) and the owner reinstalls once with `get.ps1` or
  `get.sh`, which carry the new root. Moving to several root keys with a threshold is a later rotation of the root, with no
  change of design.
- **A fresh install** trusts the root inside the bundle it downloads, so it is as trustworthy as the HTTPS release it comes from.
- **Scheduled workflows** are disabled by GitHub in a public repository with no activity for 60 days. The metadata then
  expires and apps stop updating (fail closed). Any push or release restarts it; the weekly warning workflow reports it.
- **The updater scripts** are the installed version's, so a fix to the updater itself reaches users one update later.
  Updating while a Jira read is running cancels it; the dialog says so.

## Key rotation and expiry

The step-by-step operation is in [key-rotation.md](key-rotation.md). The design:

- **Everything that expires is watched.** A weekly workflow reads the published metadata and, when the root expires in 60,
  30, 14 or 7 days, opens (once per threshold) an issue that mentions the owner, so GitHub sends the e-mail. The issue gives
  the exact command and links the guide. At 7 days the job also fails on purpose, so GitHub sends its failed-run e-mail too.
  No address is stored in the repository and no mail service is used.
- **What is automatic** (safe, needs only the CI key): renewing `timestamp`, `snapshot` and `targets` every day.
- **What is never automatic**: anything signed by the root key (renewing the root, replacing the CI key, replacing the root
  key). Automating it would put the root key on GitHub, which is the leak the design exists to survive.
- **Yearly ceremony** (`rotate`): renews the root and replaces the CI key. **Emergency** (`revoke-ci-key`): replaces the CI
  key at once. **Rarely** (`rotate-root`): replaces the root key itself, signed by the old and the new key.
- The tool `scripts/update/owner_tool.py` runs on the owner's computer. The key is typed or pasted with hidden input, never passed as an
  argument, never written to disk and never printed, except once at `init`, where the tool makes the owner paste it back and
  checks that it signs before going on.

## Where the code goes

| Piece | Place |
|---|---|
| Release notes client | `integrations/github/releases.py` |
| Version compare, bundle choice | `services/update_engine.py` |
| Metadata client, download, verify, extract, start the updater | `services/update_service.py` |
| First trusted root | `constants/update_root.json` |
| Settings `updates` | `schemas/settings.py`, `services/settings_service.py` |
| Routes | `controllers/update_controller.py`, registered in `controllers/__init__.py` |
| Updater scripts | `scripts/unix/update.sh`, `scripts/windows/update.ps1` (kept in step, rule F) |
| Web | dialog in `App.tsx`, tab in `pages/Config.tsx`, texts in `locales/es.tsx` and `en.tsx` |
| Owner tool (local) | `scripts/update/owner_tool.py`: `init`, `status`, `rotate`, `revoke-ci-key`, `rotate-root` |
| CI tool | `scripts/update/ci_tool.py`: `add-release`, `renew`, `check-expiry`; shared code in `scripts/update/metadata.py` |
| Workflows | `release.yml` (adds the release to the metadata), `update-metadata.yml` (daily renewal and weekly expiry check) |
| Guide | `docs/key-rotation.md` |

`tuf` (and its `urllib3`) join `backend/requirements.txt`; `cryptography` is already there. The scripts under `scripts/update/`
run with `uv run --with-requirements backend/requirements.txt python scripts/update/owner_tool.py ...`, so the owner needs no Python installed.

## Tests

Backend tests build real metadata in a temporary folder and serve it from a local HTTP server, so the real client is exercised.

- **Client:** good release accepted; expired timestamp, snapshot, targets and root refused; tampered metadata refused;
  rollback to a lower version refused; a version equal to or lower than the installed one never offered; a prerelease
  never offered; bundle with wrong length or SHA-256 refused; metadata unreachable keeps the app working and installs nothing.
- **Revocation (the case the design exists for):** a release signed by the leaked CI key is accepted before the new root
  and refused after it, by an app that has seen the new root and by one that has only the first root.
- **Root chain:** a new root not signed by the previous root key is refused; rotating the root key needs the old and the
  new key; a lower root version is refused.
- **Engine:** version order, bundle per system, `latest.json` parsing.
- **Service with a fake client:** no update, update, dismissed version, check disabled, development build, unsafe path or
  link in the archive, host outside the repository.
- **Controllers:** authentication; the dismissed version only mutes the automatic check.
- **Tools:** `init` refuses to continue until the pasted key signs; `rotate`, `revoke-ci-key` and `rotate-root` produce
  metadata the client accepts; the key never appears in the output, arguments or files after `init`; `check-expiry` opens
  the issue at 60, 30, 14 and 7 days, once per threshold, and fails at 7.
- **CI smoke test of the updater** (`packaging/smoke-update.sh` and `.ps1`) on each system: install the bundle, update it from a prepared folder, check the new
  version answers and `app.old` is gone; then update from a broken folder and check the old version is back.

## Open points

- The first version that carries the updater must be installed by hand, because installed apps do not have the root yet.
- Before the first release the owner runs `init` once (see key-rotation.md) and, optionally, restricts who can push to
  `update-metadata` in the repository settings.
- `latest.json` keeps the current and the previous file until the next renewal, so an app that fetched the old snapshot
  can still resolve the target it lists.
- Pre-releases follow a separate test channel with its own keys (see key-rotation.md); its code stays after the tests.
- A manual "roll back to the previous version" is not planned: `app.old` is removed after a good update.
- The bundle download uses the release asset URL and is checked with the metadata, not with the TUF target downloader
  (assets are not under one base URL). To confirm while implementing.
