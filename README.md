# Cuadra

A local, single-user app to plan your project hours from your Jira worklogs.

You tell Cuadra which projects you work on and what percentage of your time is assigned to each one. It reads the hours you logged in Jira, compares them with your target, and recommends how many hours to log on each project this week to get back on track.

The interface is available in **English** and **Spanish**. Choose it on the first screen or in *Configuration → Preferences*.

## Install

You only need **[Docker](https://www.docker.com/products/docker-desktop/)** running. No Git, and nothing to download by hand: one command installs the latest release, and the same command updates it.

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
    A[Run the command] --> B[Downloads the release files]
    B --> C[Downloads the Docker images]
    C --> D[Starts the app]
    D --> E[http://localhost:8737]
```

- **First run:** creates your secrets (`.env`), starts the app and, on Windows, adds a **Cuadra** shortcut to the desktop.
- **Update:** run the same command again. Your data and `.env` are kept.
- **Pin a version:** replace `latest/download` with `download/v1.0.0` (any [release](https://github.com/MarcoGomezGutierrez/cuadra/releases) tag).
- **Where it is installed:** `%LOCALAPPDATA%\Cuadra` on Windows, `~/.local/share/cuadra` on macOS and Linux. Run the [everyday commands](#everyday-commands) from there. To use another folder, set `CUADRA_HOME` before the command.
- **Already installed from a clone?** Set `CUADRA_HOME` to the clone folder, or copy its `.env` into the new install folder. Your data is tied to that `.env`.

You do **not** need Python, Node.js or PostgreSQL. You do need a **Jira Cloud** site (`https://your-site.atlassian.net`); Jira Server and Data Center are not supported.

<details>
<summary><b>Other ways to install</b></summary>

| Way | When | How |
|---|---|---|
| **From the source** | You want to read or change the code | `git clone https://github.com/MarcoGomezGutierrez/cuadra.git`, then `install.cmd -Build` (Windows) or `scripts/install.sh --build` (macOS / Linux). It builds the images instead of downloading them |
| **From a clone, with the published images** | You cloned but do not want to build | `install.cmd` (Windows) or `scripts/install.sh` (macOS / Linux) |
| **Docker Compose only** | You prefer no scripts | In a folder with `docker-compose.yml` (from a [release](https://github.com/MarcoGomezGutierrez/cuadra/releases) or a clone), create `.env` as shown below, then `docker compose up -d` |

`.env` for the Compose-only way (run once; keep the file, your data depends on it):

```bash
printf 'POSTGRES_PASSWORD=%s\nAPP_SECRET_KEY=%s\n' "$(openssl rand -hex 32)" "$(openssl rand -hex 32)" > .env
```

Then open http://localhost:8737.

</details>

## Features

- Projects with an allocation percentage split into dated phases (changing it does not rewrite the past).
- Daily and weekly plan, plus week, month, quarter and custom date range reports.
- Click any KPI in Planning to see where its figure comes from.
- Working time balance since 1 January: hours logged compared with your working day, with manual monthly adjustments for hours that were logged wrong.
- Over/under indicators and a weekly rebalancing recommendation.
- Configurable working week, special periods (for example, shorter summer days) and a yearly calendar for holidays, vacations and absences.
- History of finished projects, light and dark themes, English and Spanish.
- Read-only access to Jira: Cuadra never writes to it.

## Tech stack

| Layer | Technology |
|---|---|
| Web | React, TypeScript, Vite, served by nginx |
| API | FastAPI, SQLAlchemy (Python 3.13) |
| Database | PostgreSQL 17 |
| Runtime | Docker Compose, local only |

```
cuadra/
├─ backend/            FastAPI app and tests
├─ frontend/           React app and nginx config
├─ scripts/            Launchers and installers (PowerShell and shell)
├─ .github/workflows/  Release: publishes the images and the installers
├─ docker-compose.yml  The three services: db, api, web
├─ install.cmd         Windows: install or update, create the desktop shortcut
└─ backup.cmd          Windows: dump the database to backups/
```

## Database

**There is nothing to create or run by hand.**

- Compose starts PostgreSQL and creates the `cuadra` database and user, with the password from `.env`.
- The API creates the tables the first time it starts.
- Data is stored in the Docker volume `cuadra_pgdata`, not in the repository folder. A fresh install on another computer starts empty.
- The database port is not published; only the app can reach it.

To look inside it:

```bash
docker compose exec db psql -U cuadra -d cuadra
```

## Configuration

### Environment variables

`.env` lives in the install folder (the repository root if you cloned it) and is ignored by Git. The installer creates it.

| Variable | Purpose |
|---|---|
| `POSTGRES_PASSWORD` | Database password. Use only letters and digits |
| `APP_SECRET_KEY` | Signs sessions and encrypts the Jira token. At least 32 characters |

The time zone used to date worklogs is `Europe/Madrid`. To change it, edit `TIMEZONE` in `docker-compose.yml` and run the installation again.

Never commit `.env`, and do not delete it while you want to keep your data.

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

Copy `frontend/src/locales/en.tsx`, translate it and register it in `frontend/src/i18n.ts`; the build fails if a text is missing. Backend messages are in `tr("Spanish", "English")` calls and `backend/app/i18n.py`, which currently supports these two languages.

## Everyday commands

Run them from the install folder.

| Task | Command |
|---|---|
| Start | Desktop shortcut, or `docker compose up -d` |
| Stop | `docker compose stop` |
| Status | `docker compose ps` |
| API logs | `docker compose logs api --tail 150` |
| Update | Run the install command again (from a clone: `git pull`, then `install.cmd -Build`) |
| Delete all data | `docker compose down -v` (**cannot be undone**) |
| Uninstall | `docker compose down -v` (**deletes your data**), then delete the install folder |

## Backup and restore (optional)

On Windows, `backup.cmd` writes an SQL dump to `backups/`. Elsewhere:

```bash
mkdir -p backups
docker compose exec -T db pg_dump -U cuadra -d cuadra > backups/cuadra.sql
```

To restore a dump, replacing all current data (replace the file name):

```bash
docker compose down -v
docker compose up -d --wait db
docker compose cp backups/cuadra.sql db:/tmp/restore.sql
docker compose exec -T db psql -U cuadra -d cuadra -v ON_ERROR_STOP=1 -f /tmp/restore.sql
docker compose up -d
```

The stored Jira token can only be decrypted with the same `APP_SECRET_KEY`. With a different one, enter the token again.

## Troubleshooting

| Problem | Solution |
|---|---|
| Docker does not respond | Open Docker Desktop, wait until it is running and try again |
| The `api` container fails with a password authentication error | The volume was created with a different `.env` (for example, you switched from a clone to the one-command install). Restore the old `.env`, or delete the data with `docker compose down -v` |
| Port 8737 is in use | Change it in `docker-compose.yml` and in `$Url` in `scripts/common.ps1` |
| Jira rejects the credentials | Check the email and create a new token without scopes |
| Hours are missing or shown as *Internal* | Check the project sources and click *Reload from Jira* |
| Error 500 | Run `docker compose logs api --tail 150` and look for the traceback |
| Forgotten password | `docker compose exec db psql -U cuadra -d cuadra -c "delete from users;"`, then reload the page and create a new one. Your data is kept |

## Releases

Pushing a version tag publishes everything. The installers always read a **published tag**, never `main`.

```bash
git tag v1.0.0
git push origin v1.0.0
```

The [workflow](.github/workflows/release.yml) then:

| Publishes | Used by |
|---|---|
| Docker images `cuadra-api` and `cuadra-web` (tagged with the version and `latest`) in GitHub Container Registry | The installers, which download them |
| `cuadra.zip` and `cuadra.tar.gz`: Compose file, scripts and a `VERSION` file | The installers |
| `get.ps1` and `get.sh`, stamped with the version | The one-line install commands |

The installer pins `CUADRA_VERSION` in `.env` to the release, so images and files always match. The packages must be public for anyone to download them.

## Development

Requirements: Python 3.13 and Node.js 22.

The Compose database is not reachable from your machine, so start a separate one for development:

```bash
docker run -d --name cuadra-dev-db -e POSTGRES_USER=cuadra -e POSTGRES_PASSWORD=cuadra -e POSTGRES_DB=cuadra -p 127.0.0.1:5432:5432 postgres:17-alpine
```

**API** (http://localhost:8000):

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
export DATABASE_URL=postgresql+psycopg://cuadra:cuadra@localhost:5432/cuadra
export APP_SECRET_KEY=development-only-secret-key-0123456789
uvicorn app.main:app --reload --port 8000
```

In PowerShell, set variables with `$env:NAME="value"` instead of `export`.

**Web** (http://localhost:5173, proxies `/api` to port 8000):

```bash
cd frontend
npm ci
npm run dev
```

**Tests** (from `backend/`, with the virtual environment active and `APP_SECRET_KEY` set). The API tests **drop all tables**, so use a separate database whose name contains `test`:

```bash
docker exec cuadra-dev-db createdb -U cuadra cuadra_test
DATABASE_URL=postgresql+psycopg://cuadra:cuadra@localhost:5432/cuadra_test pytest
```

## Security

- The app only listens on `127.0.0.1`. It is not meant to be deployed to a server or exposed to a network.
- Passwords are hashed with Argon2; sessions use an `HttpOnly`, `SameSite=Strict` cookie.
- The Jira token and the calendar link are stored encrypted.

## Limitations

- No direct integration with time-tracking tools: days off are added by hand or imported from a calendar.
- No database migrations: if a future version changes the data model, existing data may need to be recreated.
