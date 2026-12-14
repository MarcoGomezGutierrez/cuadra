import { Link } from 'react-router-dom'
import type { Dictionary } from './es'

const plural = (n: number, one: string, many: string) => `${n.toLocaleString('en-GB')} ${n === 1 ? one : many}`

const en: Dictionary = {
  languageName: 'English',
  locale: 'en-GB',
  common: {
    save: 'Save', saved: 'Saved.', cancel: 'Cancel', close: 'Close', add: 'Add', remove: 'Remove', edit: 'Edit', delete: 'Delete',
    loading: 'Loading…', from: 'From', to: 'To', project: 'Project', total: 'Total', previous: 'Previous', next: 'Next',
    assigned: 'Assigned', logged: 'Logged', status: 'Status', realVsAssigned: 'Logged vs. assigned', language: 'Language',
    internal: 'Internal / unassigned', outside: 'Internal / outside allocation', finished: '(finished)',
  },
  status: { ok: 'On track', over: 'Over', under: 'Well below', none: 'Not assigned' },
  bar: (logged, target) => `${logged} of ${target}`,
  nav: {
    daily: 'Daily', management: 'Management', settings: 'Settings', planning: 'Planning', reports: 'Reports', projects: 'Projects',
    allocations: 'Allocations', history: 'History', config: 'Configuration', tutorial: 'Tutorial', logout: 'Log out',
  },
  login: {
    enter: 'Enter your password', first: 'First time: create your password (at least 8 characters)', password: 'Password',
    repeat: 'Repeat the password', mismatch: 'The passwords do not match', submit: 'Log in', create: 'Create and log in',
  },
  sync: {
    title: 'Reading Jira',
    phases: { idle: '', connect: 'Connecting', search: 'Looking for issues with your hours', worklogs: 'Reading hours', classify: 'Assigning to projects', save: 'Saving' },
    progress: (done: number, total: number) => `${done} of ${total} issues`,
    found: (issues: number, worklogs: number) => `${issues} issues · ${worklogs} worklogs so far`,
    elapsed: (time: string) => `Elapsed ${time}`,
    remaining: (time: string) => `About ${time} left`,
    estimating: 'Estimating the time left…',
    closingIn: (s: number) => `Closing in ${s} s`, paused: 'Paused while the mouse is over it',
    cancel: 'Cancel', cancelling: 'Cancelling…',
    cancelled: 'Reading cancelled. The saved hours are unchanged.',
  },
  planning: {
    title: 'Planning',
    week: (from, to) => `Week from ${from} to ${to}`,
    previousWeek: 'Previous week', nextWeek: 'Next week', today: 'Today',
    reading: 'Reading Jira…', reload: '⟳ Reload from Jira',
    start: <>To get started, <Link to="/configuracion">connect Jira</Link> and <Link to="/proyectos">create your projects</Link>. The <Link to="/tutorial">tutorial</Link> explains it step by step.</>,
    lastSync: (at) => `Last read from Jira: ${at}`, neverSynced: 'No hours have been read from Jira yet.',
    loggedHours: 'Hours logged', ofWorkday: (h) => `out of ${h} working time`,
    recommendedProjects: 'Recommended for projects', thisWeek: 'for this week',
    toLog: 'Left to log', untilWeekEnd: 'to complete the week',
    late: 'Overdue', pastDays: 'on past days',
    outsideProjects: 'outside your active projects',
    balance: 'Running balance', missing: 'still owed to projects', extra: 'logged in excess',
    todayTitle: (day, logged) => `Today · working time ${day} · logged ${logged}`,
    noToday: 'No hours recommended for today.',
    todayDetail: (logged, left) => `${logged} logged today · ${left} left`,
    byProject: 'Week by project', allocation: 'Allocation', recommended: 'Recommended', pending: 'Remaining',
    noHours: 'No hours this week.', noProjects: 'No projects are allocated this week.', days: 'Days', nothing: 'Nothing this week.',
  },
  workday: {
    title: 'Working time balance',
    owed: (h) => `You are ${h} short.`,
    surplus: (h) => `You are ${h} ahead.`,
    even: 'You are even with your working time.',
    more: (h, days, nextWeek) =>
      `To get back to zero ${nextWeek ? 'next week' : 'this week'}: ${h} more per day ${days === 1 ? 'on the remaining working day' : `over ${days} working days`}.`,
    less: (h, days, nextWeek) =>
      `To get back to zero ${nextWeek ? 'next week' : 'this week'}: ${h} less per day ${days === 1 ? 'on the remaining working day' : `over ${days} working days`}.`,
    tooMuch: (h, nextWeek) =>
      `Too much to make up ${nextWeek ? 'next week' : 'this week'} (it would be ${h} per day). Check the breakdown for missing holidays, vacation or 7h days.`,
    period: (from, to, logged, capacity) =>
      `From ${from} to ${to}: ${logged} logged out of ${capacity} working time. Today is not counted.`,
    byMonth: 'Monthly breakdown', month: 'Month', working: 'Working time', difference: 'Difference', running: 'Running total',
    adjustment: 'Adjustment', adjust: 'Adjust', adjustMonth: (month) => `Adjust ${month}`,
    amount: 'Hours', reason: 'Reason (optional)', reasonExample: 'Logged wrong in Jira, complete in Sesame',
    save: 'Save', remove: 'Remove adjustment', cancel: 'Cancel', invalid: 'Invalid hours. Examples: 4h 10m, 4:10, -45m',
    help: 'A positive value makes up for hours you worked that are not in Jira; use "-" to take away hours logged in excess. Jira is not modified.',
    includes: (h) => `Includes ${h} of manual adjustments.`,
  },
  kpiDetail: {
    day: 'Day', workday: 'Working time', difference: 'Difference', noWork: 'Not a working day', notYet: 'not over yet',
    loggedHelp: 'All your Jira hours this week (projects and internal) against your working time each day.',
    lateHelp: 'Compares, day by day, what you should have logged with what you logged on days that are already over (today is not counted). Extra hours on one day make up for missing hours on another.',
    lateResult: (h) => `Overdue: ${h}.`,
    lateNone: 'You are not behind: you have logged at least your working time for the past days.',
    toLogHelp: 'What is left of this week\'s working time once what you already logged is subtracted.',
    toLogResult: (h) => `Left to log: ${h}.`,
    recommendedHelp: 'Hours I recommend you spend on each project this week, based on its allocation and what has built up so far.',
    balanceHelp: 'How much you are short or over on each project compared with its allocation so far.',
    shouldHave: 'Should have', balanceCol: 'Difference', owed: 'still owed', excess: 'in excess',
    internalHelp: 'Jira hours that do not belong to any of your active projects.',
  },
  advice: {
    balanced: 'Up to date.',
    behind: (gap) => `${gap} behind overall.`,
    ahead: (gap) => `${gap} ahead overall.`,
    thisWeek: 'This week’s recommended hours even it out.',
    beforeEnd: (hours, behind, weeks) => `To be even by the end: about ${hours} ${behind ? 'more' : 'less'} per week (${weeks} weeks left).`,
    open: (weeks) => `No end date: it is balanced week by week${weeks ? ` (about ${weeks} weeks at the maximum pace)` : ''}.`,
    unrecoverable: (hours, behind) => `It cannot be evened out: even with the maximum adjustment, ${hours} would remain ${behind ? 'uncovered' : 'in excess'}.`,
  },
  projects: {
    title: 'Projects', subtitle: 'Active projects and where their hours come from', new: '+ New project',
    editTitle: 'Edit project', newTitle: 'New project', name: 'Name', color: 'Colour',
    sourcesTitle: 'Where hours are read from', sourcesHelp: 'Say where you actually log your time. You can combine several.', howToLink: 'How to link',
    sourceType: 'Source type', sourceValue: 'Source value', removeSource: 'Remove source', addSource: '+ Add source',
    phasesTitle: 'Allocation phases', phasesHelp: 'Each phase has its percentage. Changing it with a new phase leaves the past untouched. The end date is optional.',
    removePhase: 'Remove phase', changeFromToday: '+ Change allocation from today', saving: 'Saving and reading Jira…',
    savedNoJira: (error) => `Saved, but Jira could not be read: ${error}`,
    confirmFinish: (name) => `Mark "${name}" as finished? It will move to the history.`,
    confirmDelete: (name) => `Delete "${name}" permanently? Its phases and history will be lost.`,
    since: (date) => `since ${date}`, until: (date) => ` until ${date}`, noPhase: 'no active phase today',
    noSource: 'No hours source', finish: 'Finish', none: 'There are no active projects yet.',
  },
  kinds: {
    board: ['Board', 'Board URL or number (e.g. 6042)'],
    project: ['Whole Jira project', 'Key (e.g. L4FADS) or URL'],
    issue: ['Single issue', 'Key (e.g. AHS2-1) or URL'],
    epic: ['Epic', 'Epic key or URL'],
    jql: ['JQL query', 'E.g. project = L4FADS AND labels = legacy'],
  },
  allocations: {
    title: 'Allocations', subtitle: 'Percentage per project over the year. Edit them in each project.',
    over: 'Some months are allocated above 100%. Check the phase dates.', rest: 'Anything below 100% counts as internal time.',
  },
  history: {
    title: 'History', subtitle: 'Finished projects', none: 'There are no finished projects.', view: 'View history', reactivate: 'Reactivate',
    totalLogged: (hours) => `${hours} logged`, phase: 'Phase', open: 'open', byMonth: 'By month', month: 'Month',
  },
  reports: {
    title: 'Reports', week: 'Week', month: 'Month', quarter: 'Quarter', quarterShort: 'Q',
    custom: 'Range', from: 'From', to: 'To', pickDates: 'Choose both dates.',
    endBeforeStart: 'The end date cannot be before the start date.',
    tooLong: (days) => `The range cannot be longer than ${days} days.`,
    capacity: 'Working time in period', ofWorkday: (pct) => `${pct}% of working time`,
    byProject: 'By project', assignedToDate: 'Assigned up to yesterday', margin: 'Margin', noData: 'No data for this period.',
    byWeek: 'Logged per week',
    weekTooltip: (logged, capacity, assigned) => `Logged ${logged} · working time ${capacity} · assigned ${assigned}`,
    legend: 'Coloured bar: logged. Background: working time.', nothing: 'Nothing in this period.',
  },
  config: {
    title: 'Configuration',
    tabs: { jira: 'Jira', workday: 'Working time', days: 'Holidays and leave', planning: 'Planning', preferences: 'Preferences', security: 'Security' },
    jira: {
      title: 'Jira connection', help: 'Read only. The token is stored encrypted and never shown again.',
      url: 'Jira URL', email: 'Atlassian email', token: 'API token', keep: 'Saved · leave empty to keep it',
      create: 'Create an API token', createHelp: '(use “Create API token”, without scopes). They expire after one year at most.',
      testing: 'Testing…', test: 'Test and save', connected: (name) => `Connected as ${name}.`,
    },
    workday: {
      title: (total) => `Standard week · ${total} per week`,
      weekdays: ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'], format: 'Use the format 8:45, 8h 45m or 7', save: 'Save working time',
      specialTitle: 'Special periods (summer, Christmas)', specialHelp: 'Between these dates, every day from Monday to Friday uses these hours.',
      perDay: (hours) => `${hours} per day`, name: 'Name', namePlaceholder: 'Summer 2026', hoursPerDay: 'Hours/day', invalid: 'Invalid hours',
    },
    days: {
      importTitle: 'Import from Sesame through your calendar',
      importHelp: 'Optional, and it depends on your company allowing calendars to be published. Otherwise, mark the days by hand in the calendar. The data travels like this: Sesame → your Outlook calendar → ICS link → Cuadra.',
      guide: (
        <details className="guide">
          <summary>Step by step (only if your Outlook allows publishing)</summary>
          <p><strong>Check first:</strong> in Outlook on the web, click <strong>···</strong> (top right) → <strong>Settings</strong> and search for “publish”. If nothing comes up and <strong>Calendar</strong> has no “Shared calendars”, your account does not offer this option: mark the days by hand in the calendar. The calendar’s <strong>Share</strong> button does not help, as it creates no ICS link.</p>
          <h3>1. Link Sesame to Outlook (once)</h3>
          <ol>
            <li>Open Sesame in the browser with your employee view.</li>
            <li>Open the <strong>Holidays</strong> or <strong>Absences</strong> section.</li>
            <li>At the top left, choose <strong>Outlook Calendar</strong>.</li>
            <li>Sign in with your company account and <strong>accept</strong> the permissions.</li>
            <li>Open your Outlook calendar and check that your holidays appear. Note how they are titled.</li>
          </ol>
          <h3>2. Publish the calendar in Outlook</h3>
          <ol>
            <li>Open <a href="https://outlook.office.com/calendar" target="_blank" rel="noreferrer">Outlook on the web</a>.</li>
            <li>Click <strong>···</strong> → <strong>Settings</strong> → <strong>Calendar</strong> → <strong>Shared calendars</strong>.</li>
            <li>Under <strong>Publish a calendar</strong>, choose the calendar where you saw your holidays.</li>
            <li>For permissions, choose to show <strong>titles and locations</strong>. With availability only, nothing is imported because titles are missing.</li>
            <li>Click <strong>Publish</strong> and copy the <strong>ICS</strong> link (not the HTML one).</li>
          </ol>
          <h3>3. Import it here</h3>
          <ol>
            <li>Paste the link into <strong>ICS link</strong>.</li>
            <li>Check that one of the keywords appears in the title of your holidays. If not, add it.</li>
            <li>Click <strong>Import</strong> and check the calendar above.</li>
          </ol>
          <p><strong>Privacy:</strong> anyone with that link can see the titles of all your appointments, not just holidays. Do not share it and, if you do not want to keep it active, unpublish it on the same Outlook screen after importing.</p>
          <p><strong>If nothing is imported or it fails:</strong></p>
          <ul>
            <li>Sesame does not let you link Outlook: your company may have blocked it.</li>
            <li>0 days imported: check the keywords and the permission level. Only all-day events count.</li>
            <li>Public holidays are missing: mark them by hand in the calendar.</li>
          </ul>
        </details>
      ),
      replaces: 'Each import replaces the previous one. Days you added by hand are kept.',
      link: 'ICS link', keepLink: 'Saved · leave empty to read it again', file: 'Or an .ics file',
      keywords: 'Keywords (comma separated)', import: 'Import', imported: (n) => `Imported ${plural(n, 'working day', 'working days')}.`,
    },
    planning: {
      title: 'How recommendations are calculated',
      shift: 'Maximum adjustment per project (%)', shiftHelp: 'How much a project can go up or down in a week, as a % of the week’s assigned hours.',
      overtime: 'Maximum overtime (minutes per week)', overtimeHelp: '0 = hours are only moved between your projects, never above what is assigned.',
      under: '“Well below” warning (%)', underHelp: 'You are warned when you are this percentage below what was expected up to yesterday.',
    },
    preferences: { unsavedTitle: 'Unsaved changes', unsavedText: 'You changed the preferences and did not save them. If you leave, they will be discarded and the saved values will be restored.', discard: 'Discard changes', stay: 'Keep editing', title: 'Appearance', theme: 'Theme', light: 'Light', dark: 'Dark', accent: 'Main colour', sidebar: 'Side menu colour' },
    security: { title: 'Change password', current: 'Current', new: 'New', change: 'Change', changed: 'Password changed.' },
  },
  calendar: {
    title: (year) => `${year} calendar`, previousYear: 'Previous year', thisYear: 'This year', nextYear: 'Next year',
    help: 'Click the first day and then the last one to add holidays, leave or absences. For a single day, click it twice. Weekends are not counted.',
    kinds: { vacation: 'Annual leave', holiday: 'Public holiday', absence: 'Absence' },
    months: ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'],
    weekdays: ['M', 'T', 'W', 'T', 'F', 'S', 'S'],
    days: (n) => plural(n, 'day', 'days'),
    workingDays: (n) => plural(n, 'working day', 'working days'),
    halfDay: 'Half day', fullDay: 'Full day', half: '(half day)', pickLast: 'Click the last day (or the same one again for a single day).',
    registered: 'Already recorded:', replaces: 'Saving will replace it.',
    removeDays: (n) => (n === 1 ? 'Remove this day' : `Remove these ${n} days`),
    type: 'Type', duration: 'Duration', description: 'Description (optional)', saving: 'Saving…', weekendOnly: 'You only selected a weekend: there is nothing to add.',
  },
  tutorial: {
    title: 'Tutorial', subtitle: 'How to set up Cuadra and link a project',
    body: (
      <>
        <section className="card">
          <h2>1. Connect Jira</h2>
          <ol>
            <li>Open <a href="https://id.atlassian.com/manage-profile/security/api-tokens" target="_blank" rel="noreferrer">your Atlassian API tokens</a>.</li>
            <li>Click <strong>Create API token</strong> (without scopes), name it “Cuadra” and choose the expiry date.</li>
            <li>Copy the token and paste it in <Link to="/configuracion">Configuration → Jira</Link> together with your email.</li>
          </ol>
        </section>
        <section className="card">
          <h2>2. Set your working time and days off</h2>
          <p>Check the standard week, add the 7-hour periods (July, August, Christmas) and enter holidays and leave.</p>
        </section>
        <section className="card">
          <h2>3. Link each project to where you log time</h2>
          <p>What matters is <strong>where you log your hours</strong>, which may not be the client project’s Jira.</p>
          <div className="scroll"><table>
            <thead><tr><th>If you log on…</th><th>Choose</th><th>Paste</th></tr></thead>
            <tbody>
              <tr><td>Cards of a specific board</td><td>Board</td><td>The board URL, e.g. <code>…/projects/L4FADS/boards/6042</code></td></tr>
              <tr><td>Any card of a Jira project</td><td>Whole Jira project</td><td>The key, e.g. <code>L4FADS</code></td></tr>
              <tr><td>A single card used for logging</td><td>Single issue</td><td>The key, e.g. <code>AHS2-1</code></td></tr>
              <tr><td>An epic and its cards</td><td>Epic</td><td>The epic key</td></tr>
              <tr><td>A finer filter</td><td>JQL query</td><td>The query, without <code>ORDER BY</code></td></tr>
            </tbody>
          </table></div>
          <p><strong>Two boards in one Jira project</strong> (for example, SICAS 2.0 and SICAS Legado): create two projects in Cuadra and give each its board.</p>
          <p>When a card matches several sources, the most specific one wins: issue, epic, JQL, board and, last, project. Subtasks inherit the project of their parent card.</p>
        </section>
        <section className="card">
          <h2>4. Define the phases</h2>
          <p>Say since when you have each percentage (you can use the real start date, even months ago). If your allocation changes, use <strong>Change allocation from today</strong> or add a phase: the past is still calculated with its own percentage.</p>
        </section>
        <section className="card">
          <h2>5. Reading the plan</h2>
          <ul>
            <li><span className="badge ok">On track</span> you are within the assigned hours.</li>
            <li><span className="badge over">Over</span> you have logged more than assigned.</li>
            <li><span className="badge under">Well below</span> you are quite short of what was expected.</li>
            <li><strong>Recommended</strong> starts from your allocation and moves hours to the projects that are behind.</li>
            <li><strong>Internal</strong> is time on cards that belong to no active project.</li>
          </ul>
          <p>Click <strong>Reload from Jira</strong> after logging or correcting hours.</p>
        </section>
      </>
    ),
  },
}

export default en
