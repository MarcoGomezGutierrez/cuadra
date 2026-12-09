# Cuadra

A local, single-user app to plan your project hours from your Jira worklogs.

You tell Cuadra which projects you work on and what percentage of your time is assigned to each one. It reads the hours you logged in Jira, compares them with your target, and recommends how many hours to log on each project this week to get back on track.

The interface is available in **English** and **Spanish**. Choose it on the first screen or in *Configuration → Preferences*.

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
├─ scripts/            PowerShell scripts used by the launchers
├─ docker-compose.yml  The three services: db, api, web
├─ install.cmd         Windows: build, create the desktop shortcut and open the app
└─ backup.cmd          Windows: dump the database to backups/
```

## Requirements

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (or Docker Engine with Compose v2).
- Git, or download the repository as a ZIP.
- A **Jira Cloud** site (`https://your-site.atlassian.net`). Jira Server and Data Center are not supported.
- An internet connection for the first install.

You do **not** need to install Python, Node.js or PostgreSQL to use the app.

## Installation

### Windows

1. Install Docker Desktop and start it.
2. Clone the repository:

   ```powershell
   git clone https://github.com/<user>/cuadra.git
   cd cuadra
   ```

3. Double-click `install.cmd`. It:
   - creates a `.env` file with random secrets, if there is none;
   - downloads the published images (or builds them locally if none are available) and starts the containers;
   - creates a **Cuadra** shortcut on your desktop;
   - opens the app.

The first install takes a few minutes. From then on, use the desktop shortcut.

### macOS and Linux

The launcher scripts are Windows only, so create `.env` yourself (once) and use Compose directly:

```bash
git clone https://github.com/<user>/cuadra.git
cd cuadra
printf 'POSTGRES_PASSWORD=%s\nAPP_SECRET_KEY=%s\n' "$(openssl rand -hex 32)" "$(openssl rand -hex 32)" > .env
docker compose up -d --build
```

Then open http://localhost:8737.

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

`.env` lives in the repository root and is ignored by Git. See the commands above to create it.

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

Run them from the repository folder.

| Task | Command |
|---|---|
| Start | Desktop shortcut, or `docker compose up -d` |
| Stop | `docker compose stop` |
| Status | `docker compose ps` |
| API logs | `docker compose logs api --tail 150` |
| Update | `git pull`, then `install.cmd` (or `docker compose up -d --build`) |
| Delete all data | `docker compose down -v` (**cannot be undone**) |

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
| The `api` container fails with a password authentication error | The volume was created with a different `.env`. Restore the old `.env`, or delete the data with `docker compose down -v` |
| Port 8737 is in use | Change it in `docker-compose.yml` and in `$Url` in `scripts/common.ps1` |
| Jira rejects the credentials | Check the email and create a new token without scopes |
| Hours are missing or shown as *Internal* | Check the project sources and click *Reload from Jira* |
| Error 500 | Run `docker compose logs api --tail 150` and look for the traceback |
| Forgotten password | `docker compose exec db psql -U cuadra -d cuadra -c "delete from users;"`, then reload the page and create a new one. Your data is kept |

## Releases

Pushing a version tag publishes a release and the Docker images (`cuadra-api` and `cuadra-web`) to GitHub Container Registry:

```bash
git tag v1.0.0
git push origin v1.0.0
```

`install.cmd` downloads those images; `docker compose up -d --build` builds them from the source instead. To pin a version, set `CUADRA_VERSION=v1.0.0` in `.env`. After the first release, set both packages to **public** in the repository's Packages settings so anyone can download them.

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
