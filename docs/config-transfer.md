# Export and import (Settings > Export and import)

There is no cloud, so everything the app knows can be saved in one file and brought to another computer running Cuadra.

## What the file carries

Every table of the database except `users`: settings, projects with their sources and phases, special periods, days off,
telework phases, attendance months with their days and clock-ins, the labels the user classified, the Jira hours and the
log of Jira reads. The login password never travels: each computer creates its own.

A new table must be handled by `services/transfer_engine.py`; a test fails if one is forgotten.

## Secrets

The Jira token, the calendar link and the Clockwork link are personal. They are taken out of the settings and, only if a
file password is given (8 characters or more), they travel encrypted with it (scrypt + Fernet, a random salt per file).
On import they are encrypted again with the key of the computer. Without a password the file carries none of them and
they must be typed again. The Jira token is stored on disk with the key of each computer, so it cannot be copied as it is.

## File format

JSON: `format` (`cuadra-export`), `version` (format, 1), `schema` (database version of the sender), `app_version`,
`exported_at`, `tables` and `secrets` (or null). A file with a newer `version` or `schema` than the app is refused. A file
from an older schema is accepted: tables or columns it does not have take their defaults.

## Import

The file is read and checked first (`POST /api/transfer/inspect`) and the screen shows, per kind of data, what is in the
file, what there is here and what would be added. Then there are two modes (`POST /api/transfer/import`):

- **Merge** (default): adds what does not exist here and leaves everything else as it is; nothing is overwritten. A project
  is the same one if the name matches (an existing project keeps its own sources and phases), a day off by its date, a
  period by name and dates, a telework phase by start date, an attendance month by provider, month and status, a Jira hour
  by its id, a setting by its key. The Jira hours of a project follow the local project of that name.
- **Replace**: makes a backup of the database (`backups/`), empties the data tables and brings the file in, in one
  transaction. If anything fails nothing is changed. It is the merge into an empty database, so both modes share one code path.

Identifiers are renumbered on import and every reference follows them. Nothing is written until the whole file has been
checked, and a wrong file password stops the import before any change.
