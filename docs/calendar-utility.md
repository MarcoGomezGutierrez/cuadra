# Calendar (Utilities)

The side menu has a section **Utilities**, between Management and Settings, for small tools that help day to day but are
not part of planning. The first one is **Calendar** (`/calendario`).

## What it does today

A read-only, larger and more visual view of what is configured in Settings > Days:

- The whole year, month by month, with the same colours as the settings screen: vacation, holiday, absence and company
  day, half days, and the chain icon on days linked with the time clock.
- The legend with the days of each kind in the year, and the reduced-hours periods (for example the 7 hour days of summer)
  as a list and as a dot on the days they cover.
- A button **Set up days** that goes to `/configuracion/dias`. Nothing is edited here: marking, changing or removing days
  is done only in Settings.
- Clicking a day opens a panel with:
  - **Calendar**: the kind of day, whether it is a weekend or a working day, the reduced-hours period if any, and the
    **notes** (the description given to that day, for example "Strike" for a strike day imported from the PDF).
  - **Clock-ins (Sesame)**: what the imported PDF says for that day: worked and expected time, first entry and last exit,
    and each clock-in. It reads the validated month, or the draft if there is no validated one, and says so. If the month
    has no PDF yet it links to Attendance.

There is no backend of its own: it reads `/api/calendar`, `/api/attendance/months` and the detail of the month.

## Ideas for later (not planned yet)

### Meetings from Outlook on each day

Linking an Outlook calendar so that clicking a day also lists the meetings of that day. It looks valuable but it is a lot
of work, so it is only written down here.

How it could be done, from simpler to more complete:

1. **The ICS link that already exists.** The app can already import holidays from a calendar link (ICS). Reading the same
   kind of link, or a file the user exports, would give the meetings with no sign-in. It would need a separate option
   from the holiday import, because meetings are personal and a day may have many. Limits: the link may be refreshed
   slowly by the provider and recurring meetings must be expanded by the parser.
2. **Microsoft Graph with a sign-in** (the calendar view of the user, read-only permission). It needs the user to sign
   in once with their own account, so the app would hold a token. That means an app registration, a redirect that works
   on `localhost`, and storing the token encrypted like the Jira credentials. It is read-only and the user would revoke it
   from their account. Corporate tenants often restrict this, so it may need an administrator's approval.

Rules to keep whichever way is chosen:

- Read-only, like Jira: the app never creates or changes meetings.
- Everything stays on the user's computer. Nothing about meetings goes into the repository, the logs or the bundles.
- Titles and attendees are personal data: show them only in the day panel, never in lists or tooltips.
- Optional: the screen works as it does today without it.

### Notes screen

A separate utility for free notes. It needs its own design (per day, per project or loose, search, whether it links with
the calendar day) before anything is built.
