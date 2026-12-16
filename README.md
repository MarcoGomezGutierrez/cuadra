# Cuadra

A local, single-user app to plan your project hours from your Jira worklogs.

You tell Cuadra which projects you work on and what percentage of your time is assigned to each one. It reads the hours you logged in Jira, compares them with your target, and recommends how many hours to log on each project this week to get back on track.

The interface is available in **English** and **Spanish**. Choose it on the first screen or in *Configuration → Preferences*.

## Install

You need **nothing installed**: no Docker, Python, Node.js or database, no administrator rights and no restart. One command installs the latest release, and the same command updates it.

**Windows** (PowerShell):

```powershell
irm https://github.com/MarcoGomezGutierrez/cuadra/releases/latest/download/get.ps1 | iex
```

**macOS and Linux**:

```bash
curl -fsSL https://github.com/MarcoGomezGutierrez/cuadra/releases/latest/download/get.sh | bash
```

```mermaid
flowchart LR
    A[Run the command] --> B[Downloads Cuadra<br/>with its own Python]
    B --> C[Creates the shortcut]
    C --> D[Opens the app]
    D --> E[http://localhost:8737]
```

- **First run:** installs, adds a **Cuadra** shortcut (desktop and Start menu on Windows, Applications on macOS, applications menu on Linux) and opens the app in its own window.
- **Update:** run the same command again. Your data is never touched.
- **Pin a version:** replace `latest/download` with `download/v2.0.0` (any [release](https://github.com/MarcoGomezGutierrez/cuadra/releases) tag).
- **Where it is installed:** `%LOCALAPPDATA%\Cuadra` on Windows, `~/.local/share/cuadra` on macOS and Linux. Inside, `app/` is replaced on every update and `data/` holds your database, key and backups. Set `CUADRA_HOME` before the command to use another folder.
- **While you use it:** the shortcut starts Cuadra in the background and keeps it running until you sign out or [stop it](#everyday-commands).
- **Coming from the old Docker version?** The installer stops its containers and moves its files to an `old-docker` folder. Its data is not imported.

You do need a **Jira Cloud** site (`https://your-site.atlassian.net`); Jira Server and Data Center are not supported.

## Features

- Projects with an allocation percentage split into dated phases (changing it does not rewrite the past).
- Daily and weekly plan, plus week, month, quarter and custom date range reports.
- Click any KPI in Planning to see where its figure comes from.
- Working time balance since 1 January: hours logged compared with your working day, with manual monthly adjustments for hours that were logged wrong.
- Over/under indicators and a weekly rebalancing recommendation.
- Configurable working week, special periods (for example, shorter summer days) and a yearly calendar for holidays, vacations and absences.
- History of finished projects, light and dark themes, English and Spanish.
- Read-only access to Jira: Cuadra never writes to it.
- Attendance import: load the monthly "time worked" PDF of your time-clock app (Sesame for now), review and fix each month as a draft, compare it with your calendar and with Jira, and validate it. Holidays and vacations from the PDF are linked to the calendar. The PDF is read on your computer; your name and ID are never stored.
- Telework: the share of your worked hours done from home in a moving window, against a target you define in phases, with a recommendation of how to split today between onsite and telework.

## Tech stack

| Layer | Technology |
|---|---|
| Web | React, TypeScript, Vite |
| API | FastAPI, SQLAlchemy (Python 3.13); it also serves the web |
| Database | SQLite, a single file |
| Runtime | A bundle with its own Python, local only. No Docker |

```
cuadra/
├─ backend/            FastAPI app in layers (controllers, services, repository, models, schemas), migrations and tests
├─ frontend/           React app
├─ packaging/          build.sh: builds the self-contained bundle of each system
├─ scripts/            get.* installers (attached to every release); windows/ and unix/ launchers
└─ .github/workflows/  CI and release
```

## Your data

**There is nothing to create or run by hand.**

- Everything is in the `data/` folder: `cuadra.db` (the database) and `secret.key`, which encrypts the Jira token and signs sessions. Do not delete `secret.key` while you want to keep your data.
- Updating replaces `app/` only; `data/` is never touched, and it is not affected by which version you install.
- A new version that changes the data model migrates it automatically when it starts, after saving a backup in `data/backups` (the last 5 are kept). If a migration fails, the app does not start and tells you where the backup is. If your data is newer than the app, it refuses to open it and leaves it untouched: install the latest version.

## Configuration

### Settings

Nothing needs to be set for a normal install. These environment variables exist for special cases:

| Variable | Purpose |
|---|---|
| `CUADRA_HOME` | Install folder, read by the installer. Default: see [Install](#install) |
| `CUADRA_PORT` | Port of the app, read by the launchers. Default `8737` |
| `DATA_DIR` | Folder of `cuadra.db` and `secret.key`. The launchers set it to `data/` |
| `APP_SECRET_KEY` | Overrides `secret.key`. At least 32 characters |
| `TIMEZONE` | Time zone used to date worklogs. Default `Europe/Madrid` |

### First run

1. **Create your password** (at least 8 characters). There is a single local user.
2. **Connect Jira** in *Configuration → Jira*:
   1. Create a token at [Atlassian API tokens](https://id.atlassian.com/manage-profile/security/api-tokens) with **Create API token** (without scopes; scoped tokens do not work). Tokens expire, one year at most.
   2. Enter your Jira URL (replace the default one), your Atlassian email and the token.
   3. Click *Test and save*.
3. **Set your working week** in *Configuration → Working time*. The default is 8h 45m Monday to Thursday and 6h 30m on Friday. Add special periods there too.
4. **Add days off** in *Configuration → Holidays and leave*: click the first day, then the last one (twice on the same day for a single day), choose the type and save.
5. **Add your projects** in *Projects*. Each one needs a name, at least one source and one or more phases.

### Project sources

The source tells Cuadra which Jira worklogs belong to a project.

| Where you log hours | Source type | Value |
|---|---|---|
| A single issue | *Single issue* | `ABC-1` |
| An epic and its issues | *Epic* | `ABC-10` |
| A custom filter | *JQL query* | `project = ABC AND labels = x` (no `ORDER BY`) |
| The issues of a board | *Board* | Board URL or number |
| A whole Jira project | *Whole Jira project* | `ABC` |

If an issue matches several sources, the most specific one wins, in the order of the table. Subtasks inherit from their parent. Hours that match no active project are shown as *Internal*.

### Phases

A phase is a start date, an optional end date and a percentage. The balance is counted from the first phase, so use the real date your assignment started and add your days off from that date. When your allocation changes, add a new phase instead of editing the old one.

### Importing days off from a calendar (optional)

Instead of marking days by hand, you can import all-day events from an `.ics` file or a published link (Outlook or Google Calendar only). Events are selected by keywords in their title. Some organisations do not allow publishing calendars.

## How the numbers are calculated

- **Day capacity**: the working week (or the special period) minus holidays, vacations and absences.
- **Assigned**: the sum of each day's capacity times the percentage in force that day.
- **Balance**: assigned minus logged, from the first phase to the Monday of the current week.
- **Recommended**: this week's assigned hours plus the balance, limited by the maximum adjustment per project. The total does not exceed the assigned hours unless you allow overtime in *Configuration → Planning*.
- **Colours**: red if you logged more than assigned, green if not, amber if you are well below.

Click *Reload from Jira* after logging or fixing hours.

## Adding a language

Copy `frontend/src/locales/en.tsx`, translate it and register it in `frontend/src/i18n.ts`; the build fails if a text is missing. Backend messages are in `tr("Spanish", "English")` calls and `backend/app/utils/i18n.py`, which currently supports these two languages.

## Everyday commands

Run them from the `app/scripts` folder inside the install folder.

| Task | Windows | macOS and Linux |
|---|---|---|
| Start | **Cuadra** shortcut | **Cuadra** launcher, or `cuadra.sh` |
| Stop | `stop.ps1` | `cuadra.sh stop` |
| Backup | `backup.ps1` | `backup.sh` |
| Update | Run the install command again | Run the install command again |
| Uninstall | Stop it, then delete the install folder (**this deletes your data**) | Same |

Logs are in `data/cuadra.log` and `data/cuadra-error.log`.

## Backup and restore

Backups are SQLite files in `data/backups`: the app makes one before every migration, and `backup.ps1` / `backup.sh` make one on demand. Keep `secret.key` with them: the stored Jira token can only be decrypted with it.

To restore one: stop Cuadra, delete `cuadra.db-wal` and `cuadra.db-shm` if they exist, copy the backup over `data/cuadra.db` and start Cuadra.

## Troubleshooting

| Problem | Solution |
|---|---|
| The app does not start | Read `data/cuadra-error.log` |
| Port 8737 is in use | Stop the other program, or set `CUADRA_PORT` to another port before starting. If it is the old Docker version, run `docker compose down` in its folder |
| Windows SmartScreen or an antivirus blocks it | The bundle is not code-signed. Allow it, or ask your IT team |
| "Data from a newer version" | Install the latest version; your data was not modified |
| Jira rejects the credentials | Check the email and create a new token without scopes |
| Hours are missing or shown as *Internal* | Check the project sources and click *Reload from Jira* |
| Forgotten password | Stop Cuadra and run `app/python/python.exe -c "import sqlite3; c = sqlite3.connect('data/cuadra.db'); c.execute('delete from users'); c.commit()"` (on macOS and Linux, `app/python/bin/python3`) from the install folder. Reload the page and create a new one. Your data is kept |

## Releases

Pushing a version tag publishes everything, and only if the tests, the web build and a smoke test of the bundle on Ubuntu, Windows and macOS pass. The installers always read a **published tag**, never `main`.

```bash
git tag v2.0.0
git push origin v2.0.0
```

A tag with a suffix (`v2.0.0-rc1`) is published as a pre-release and never becomes the one the install command downloads. To try it, use its own URL: `.../releases/download/v2.0.0-rc1/get.ps1`.

The [workflow](.github/workflows/release.yml) publishes the three bundles (`cuadra-windows-x64.zip`, `cuadra-macos-arm64.tar.gz`, `cuadra-linux-x64.tar.gz`) and the `get.ps1` and `get.sh` installers, stamped with the version.

## Development

Requirements: Python 3.13 and Node.js 22. If you do not have Python, [uv](https://docs.astral.sh/uv/) installs it for you.

Development never touches an installed Cuadra: it uses its own database (`backend/data`, ignored by Git), other ports and a separate cookie jar (see below). Nothing here changes what a release publishes; only a `v*` tag does.

**API** (http://localhost:8000):

```bash
cd backend
uv venv --python 3.13            # or: python -m venv .venv
uv pip install -r requirements-dev.txt   # or: pip install -r requirements-dev.txt
uv run uvicorn app.main:app --reload --port 8000
```

**Web** (proxies `/api` to port 8000), in another terminal:

```bash
cd frontend
npm ci
npm run dev
```

Open **http://127.0.0.1:5173**, not `localhost`. The session cookie has the same name in every Cuadra and cookies ignore ports, so signing in on `localhost:5173` would sign you out of an installed Cuadra (which runs on `localhost:8737`).

**Tests** (from `backend/`). They use a temporary data folder, so there is nothing to configure:

```bash
uv run python -m pytest          # or: python -m pytest
```

**Checking the built web served by the API** (as in an install, without building a bundle): run `npm run build` in `frontend/`, then start the API with `WEB_DIR=../frontend/dist` and a throwaway `DATA_DIR`.

**Backend structure:** the API is layered (controllers -> services -> repository -> models). The folder map and the rules for adding code are in [CLAUDE.md](CLAUDE.md#backend-structure); `tests/test_architecture.py` checks the import rules. Lint with `uv run --with ruff ruff check app tests --select E,F,I --ignore E501`.

**Changing the data model:** add a numbered step to `MIGRATIONS` in `backend/app/database/migrations.py` and a test for it; never edit a published step. Users' data is migrated when the app starts.

**Building a bundle** (needs `curl`, `tar`, `zip` and Python 3.13): build the web with `npm run build` in `frontend/`, then run `bash packaging/build.sh linux-x64 dist`. The targets are `windows-x64`, `macos-arm64` and `linux-x64`.

## Security

- The app only listens on `127.0.0.1`. It is not meant to be deployed to a server or exposed to a network.
- It runs with your user's permissions, and its data lives in your user profile.
- Passwords are hashed with Argon2; sessions use an `HttpOnly`, `SameSite=Strict` cookie.
- The Jira token and the calendar link are stored encrypted.

## Limitations

- No direct integration with time-tracking tools: days off are added by hand or imported from a calendar.
- macOS is supported on Apple Silicon only: `cryptography` no longer publishes wheels for Intel Macs.
- The bundles are not code-signed, so SmartScreen or an antivirus may warn.
- Single user and single computer: there is no sync between computers; use the backups to move your data.
