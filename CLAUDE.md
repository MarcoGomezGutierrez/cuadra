# Cuadra

Personal app to plan project hours from Jira. Read this file before changing anything.
This repository is public: never add URLs, client names or personal data here.

## Rules

### Architecture
1. Web in Vite + TypeScript, secured FastAPI backend, SQLite. The API also serves the built web.
2. Everything runs on the user's computer, with no server and no Docker. It is never deployed to production. It opens from the desktop like an application. It runs from a self-contained bundle (its own Python) published with each release.

### Working day and calendar
3. Monday to Thursday 8h 45m, Friday 6h 30m. Configurable.
4. 7h days (Friday included) during some periods: July and August, and some days of December and January up to 6 January.
5. Public holidays and vacation do not count as working time. They are configured in the app when they cannot be imported from Sesame.

### Projects and allocations
6. Each project has an allocation percentage defined in phases. A change never alters the past.
7. The end date is optional.
8. The percentage applies to real working hours, counted from the real start of the phase.
9. Hours are read from the company Jira, not from a client's Jira.
10. Each project configures where its hours are read from. Two boards of the same Jira project can be different app projects.
11. Hours that match no project count as internal.

### Calculation and recommendations
12. Show hours per week, month and quarter.
13. The weekly recommendation makes up for lagging projects **within the working day**, never by adding overtime.
14. If a gap cannot be recovered in one week, spread it up to the end of the project. If that is not possible either, get as close as possible.
15. Green when the allocation is not exceeded, red when it is exceeded, and a warning when far below it.

### Interface
16. Side menu, main screen with day and week and a reload button, settings, history of deactivated projects, and a tutorial on how to link projects.
17. Company brand colours and dark mode.
18. Vacation is shown in a yearly calendar split by month, like Sesame. A range is selected with two clicks (from and to). No cards below the calendar.
19. Spanish and English. The language selector is above the log out button and also in Preferences.
20. Dropdown lists are styled and controls are properly aligned.

### Repository
21. Public GitHub repository. Commit messages, script names and README in English.
22. The database is never committed.
23. Anyone needs nothing installed (no Docker, Python or Node) and only one command, without downloading the repository: `get.ps1` on Windows, `get.sh` on macOS and Linux. The same command updates the app. Administrator rights and restarts are never required.
24. The installers read a **published release tag**, never `main`. They download the bundle of that version for the system and replace `app/` only: `data/` (database, key, backups) is never touched.
25. A `v*` tag publishes the bundles and the stamped installers through `.github/workflows/release.yml`, only after the CI passes (tests, web build and a smoke test on each system). A tag with a suffix (for example `-rc1`) is a pre-release and never becomes the latest release. Nothing personal goes into the bundles: no `.env`, database, key, token or backup.
26. Data is never lost when updating or changing system. Every schema change is a numbered migration; the app backs up the database before migrating and refuses to open data from a newer version.

## Backend structure
The API is layered: **controllers -> services -> repository -> models**, with schemas, integrations and utilities beside them. Code in `backend/app/` goes where this table says. Do not invent a place, do not put code in the wrong layer "just this once", and do not create new top-level folders without updating this section.

| Folder | What goes here | Must not |
|---|---|---|
| `main.py` | Creates the app, registers the middleware, the error handler and the routers listed in `controllers/__init__.py`, mounts the web | Routes, schemas, queries, helpers, business logic |
| `config/` | Environment settings (`settings.py`) | Business rules |
| `database/` | Engine and session, `Base`, migrations, backup | Queries of the domain |
| `models/` | SQLAlchemy tables, one file per aggregate, registered in `models/__init__.py` | Logic, queries |
| `schemas/` | Pydantic input validation, one file per domain; messages with `tr(es, en)` | Database access, FastAPI, services |
| `repository/` | Every query of the database (`<domain>_repository.py`), plain functions that receive the session | `commit()`, business rules, FastAPI |
| `services/` | Business logic and use cases (`<domain>_service.py`), pure calculation in `engine.py`. Owns the transaction (`db.commit()`), returns dicts or dataclasses | FastAPI or HTTP types, raising `HTTPException` |
| `integrations/` | Clients and parsers of external systems (Jira, ICS). One subfolder per family, e.g. `attendance/` with one importer per time-clock provider that returns the common `ParsedMonth` (see `docs/attendance-import.md`) | Database, FastAPI, business rules |
| `controllers/` | HTTP routes only (`<domain>_controller.py`): validate with a schema, call one service, return its result. `dependencies.py` holds the FastAPI dependencies | Queries, business rules, `commit()` |
| `middleware/` | Request and response middleware | Routes |
| `utils/`, `constants/` | Small shared helpers (`tr`, dates, crypto) and shared values | Domain logic |
| `exceptions.py` | `AppError(status, message)`, the only error services and integrations raise. `main.py` turns it into the HTTP response | |

Rules:
- B1. Imports only go downwards: controller -> service -> repository -> model. A layer never imports the one above it.
- B2. A new feature is a vertical slice: model (+ migration, rule D), schema, repository, service, controller, then the router in `controllers/__init__.py`, texts in Spanish and English (rule B) and a test.
- B3. Naming is `snake_case` with the layer as suffix: `project_controller.py`, `project_service.py`, `project_repository.py`. Models and schemas use the plain domain name (`models/project.py`, `schemas/project.py`).
- B4. Time comes from `dates.today()` (call it through the module so tests can replace it), never from `datetime.now()` in a service.
- B5. Pure calculation (no database, no network) stays in `services/engine.py` or a similar module and is tested without HTTP.
- B6. Tests mirror the folders (`tests/controllers`, `tests/services`, `tests/database`). `tests/test_architecture.py` enforces B1; when it fails, fix the code, not the test.
- B7. Quality: functions do one thing, no copy-paste between services, no dead code, no commented-out code. `ruff check` with `E,F,I` must be clean.
- B8. Before moving or renaming a module, search for every use of it (scripts call `app.main:app` and `app.database.backup`).

## Working agreements
- A. Jira is read-only. Never write to it.
- B. Every new user-facing text is added in Spanish and English: `frontend/src/locales/es.tsx` and `en.tsx`, and `tr(es, en)` in the backend.
- C. Never commit `.env`, tokens or backups.
- D. Warn before changing the database schema. Every schema change needs a numbered step in `backend/app/database/migrations.py` and a test; never edit a published step.
- E. Before delivering, run the tests and build the frontend.
- F. `scripts/get.ps1` runs through `iex`: keep it ASCII only and without BOM. The placeholders `__VERSION__` and `__REPO__` in `get.ps1` and `get.sh` are stamped by the release workflow. Keep `scripts/windows` and `scripts/unix` in step.
- G. Create and push a version tag only when the user asks, after the tests, the frontend build and the installers have been validated.
- H. Branches: work in a branch created from `develop` and open a pull request into `develop`; merge with a merge commit, never squash. `main` does not change during development: it is updated only when a version is published, with one pull request from `develop` (the `pr-source` check rejects any other source) and then the `v*` tag is created on `main`. Users never run `develop` or `main`, they only get tags. Only the owner merges (rulesets `protect-develop` and `protect-main`); never open a pull request into `main`, merge one or change a ruleset without being asked.
- I. Never commit before the owner has validated the behaviour in the browser. Do not commit per change: develop the whole piece of work, let the owner try it, and only when they approve split it into topic commits. If two pieces touch the same files, finish and validate one before starting the next. Starting the servers for the owner to test is fine; committing is not.
- J. Every alert that appears as the result of something (saved, checked, failed, read from Jira, imported, copied) is the `Dismissible` component of `frontend/src/ui.tsx`, with its kind (`success`, `error`, `warning` or `info`). Never a fixed box and never a new copy of its logic: the format, the duration of each kind, the countdown bar, the pause while the mouse or the focus is on it and the × to close it by hand are the same everywhere, and they live only there. In the settings pages call `notify(kind, text)`, which already uses it. `Alert` is only for a condition that stays true on a screen (no data yet, a missing setting, a load error). Before writing any message, decide which of the two it is.

## Checks
- Backend, from `backend/`: `python -m pytest` (`uv run python -m pytest` if Python is not installed). The tests use a temporary data folder and never touch real data.
- Backend lint, from `backend/`: `uv run --with ruff ruff check app tests --select E,F,I --ignore E501`.
- Frontend, from `frontend/`: `npm run build`.
- Bundle, after building the web: `bash packaging/build.sh <target>`. The CI also smoke-tests it on Windows, macOS and Linux.
