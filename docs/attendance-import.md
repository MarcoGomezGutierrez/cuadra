# Attendance import and telework (design notes)

Status: **implemented** (branch `feature/sesame-import`): phases 1, 2 and 3 in one task, split into commits. The guide "How to download the PDF" is one component
(`SesameGuide.tsx`, texts under `attendance.guide`) shown in the tutorial and in a modal opened from the Attendance page;
the anonymised screenshot is `frontend/public/tutorial/sesame-download.png`.
Everything here was agreed with the owner; do not invent behaviour that is not written here, ask instead.
No personal data, client names or URLs in this file (public repository).

## Goal

Let the user load the monthly "time worked" PDF of an external time-clock app (first provider: **Sesame**)
and use it to:

1. Fill working time, holidays, vacations and company days off without typing them.
2. Compare **provider (Sesame) vs Jira** hours per day, week and month.
3. Control the **telework percentage** and recommend how to split today's hours.

## Provider-agnostic model (important)

Future time-clock apps must reuse the same data model. Tables are named `attendance_*`, every row has a
`provider` column (`"sesame"` for now). Do not name anything after Sesame except the importer itself.

| Table | Content |
|---|---|
| `attendance_month` | provider, month, period start/end, generated-at, status (`draft` / `validated`), theoretical, worked and period balance minutes, **provider's accumulated balance** (stored apart from our own), `balance_reliable` flag |
| `attendance_day` | month, day, worked, theoretical, first in / last out, mode (onsite / web ...), day kind (holiday / vacation / company day / none), telework, onsite and possible-telework minutes, edited-by-user flag |
| `attendance_segment` | day, label, start, end, minutes, mode, class (telework / onsite / unknown) |
| `attendance_label` | provider, normalised label, class (telework / onsite), source (default / user) |
| `telework_phase` | start, optional end, target percentage, window in months (default 3) |

- Drafts live in the same tables with status `draft`, so they survive a page reload.
- Importers implement one interface (detect, parse to a common structure) and are registered by provider.
- `days_off.origin` gets the provider id (`"sesame"`) when a day is linked; no change to `days_off`.
  Add the kind `compensation` (a day off the company gives; not a holiday, not a vacation).
- Schema change: new tables only, needs numbered migration 2 + test (rule D). A previous app version will refuse the data.
- New dependency: `pypdf` (pure Python). Each PDF is sent as a raw request body, one call per file (no multipart dependency).

## Import flow

- The user can load **one PDF or all months at once**. The month comes from the period in the PDF text
  ("from D month YYYY to D month YYYY"); the file name is only a hint.
- Same month twice in a batch: keep the most recent "generated on", tell the user.
- Not a valid provider PDF: error "this is not a valid <provider> PDF". Looks like the provider's PDF but the
  layout changed: tell the user the app needs a fix and that a GitHub issue should be opened to report the bug.
- Every month goes to a **separate review area, editable, one collapsible section per month**.
  The user validates **each month on its own or all together**. A validated month leaves the review area.
- If the user already entered data by hand, the review shows a **comparison**. For each difference the user
  chooses one side. If both agree (for example the same vacation day entered by hand and in the PDF) it is
  marked "same" and, once validated, shown as **linked** in the calendar.
- A month already validated and uploaded again is shown as an update with the differences.
- Missing months are flagged so the user knows a month is not linked.
- The provider's theoretical schedule never rewrites the configured working week; it is compared and reported.
- Never store the national id or the person's name; read them only to check that the PDF is valid.

## What the PDF contains (Sesame, Spanish)

- Header: period, theoretical time, worked time, period balance, **accumulated balance of the year**.
- Per week and day: in/out, worked, theoretical, balance, mode (**Biométrico** = onsite, **Web** = from the web).
- Optional per-segment rows: "Trabajo - <type label>" with start/end and duration (the label is the company's
  clock-in type, e.g. normal / teletrabajo). Older months and some days have **no type label**, only the mode.
- Ranges: "Festivo · N días", "Vacaciones · N días", weekends "Sin tiempo teórico".
- The day total is not always the sum of its segments (differences of a minute): use the day total.
- A day still open ("07:32 / —", 0 worked) counts its full theoretical time as negative balance.

## Balance rules

- Store the provider's accumulated balance as is, apart from our own and Jira's figures.
- For a month still open the accumulated balance is **not reliable** (the open day counts as missing time):
  flag it and notify the user. Adjusted value = accumulated + theoretical time of the open day.
- Open months: import only what is already worked (not today). For the future import only vacations,
  holidays and company days off.

## Telework

Classification of a segment, never by one fixed word:

1. **Confirmed telework**: the type label is classified as telework.
2. **Onsite**: the type label is classified as onsite, or the mode is onsite.
3. **Possible telework**: mode Web without type label. Counted as telework (conservative) unless the user edits it.

- A default dictionary of labels (es, en ...) pre-classifies. Match only against the type label (never the whole
  line, never the mode column), whole word, accent and case insensitive.
- An unknown label pauses the import and asks the user once (telework or onsite); the answer is remembered.
- The percentage is shown as a range: confirmed vs including possible.
- Target: **percentage of worked hours** in a **moving window** (default 3 months: half before, half after today),
  defined in **phases** like project phases: start, optional end (open = until a new phase starts, which closes
  the previous one), percentage and window length. Default phase 30 %.
- Limit = target x total hours of the window (worked until yesterday + theoretical of the remaining working days,
  without holidays, vacations or company days off). Weekends, holidays and vacations never count.
- Status (margins configurable in the app): green up to the target; amber from the target to target + 5 points;
  red above that. Being far below only warns when the target is above 50 % and the real value is more than
  15 points under it (both values configurable).
- Page "Telework" (phases, KPI, chart) **plus** a small card in Planning with today's recommendation:
  "today: X h onsite, Y h telework", never adding overtime. Warn when the user is about to exceed the limit
  or has margin left.
- If months are missing in the window, compute with what exists and warn.

## Calendar

Holidays, vacations and company days off imported from the provider show a **linked** icon; the tooltip says
"Imported from Sesame" (provider name). A manual day that matches the provider's becomes linked on validation.

## UI and docs

- Menu entries "Attendance" and "Telework". Texts in Spanish and English.
- Tutorial section "How to download the PDF" with anonymised screenshots and numbered red boxes
  (menu entry, month arrows, view selector, download icon). Company logo, small logo and avatar replaced by
  generic placeholders. Screenshots must not contain real names, ids or logos.

## Where the code goes (backend layers, see CLAUDE.md)

| Piece | File |
|---|---|
| Common structure and importer interface (`ParsedMonth`, `ParsedDay`, `ParsedSegment`, `Importer`) | `integrations/attendance/base.py` |
| Registry by provider (`importer_for`) | `integrations/attendance/__init__.py` |
| Sesame PDF parser (the only place that knows Sesame's layout) | `integrations/attendance/sesame_pdf.py` |
| Tables | `models/attendance.py` (schema step 2 in `database/migrations.py`) |
| Queries | `repository/attendance_repository.py` |
| Telework / onsite classification (pure) | `services/attendance_engine.py` |
| Import, validate, discard | `services/attendance_service.py` |
| HTTP | `controllers/attendance_controller.py` (`/api/attendance/...`) |
| Comparisons (calendar, previous version, Jira per week, missing months; pure) | `services/attendance_comparison.py` |
| Telework phases, window, limit and today's split (pure) | `services/telework_engine.py` |
| Telework use cases | `services/telework_service.py`, `repository/telework_repository.py`, `controllers/telework_controller.py` |
| User-classified labels, phases | `models/attendance.py` (`AttendanceLabel`), `models/telework.py` (schema step 3) |
| Screens | `pages/Attendance.tsx` + `pages/AttendanceMonth.tsx` (review), `pages/Telework.tsx`, `TeleworkCard.tsx` (Planning) |

## Decisions taken in phase 1 (beyond the notes above)

- Parsing reads the text of the PDF with `pypdf`. The parser is a pure function over that text, tested with an
  invented document in the same format (never commit a real PDF).
- A document that looks like Sesame's but does not parse (a day line it does not understand, an unknown kind of
  day, missing header values, or totals that do not add up) is refused with the "layout changed, open a GitHub
  issue" message instead of storing doubtful data.
- Totals check: theoretical minutes must match exactly; worked minutes may differ by up to 1 minute per worked day,
  because each row is rounded to the minute while the total adds seconds.
- A month holds at most one draft and one validated version at the same time (unique on provider, month, status).
  Uploading a month again creates a draft; validating it replaces the validated one. If a draft with a more recent
  "generated on" already exists, the upload is ignored and the user is told.
- Open days (clock-in without clock-out) are stored with `open = true` and no worked time, and are not counted. The
  month gets `balance_reliable = false` and the theoretical time of its open days, so the adjusted accumulated
  balance is accumulated + that time.
- Ranges "Holiday", "Vacation" and "Sin tiempo teorico" are expanded to one row per day (weekends are not stored).
  The kind "company_day" is read from the label "Compensacion de jornada"; **that label is a guess**: any other
  unknown label is refused, so the real text will show up the first time it appears.
- Rest rows ("Descanso - Comida (no remunerado)", "Descanso - Café (no remunerado)") are recognised and left out: they
  are not stored and never count as worked time. The "Descanso" column of a day may come as `27 min`, as hours, or empty.
- A strike day (a day line on its own followed by "Huelga (no remunerado) (08:45) ...") is stored as the kind "strike" with
  no worked and no theoretical time, because Sesame already leaves its hours out of both totals. Validating the month
  links it to the calendar as an "absence", so planning does not expect hours that day either. The calendar day is named "Huelga" (unless the day already had a name), so hovering it says what it was.
- Segment classification (telework / onsite / unknown) uses a small built-in dictionary of labels; `attendance_label`
  (user-defined classification) and the question "what is this label?" belong to phase 3. Unknown labels count
  nowhere until then.

## Decisions taken in phase 2 (review)

- A month can be edited day by day (kind, worked, theoretical, onsite, telework), draft or validated. Editing a validated
  month asks for confirmation once (the change applies immediately) and keeps the calendar in step for that day only:
  a day off from the provider is created or removed; a day put by hand keeps its origin and its name (only its kind
  follows the edit, so a later import cannot delete it). Editing moves the month totals only by what changed (the PDF
  totals carry the provider's rounding). The theoretical time is optional in the request: without it the day keeps its own.
  An edited day is flagged and its possible telework is cleared (what the user decided is no longer "possible").
- A day with worked hours but no mode and no clock-ins counts as neither onsite nor telework. It is shown as
  "unclassified" (day, month and tile) with a note to edit it; no percentage changes because of it.
- Comparison with the manual calendar is one row per day where the PDF or the calendar says something: `same`
  (becomes linked), `imported_only`, `manual_only` and `different`. The user picks a side per difference; the
  default is the PDF, except a day put by hand that the PDF does not mention, which is kept. A day that came from the
  same provider earlier and the new PDF no longer has is removed.
- Validating writes the chosen side into `days_off` with `origin = <provider>` (shown as the linked dot in the
  calendar). `compensation` (company day) is a new kind of `days_off`, also selectable by hand.
- Re-uploading a validated month shows the changed days against it; nothing changes until the new draft is validated.
- Worked time is shown per day and per week next to the hours logged in Jira. The company's Jira is the one read.
- Missing months are the months of the current year up to today with no PDF, once at least one month is loaded.

## Decisions taken in phase 3 (telework)

- Only **validated** months count. Open days, holidays, vacations and company days are not worked time.
- Percentage = (confirmed + possible telework) / worked, until yesterday, inside the window; shown as a range
  (confirmed only, and with possible). The limit is target x (worked + remaining theoretical time of the window).
- Window = months around today (half before, half after, 30.4375 days per month). Phases open and close like
  project phases: a new phase closes the previous open one; overlaps are refused; with no phase, 30 % and 3 months.
- Margins live in the `telework` setting (`amber_margin` 5, `low_target_above` 50, `low_gap` 15). Phases and margins are
  edited in Configuration, tab "Telework"; the Telework page only shows information.
- Today's split spreads the remaining allowance evenly over the remaining working time:
  telework today = today's theoretical time x allowance left / remaining time, between 0 and all of it. It never
  adds time. It says so when the limit is already exceeded or when there is margin to spare.
- Possible telework must be confirmed by the user. A day with possible telework is flagged "To confirm" in its row, with
  one-click Telework / Onsite buttons; the month shows a notice with "mark all as..." and a badge next to its status
  (draft or validated) with the number of days. Until confirmed it counts as telework. Confirming (or editing the
  day) moves those minutes to telework or onsite and marks the day as edited. The Telework page and the Planning card
  warn while validated days are still pending. Validation is not blocked by pending days.
- The day editor asks only for telework time (onsite is worked minus telework) with "All telework" / "All onsite" shortcuts.
- Unknown label types do not block the import: the month stays reviewable and a notice on the import page asks once
  whether each type is telework or onsite. The answer is stored in `attendance_label`, applied to the segments already
  imported (except on edited days) and used by later imports. It overrides the built-in dictionary.

## Decisions taken in phase 4 (year view and import)
- The screen is grouped by year: `/fichajes/:year?/:month?`. The year (and the opened month) live in the URL, so a reload
  keeps the place. An invalid year or month redirects to `/fichajes`; without a year the latest year with data is shown.
- Each year shows twelve month tiles in calendar order (January to December), not in upload order. A tile shows the status,
  hours worked against theoretical with a progress bar, the balance, the onsite/telework split and the pending warning.
  Months not loaded are dashed placeholders. A month with a draft and a validated version shows the draft (badge "update").
  Clicking a tile opens its detail below the grid.
- The year of a PDF is read from the period line, then from the dates of the days, then from the title in the PDF
  properties; the start of the accumulated balance is the last resort because it can belong to an earlier year. If none says it, the API answers 422 with `code: "year_required"` and the web asks the user, then sends the
  file again with `?year=`. A year written in the PDF always wins over the one the user types.
- Limits: 25 MB per PDF (checked on `Content-Length` and while streaming), 40 pages and 2 million characters of text. The web
  warns before sending a bigger file. The PDF is never stored, only what is read from it.
- An impossible date (31/02) or a range of days that ends the document without its type is reported as a changed layout.
- A PDF generated before the validated month it would replace is still loaded as a draft, but the notice stays on screen until
  closed (`older_than_validated`), so newer data is not replaced by mistake.
- The import runs in the thread pool (a synchronous route; the body is read in a dependency), so other requests do not wait.
- `AppError` carries an optional stable `code` so the web can act on it without reading the message.

## Telework analysis by period
- The Telework page has an "Analysis by period" section: week (Monday to Sunday), month, quarter or custom dates, with
  previous/next arrows and a "Today" button. The choice lives in the query string (`?periodo=week|quarter|custom&fecha=...`,
  `desde`/`hasta` for custom dates), so a reload keeps it.
- `GET /api/telework/range?start=&end=` sums only validated months. It returns the totals (worked, onsite, telework, possible
  telework, percentages, days worked / with telework), the status against the **weighted target**, and the buckets to chart:
  per day up to 35 days, per week up to 190 days, per month beyond that. The range is limited to about three years.
  Possible telework counts as telework, like everywhere else.
- Weighted target: each worked day is measured against the phase in force that day, so the target of a period is the average of
  its phases weighted by the hours worked in each. Days with no phase use the company default (30 %) and are flagged. The
  response lists the consecutive `segments` (phase, days, worked, allowed, used) and each bucket carries its own target.
- The moving window of today follows the same idea: past days count against the phase of their time, what is left of the
  window against today's phase (`target_elapsed` is the average used for the past).
- The chart shows hours or percentage per bucket (the percentage view marks the target of each bucket's phase); the table below gives the detail and a second table breaks the target down by phase.
- Phases can be edited (`PUT /api/telework/phases/{id}`), listed chronologically; editing never moves the other phases and an overlap is rejected.

## Order of work

1. DONE: backend restructuring into layers.
2. DONE (phase 1): parser, tables, API and a basic screen: upload one or many PDFs, review each month as a draft
   (summary and day table), validate each month or all together, discard or delete.
3. DONE (phase 2): editable review, comparison with the manual calendar, linked icon, `compensation` kind,
   comparison with Jira, changes against the validated version, missing months, tutorial section (text).
4. DONE (phase 3): telework page (phases, margins, window), user-defined labels and the Planning card.
5. DONE: the guide with the anonymised screenshot, in the tutorial and in a modal from Attendance.

## Git flow (done)

`develop` is the integration branch and `main` is only updated when a version is published, with one pull request
from `develop` (the `pr-source` check enforces it) and then the `v*` tag. See rule H in CLAUDE.md.

## Jira versus Sesame (planning screen)
- Next to the workday balance there is a second, independent card: validated Sesame days against the hours logged in Jira.
  The workday balance keeps comparing Jira with the theoretical day; this one compares Jira with what was really clocked.
  Each has its own monthly adjustments (`balance` and `sesame_check` settings), so they never mix.
- The difference is Jira minus Sesame (negative = hours still to log in Jira). Only days of validated months count, up to
  yesterday, and a day that is still open counts for nothing. Days without work (holidays, vacations) count as 0 in Sesame,
  so Jira hours logged on them show up as a mismatch.
- A day is a mismatch when the difference exceeds `threshold_minutes` (6 by default, configurable in Settings > Planning).
  Each mismatch links to that month in Attendance and, if the user set one, to their Clockwork timesheet. Clockwork links
  cannot filter by day, and the link is personal, so it lives only in the user's database, never in the repository.
- Pure calculation: `services/sesame_check_engine.py`; the adjustment form is shared by both cards (`AdjustmentForm.tsx`).
