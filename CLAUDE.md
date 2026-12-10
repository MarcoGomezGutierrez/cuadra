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

## Working agreements
- A. Jira is read-only. Never write to it.
- B. Every new user-facing text is added in Spanish and English: `frontend/src/locales/es.tsx` and `en.tsx`, and `tr(es, en)` in the backend.
- C. Never commit `.env`, tokens or backups.
- D. Warn before changing the database schema. Every schema change needs a numbered step in `backend/app/migrations.py` and a test; never edit a published step.
- E. Before delivering, run the tests and build the frontend.
- F. `scripts/get.ps1` runs through `iex`: keep it ASCII only and without BOM. The placeholders `__VERSION__` and `__REPO__` in `get.ps1` and `get.sh` are stamped by the release workflow. Keep `scripts/windows` and `scripts/unix` in step.
- G. Create and push a version tag only when the user asks, after the tests, the frontend build and the installers have been validated.
- H. Work in a branch: `main` is the development line and users never run it, they only get tags.

## Checks
- Backend, from `backend/`: `python -m pytest`. The tests use a temporary data folder and never touch real data.
- Frontend, from `frontend/`: `npm run build`.
- Bundle, after building the web: `bash packaging/build.sh <target>`. The CI also smoke-tests it on Windows, macOS and Linux.
