import { Link } from 'react-router-dom'
import type { Dictionary } from './es'

const plural = (n: number, one: string, many: string) => `${n.toLocaleString('en-GB')} ${n === 1 ? one : many}`

const en: Dictionary = {
  languageName: 'English',
  locale: 'en-GB',
  common: {
    save: 'Save', saved: 'Saved.', cancel: 'Cancel', close: 'Close', add: 'Add', remove: 'Remove', edit: 'Edit', delete: 'Delete',
    loading: 'Loading…', from: 'From', to: 'To', project: 'Project', total: 'Total', previous: 'Previous', next: 'Next',
    assigned: 'Assigned', logged: 'Logged', excess: 'Excess', status: 'Status', realVsAssigned: 'Logged vs. assigned', language: 'Language',
    internal: 'Internal / unassigned', outside: 'Internal / outside allocation', finished: '(finished)',
  },
  status: { ok: 'On track', over: 'Over', under: 'Well below', none: 'Not assigned' },
  bar: (logged, target) => `${logged} of ${target}`,
  nav: {
    daily: 'Daily', management: 'Management', utilities: 'Utilities', calendar: 'Calendar', settings: 'Settings', planning: 'Planning', reports: 'Reports', projects: 'Projects',
    allocations: 'Allocations', attendance: 'Attendance', telework: 'Telework', history: 'History', config: 'Configuration', tutorial: 'Tutorial', logout: 'Log out',
  },
  login: {
    enter: 'Enter your password', first: 'First time: create your password (at least 8 characters)', password: 'Password',
    repeat: 'Repeat the password', mismatch: 'The passwords do not match', submit: 'Log in', create: 'Create and log in',
  },
  attendance: {
    title: 'Attendance',
    subtitle: 'Upload the monthly "Resumen de tiempo trabajado" PDF from Sesame (you can pick several months at once). Each month stays a draft until you validate it.',
    notPdf: 'This is not a PDF.',
    drop: { title: 'Drop the PDFs to load them', hint: 'Monthly Sesame summaries. They are read on your computer.', rejectTitle: 'Only PDFs are accepted', rejectHint: 'What you are dragging is not a PDF.' },
    upload: 'Upload PDFs', reading: 'Reading PDFs…', none: 'No month has been loaded yet.',
    status: { draft: 'Draft', validated: 'Validated' }, update: 'Update of a validated month',
    period: (from: string, to: string) => `From ${from} to ${to}`, generated: (at: string) => `PDF generated on ${at}`,
    worked: 'Worked', theoretical: 'Expected', of: (h: string) => `of ${h} expected`, balance: 'Period balance', accumulated: 'Accumulated balance of the year',
    unreliable: (adjusted: string) => `Not reliable: the month is still open. Adjusted: ${adjusted}`,
    balanceHelp: 'Worked minus theoretical', accumulatedHelp: 'Balance of the year up to this month', workedDays: 'days worked', noAbsences: 'No vacation, holidays or strike',
    chips: { vacations: (n: number) => `${n} vacation`, holidays: (n: number) => `${n} holidays`, strikes: (n: number) => `${n} on strike`, open: (n: number) => `${n} open` },
    daysTitle: 'Days',
    openDays: (n: number) => (n === 1 ? '1 day still open, not counted' : `${n} days still open, not counted`),
    workMode: 'Onsite / telework', onsite: 'Onsite', telework: 'Telework', possible: 'Possible telework',
    discard: 'Discard', validate: 'Validate', validateAll: (n: number) => `Validate all ${n} months`,
    loadedMany: (n: number, replaces: number) => `${n} months loaded as drafts.` + (replaces ? (replaces === 1 ? ' One will replace an already validated month when you validate it.' : ` ${replaces} will replace already validated months when you validate them.`) : ''),
    olderThanValidated: (month: string) => `${month} loaded as a draft, but this PDF is older than the month you already validated. Validating it will replace more recent data: check it is the right file.`,
    loaded: (month: string, replaces: boolean) => (replaces ? `${month} loaded as a draft; it will replace the validated month when you validate it.` : `${month} loaded as a draft.`),
    ignored: (month: string) => `There was already a more recent draft of ${month}: it is kept.`,
    day: 'Day', clock: 'In / out', mode: 'Mode', split: 'Split', noLabel: 'No type',
    kinds: { holiday: 'Holiday', vacation: 'Vacation', company_day: 'Company day', strike: 'Strike' }, open: 'Open',
    modes: { onsite: 'Onsite', web: 'Web', other: 'Other' }, classes: { telework: 'telework', onsite: 'onsite', unknown: 'unclassified' },
    deleteTitle: (month: string) => `Delete ${month}?`, deleteText: 'The validated month and its days are deleted. You can load the PDF again.',
    guide: {
      title: 'How to download the Sesame PDF', button: 'How to download the PDF', close: 'Close',
      intro: 'This is optional. It checks your vacations and holidays, compares clocked time with Jira and tracks telework. The PDF is read on your computer; your name and ID are not stored.',
      imageAlt: 'Sesame "Mis fichajes" screen with four numbered boxes: the menu entry, the month arrows, the monthly view and the download icon',
      steps: [
        <>In Sesame open <strong>Mis fichajes</strong> (left menu).</>,
        <>Pick the month with the <strong>arrows</strong>.</>,
        <>Set the <strong>Mensual</strong> (monthly) view.</>,
        <>Click the <strong>download icon</strong> at the top right and choose the "Resumen de tiempo trabajado" PDF.</>,
        <>In Cuadra's <strong>Attendance</strong> click <strong>Upload PDFs</strong> and pick one or several PDFs. Each month stays as a draft.</>,
        <>Review the month: you can fix a day, choose what to do with the differences from your calendar and compare each week with Jira. Then click <strong>Validate</strong>.</>,
      ],
      after: (
        <>
          <p>When you validate, the holidays, vacations and company days in the PDF go to the calendar with a blue chain: they are linked to Sesame. If you download an already validated month again, it is compared and only changes if you validate it. You can also edit a day of a validated month: it asks you first.</p>
          <p>With validated months, the <Link to="/teletrabajo">Telework</Link> page calculates your percentage in a moving window against the target (set in <Link to="/configuracion/teletrabajo">Configuration → Telework</Link>), and Planning tells you how to split today between onsite and telework without going over your workday.</p>
        </>
      ),
    },
    startLabel: 'In', endLabel: 'Out', durationLabel: 'Duration',
    staleNotice: 'That month changed from another screen (it was imported again or discarded). It has been reloaded; your last changes were not saved.',
    tooBig: (mb) => `The PDF is too large (maximum ${mb} MB). A monthly summary is usually much smaller.`, emptyMonth: 'Not loaded', yearLabel: 'Year', yearAskTitle: 'I cannot find the year', yearAskText: (file: string) => `“${file}” does not say which year it is. Enter it to load it.`, yearConfirm: 'Load', yearSkip: 'Skip', yearSkipped: 'Skipped: the year was not given.',
    onsiteTip: (h: string) => `Onsite: ${h} worked at the office`, teleworkTip: (h: string, possible: string) => `Telework: ${h}` + (possible !== '0m' ? ` + ${possible} to confirm (counts as telework)` : ''), percentTip: (p: number) => `Telework: ${p} % of the time worked in the month`,
    unclassifiedBadge: (n: number) => (n === 1 ? '1 unclassified day' : `${n} unclassified days`),
    unclassifiedTitle: (n: number) => (n === 1 ? '1 day with hours but no mode or clock-ins.' : `${n} days with hours but no mode or clock-ins.`),
    unclassifiedHelp: 'They count as neither onsite nor telework, so no percentage changes. Press Edit on the day to say how it was worked.',
    toConfirm: 'To confirm', clickToSwitch: 'Click: switch between onsite and telework', dragHelp: 'Drag the ends of a bar (hold Shift for single minutes), use the arrow keys or type the exact time. Click the bar to change its type.', unclassified: 'Unclassified', manualSplit: 'Manual split', clockIns: 'Clock-ins', legendHelp: 'Each row is a clock-in: change its type with the buttons. The bar on top shows the day against the theoretical working day (the line).', pendingBadge: (n: number) => (n === 1 ? '1 day to confirm' : `${n} days to confirm`),
    pendingTitle: (n: number) => (n === 1 ? '1 day with possible telework.' : `${n} days with possible telework.`),
    pendingHelp: 'They were in Web mode with no clock-in type and count as telework until you confirm whether they were.',
    allPendingTelework: 'Mark all as telework', allPendingOnsite: 'Mark all as onsite',
    allTelework: 'All telework', allOnsite: 'All onsite', teleworkTooMuch: 'Telework cannot exceed the time worked.',
    wasPending: 'This day was to confirm: check the split. Saving confirms it.',
    editValidatedTitle: 'This month is already validated',
    editValidatedText: 'You are about to enable editing on a month you already validated. Changes apply immediately: if you change the type of a day the calendar is updated, and telework is recalculated. Are you sure you want to enable it?',
    editValidatedConfirm: 'Yes, enable',
    enableEdit: 'Enable editing', finishEdit: 'Finish editing',
    editEnabledNote: 'Editing enabled: changes are saved immediately. Press “Finish editing” when you are done.',
    enableEditHint: 'Enable editing of the month to confirm them.',
    kindLabel: 'Type of day', edited: 'Edited by hand',
    calendarTitle: 'Differences with your calendar',
    calendarHelp: (same: number) => `When you validate, what you chose for each day is applied. ${same === 1 ? '1 day matches and becomes' : `${same} days match and become`} linked to the PDF.`,
    pdfSays: (kind: string) => `The PDF says: ${kind}`, calendarHas: (kind: string) => `Your calendar: ${kind}`,
    jiraTitle: 'Clocked time vs Jira',
    jiraHelp: (worked: string, jira: string) => `Clocked ${worked} and ${jira} in Jira this month. An amber day has different hours in each.`,
    week: 'Week of', difference: 'Jira − clocked', noRow: 'no row',
    changesTitle: (n: number) => (n === 1 ? '1 day changes from the validated month' : `${n} days change from the validated month`),
    missing: (months: string) => `Missing PDFs for: ${months}.`,
    unknownTitle: 'Unclassified clock-in types',
    unknownHelp: 'Sesame names these types in a way I do not recognise. Tell me once whether they count as telework or onsite and I will remember it.',
    unknownRow: (label: string, n: number) => `"${label}" (${n === 1 ? '1 segment' : `${n} segments`})`,
    asTelework: 'It is telework', asOnsite: 'It is onsite',
  },
  telework: {
    period: {
      title: 'Analysis by period', help: 'See telework for a week, a month, a quarter or custom dates. Only validated months count.',
      modes: { week: 'Week', month: 'Month', quarter: 'Quarter', year: 'Year', custom: 'Custom' }, today: 'Today', from: 'From', to: 'To',
      quarter: (q: number, y: number) => `Q${q} ${y}`, quarterShort: (q: number) => `Q${q}`, jump: 'Jump to another period', pickDay: 'Any day of the week', invalid: 'The end date cannot be before the start date.',
      empty: 'There are no validated months in this period.', percent: 'Telework in the period', targetHint: 'of the phase of that period',
      targetWeighted: 'average of the phases in the period',
      targetMark: 'Target of the phase of each slice',
      tips: {
        percent: {
          lead: 'What share of your hours worked was telework.',
          points: [
            { term: 'Confirmed', text: 'only telework recorded in the attendance.' },
            { term: 'With possible', text: 'also adds Web clock-ins with no type (home or office), counted as telework until you confirm them in Attendance. It is the big figure and the one compared with the target.' },
            { term: 'Colour', text: 'green if it does not exceed the target; amber or red if it does.' },
          ],
          foot: 'With no days to confirm, both figures are equal.',
        },
        target: 'Telework percentage allowed by the phase in force (Settings → Telework).',
        targetWeighted: {
          lead: 'Average target: the period crosses phases with different percentages.',
          points: [
            { term: 'Each day', text: 'is measured against the phase in force that day.' },
            { term: 'Weighted', text: 'phases weigh by the hours worked in each.' },
          ],
          foot: 'The breakdown by phase is below.',
        },
        onsite: 'Hours worked at the office or at the client in the period.',
        telework: 'Telework hours in the period: confirmed plus possible (unclassified days, counted as telework to be safe).',
        worked: 'Hours actually worked according to validated attendance; holidays and vacation do not count.',
      },
      segmentsTitle: 'Target by phase', segmentsHelp: 'Each slice is measured against the percentage you had then. "Allowed" is what that percentage let you telework in the slice hours; "Used" is what you teleworked.',
      segPhase: 'Target', segPeriod: 'Days with work', segLimit: 'Allowed', segUsed: 'Used', byDefault: 'default (no phase configured)',
      daysHint: (days: number, tele: number) => `${days} days worked · ${tele} with telework`,
      chartTitle: { day: 'By day', week: 'By week', month: 'By month' }, views: { hours: 'Hours', percent: 'Percentage' }, slice: 'Slice',
    },
    title: 'Telework', subtitle: 'Share of your worked hours done from home, in a moving window around today. Only validated months count.',
    noData: 'No validated months cover the window yet. Import and validate your attendance to see the percentage.',
    missing: (months: string) => `Attendance is missing for: ${months}. It is calculated with what exists.`,
    percent: 'Telework until yesterday', range: (confirmed: string, all: string) => `${confirmed}% confirmed · ${all}% with possible`,
    target: 'Target', window: (months: number, from: string, to: string) => `${months}-month window: ${from} to ${to}`,
    limit: 'Window limit', ofTotal: (total: string) => `of ${total} in the window`,
    used: 'Telework used', usedHint: (confirmed: string, possible: string) => `${confirmed} confirmed + ${possible} possible`,
    leftTitle: 'Left', over: 'Over by', remaining: (h: string) => `${h} of working time left in the window`,
    barTitle: 'Used vs limit', farBelow: 'You are far below your telework target.',
    possibleNote: 'Possible telework (Web mode with no clock-in type) counts as telework unless you edit the day when reviewing the month.',
    today: 'Today', todaySplit: (onsite: string, telework: string) => `${onsite} onsite · ${telework} telework`, noWorkToday: 'Today is not a working day.',
    phases: 'Target phases', open: 'open', months: (n: number) => (n === 1 ? '1 month' : `${n} months`), windowTitle: 'Window (months)',
    defaultPhase: 'No phase defined: 30% with a 3-month window is used. Add one to change it.',
    pendingAlert: (n: number) => (n === 1 ? '1 day to confirm: it counts as telework until you say whether it was.' : `${n} days to confirm: they count as telework until you say whether they were.`), confirmNow: 'Confirm in Attendance',
    configHint: 'The target, window and margins are changed in Configuration.', configure: 'Go to Configuration',
    phasesHelp: 'A new phase with no end closes the previous one if it was still open. With no end, it lasts until another closes it. A phase with an end cannot sit inside an open one: first give the open one an end with Edit.',
    thresholds: 'Margins', thresholdsHelp: 'Green up to the target, amber up to the margin, red above. The "far below" warning only appears with high targets.',
    amberMargin: 'Amber margin (points)', lowTarget: 'Warn when below if the target exceeds (%)', lowGap: 'and it is below by (points)',
    addPhase: 'Add phase',
    fieldHelp: {
      from: 'From: first day this percentage applies.',
      to: 'To: last day; empty = still open. A new phase closes the previous open one.',
      target: 'Target: maximum share of your hours you may telework while the phase applies.',
      window: 'Window: months over which compliance is measured (today in the middle).',
    },
    tips: {
      percent: {
        lead: 'Telework over the hours worked in the window, up to yesterday.',
        points: [
          { term: 'Confirmed', text: 'only telework recorded in the attendance.' },
          { term: 'With possible', text: 'also adds Web clock-ins with no type, counted as telework until you confirm them in Attendance.' },
          { term: 'Reference', text: 'each past day is compared with the target of its phase, not only today\'s.' },
        ],
      },
      target: 'Percentage allowed today by your current phase; it is used for what is left of the window.',
      limit: {
        lead: 'Telework hours the whole window allows.',
        points: [
          { term: 'Already worked', text: 'against the target of its phase.' },
          { term: 'What is left', text: 'against today\'s target.' },
        ],
      },
      used: 'Telework hours already done in the window (confirmed plus possible).',
      left: 'Limit minus used: what you can still telework, or how much you went over.',
    },
    againstAverage: (p) => `against the ${p} % average of its phases`,
    cardTitle: 'Telework today', details: 'See details', exceeded: (h: string) => `You are ${h} over the limit: onsite today.`,
    margin: 'Plenty of margin: you can do all of today from home.', left: (h: string) => `You have ${h} of telework left in the window.`,
    cardDetail: { today: 'Today', ofDay: (p) => `${p} % of the day`, windowProgress: 'Your telework window' },
  },
  sync: {
    title: 'Reading Jira',
    phases: { idle: '', connect: 'Connecting', search: 'Looking for issues with your hours', worklogs: 'Reading hours', classify: 'Assigning to projects', save: 'Saving' },
    progress: (done: number, total: number) => `${done} of ${total} issues`,
    found: (issues: number, worklogs: number) => `${issues} issues · ${worklogs} worklogs so far`,
    elapsed: (time: string) => `Elapsed ${time}`,
    remaining: (time: string) => `About ${time} left`,
    estimating: 'Estimating the time left…',
    cancel: 'Cancel', cancelling: 'Cancelling…',
    cancelled: 'Reading cancelled. The saved hours are unchanged.',
  },
  planning: {
    title: 'Planning',
    week: (from, to) => `Week from ${from} to ${to}`,
    previousWeek: 'Previous week', nextWeek: 'Next week', today: 'Today',
    reading: 'Reading Jira…', reload: '⟳ Reload from Jira',
    start: <>To get started, <Link to="/configuracion/jira">connect Jira</Link> and <Link to="/proyectos">create your projects</Link>. The <Link to="/tutorial">tutorial</Link> explains it step by step.</>,
    lastSync: (at) => `Last read from Jira: ${at}`, neverSynced: 'No hours have been read from Jira yet.',
    ofWorkday: (h) => `of ${h} working time`,
    kpis: {
      week: 'Week', weekTip: {
        lead: 'What you logged in Jira this week against your workday.',
        points: [
          { term: 'Logged', text: 'hours recorded in Jira from Monday to today.' },
          { term: 'Left to log', text: 'what is missing to complete the week.' },
          { term: 'Overdue', text: 'what you should already have logged on past days; today does not count.' },
        ],
        foot: 'Click for the day by day.',
      },
      toLog: 'Left to log', late: 'Overdue', split: 'Projects and internal',
      splitTip: {
        lead: 'How your logged hours are split this week.',
        points: [
          { term: 'Projects', text: 'hours of your active projects.' },
          { term: 'Internal', text: 'hours that belong to no project (outside allocation).' },
        ],
        foot: 'Click to see the Jira issues.',
      },
      projects: 'Projects', allocation: 'Allocation',
      allocationTip: {
        lead: 'Hours I recommend you give to your projects this week.',
        points: [
          { term: 'Recommended', text: 'based on the allocation of each project and what you have accumulated.' },
          { term: 'Short', text: 'what you are short of (or over) against the allocation accumulated until today.' },
          { term: 'No overtime', text: 'the recommendation always fits within the workday.' },
        ],
        foot: 'Click to see the split by project.',
      },
      recommendedWeek: 'recommended this week', balanceMissing: (h) => `${h} still owed`, balanceExtra: (h) => `${h} ahead`, balanceEven: 'On track with the allocation',
      telework: 'Telework today', teleworkTip: {
        lead: 'How to split today without exceeding the telework target.',
        points: [
          { term: 'Onsite', text: 'hours today at the office (green).' },
          { term: 'Telework', text: 'hours today at home (blue).' },
          { term: 'Left', text: 'telework you can still do in the moving window; if you are over, today is onsite.' },
        ],
        foot: 'Click for the details.',
      },
      onsite: 'Onsite', remote: 'Telework', teleworkLeft: (h) => `${h} of telework left in the window`, teleworkOver: (h) => `You are ${h} over the limit`, teleworkOff: 'Today is not a working day',
      info: 'What is this', vsJornada: 'vs workday', vsSesame: 'vs Sesame',
      balanceTipBoth: {
        lead: 'Two balances in one.',
        points: [
          { term: 'Violet', text: 'your Jira hours this year against the theoretical working time.' },
          { term: 'Cyan', text: 'what you logged in Jira against what you clocked in Sesame (validated months).' },
          { term: 'Negative', text: 'hours still to log.' },
        ],
        foot: 'Click for the monthly breakdown, the mismatched days and adjustments.',
      },
      balance: 'Balance', balanceTip: {
        lead: 'Your Jira hours so far this year against your theoretical working time.',
        points: [
          { term: 'Positive', text: 'you are ahead.' },
          { term: 'Negative', text: 'you are behind: hours still to log.' },
          { term: 'Today', text: 'does not count.' },
        ],
        foot: 'Click for the monthly breakdown and adjustments.',
      },
      mismatches: (n) => n === 0 ? 'Everything matches' : `${n} mismatched ${n === 1 ? 'day' : 'days'}`, ofTheory: (logged, capacity) => `${logged} of ${capacity}`,
    },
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
    quickAmounts: 'Quick amounts', amount: 'Hours', reason: 'Reason (optional)', reasonExample: 'Logged wrong in Jira, complete in Sesame',
    save: 'Save', remove: 'Remove adjustment', cancel: 'Cancel', invalid: 'Invalid hours. Examples: 4h 10m, 4:10, -45m',
    help: 'A positive value makes up for hours you worked that are not in Jira; use "-" to take away hours logged in excess. Jira is not modified.',
    includes: (h) => `Includes ${h} of manual adjustments.`,
  },
  balanceDialog: {
    title: 'Workday balance', jiraTitle: 'Jira versus working time', sesameTitle: 'Jira versus Sesame',
    adjusting: (month: string, series: string) => `Adjust ${month} · ${series}`, jiraName: 'Jira', sesameName: 'Sesame',
    optSquare: 'Square the month', optSquareHint: 'Brings this month\'s difference to zero',
    optMatch: (other: string) => `Match ${other}`, optMatchHint: (other: string) => `Leaves this month with the same difference as ${other}`,
    optCopy: (other: string) => `Same adjustment as ${other}`, optCopyHint: (other: string) => `Copies the adjustment already saved in ${other}`,
    vsJornada: 'Jira minus theoretical working time', vsSesame: 'Jira minus what was clocked in Sesame', noSesame: 'No validated attendance for this month',
  },
  sesameCheck: {
    title: 'Jira versus Sesame',
    help: 'Compares what you clocked in Sesame (validated months) with what you logged in Jira, day by day. It is a separate calculation from the workday balance.',
    sesame: 'Sesame', sesameHint: 'hours clocked', jira: 'Jira', jiraHint: 'hours logged', balance: 'Balance', difference: 'Difference',
    even: 'Jira and Sesame match.', missing: (h: string) => `You are missing ${h} to log in Jira.`, extra: (h: string) => `You have ${h} extra in Jira.`,
    mismatchTitle: (n: number) => n === 0 ? 'Mismatched days' : `Mismatched days (${n})`,
    threshold: (m: number) => `Days that differ by more than ${m} min are flagged.`, changeThreshold: 'Change threshold',
    noMismatch: 'Every day matches with that threshold.',
    seeAttendance: 'See in Attendance', openClockwork: 'Open Clockwork', all: (n: number) => `Show all ${n} days`, fewer: 'Show fewer',
    clockworkHint: 'Add the link to your Clockwork timesheet to open it from each day.', configure: 'Configure',
    period: (n: number, first: string) => `Only validated months count: ${n} ${n === 1 ? 'month' : 'months'}, from ${first}. Today does not count.`,
    adjustHelp: 'A positive value offsets hours you clocked that are not logged in Jira (breaks, training…); with "-" it subtracts. Jira and Sesame are not modified. It is independent from the workday balance adjustment.',
    reasonExample: 'Training that cannot be logged',
  },
  kpiDetail: {
    day: 'Day', workday: 'Working time', difference: 'Difference', noWork: 'Not a working day', notYet: 'not over yet',
    weekHelp: 'All your Jira hours of the week (projects and internal) against your working time of each day. Extra hours on one day offset the missing ones on another.',
    allocationHelp: 'Hours I recommend giving to each project this week, based on its allocation and what you have accumulated, and how far behind or ahead you are against what is accumulated so far.',
    lateResult: (h) => `Overdue: ${h}.`,
    lateNone: 'You are not behind: you have logged at least your working time for the past days.',
    toLogResult: (h) => `Left to log: ${h}.`,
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
    kpis: {
      logged: 'Logged', toLog: 'To log', missingToAssigned: 'Short of what was assigned', projects: 'Projects', split: 'Projects and internal', assigned: 'Assigned to projects',
      ofAssigned: (h) => `of ${h} assigned up to yesterday`,
      states: 'Project status', projectsCount: (n) => (n === 1 ? 'project' : 'projects'), noProjects: 'No projects in this period.',
      loggedTip: {
        lead: 'Hours logged in Jira against your workday for the period.',
        points: [
          { term: 'Workday', text: 'working hours of the period, without holidays or vacation.' },
          { term: 'Logged', text: 'everything recorded in Jira, projects and internal.' },
          { term: 'To log', text: 'what is missing to match the workday; if the period is over, what was left unlogged.' },
        ],
      },
      splitTip: {
        lead: 'How the logged hours split.',
        points: [
          { term: 'Projects', text: 'hours of the projects you manage here.' },
          { term: 'Internal', text: 'hours that match no project (outside allocation). Its breakdown is below.' },
        ],
      },
      assignedTip: {
        lead: 'Hours logged on projects against what they were due.',
        points: [
          { term: 'Assigned up to yesterday', text: 'hours due by the percentage of each project, counted up to the day before.' },
          { term: 'No internal', text: 'internal hours are not included.' },
          { term: 'Colour', text: 'red if you went over what was assigned.' },
        ],
      },
      statesTip: {
        lead: 'How many projects are in each status.',
        points: [
          { term: 'On track', text: 'within what was assigned.' },
          { term: 'Over', text: 'you logged more than assigned.' },
          { term: 'Well below', text: 'you are far behind what was assigned.' },
          { term: 'Not assigned', text: 'the project has no assigned hours in the period.' },
        ],
      },
    },
  },
  update: {
    title: 'A new version is available', available: (version: string, installed: string) => `Cuadra ${version} is available (you have ${installed}).`,
    notes: "What's new", new: 'New', installedShort: 'Installed', availableShort: 'Available',
    backupNote: 'Your data is backed up before the update.', install: 'Update', later: 'Remind me later', never: "Don't update and don't remind me",
    screen: {
      title: 'Updating Cuadra',
      steps: { download: 'Download the version', verify: 'Check the signature', prepare: 'Prepare the files', backup: 'Back up your data', replace: 'Install the new version', start: 'Start Cuadra' },
      downloaded: (done: string, total: string) => `${done} of ${total} MB`, remaining: (time: string) => `about ${time} left`,
      seconds: (n: number) => `${n} s`, minutes: (n: number) => `${n} min`, ready: 'Done. Opening Cuadra…',
      keepOpen: 'Do not close this window: Cuadra restarts by itself when it is done. Your data is not touched.',
    },
    failed: 'The update could not be done',
    failedDetail: (detail: string) => `${detail}. You are still on the previous version and your data was not touched. More detail is in data/update.log.`,
    timeout: 'The new version did not answer in time',
    bell: {
      label: 'Update available', version: (version: string) => `Version ${version}`, panelTitle: 'Notifications', go: 'See update',
      aria: (n: number) => `You have ${n} ${n === 1 ? 'notification' : 'notifications'}`,
      text: (version: string, installed: string) => `Cuadra ${version} is ready (you have ${installed}).`,
    },
    tab: {
      title: 'Updates', development: 'This is a development build: it does not check for updates.',
      installedLabel: 'Installed version', channel: { prod: 'Stable', test: 'Test channel', dev: 'Development' },
      notConfigured: 'This installation has no update check configured.',
      lastFailed: (detail: string) => `The last update attempt failed: ${detail}. More detail is in data/update.log.`,
      checkOnStart: 'Check for updates on open', checkOnStartHelp: 'Cuadra looks for a new version every time it opens.',
      dismissed: (version: string) => `You dismissed version ${version}: the prompt on opening will not show it again, but the manual check still offers it.`,
      check: 'Check for updates', checking: 'Checking…', upToDate: 'You have the latest version.',
    },
  },
  config: {
    title: 'Configuration',
    tabs: { jira: 'Jira', workday: 'Working time', days: 'Holidays and leave', planning: 'Planning', telework: 'Telework', preferences: 'Preferences', updates: 'Updates', transfer: 'Export and import', security: 'Security' },
    transfer: {
      exportTitle: 'Export', exportHelp: 'Saves your settings, projects, calendar, telework, attendance and Jira hours in a file to take them to another computer. The login password is not included.',
      password: 'File password (optional)', passwordSet: 'The Jira token and personal links will be encrypted with this password. Write it down: without it they cannot be recovered.', passwordEmpty: 'Without a password the file does not carry the Jira token or the personal links: you will have to enter them again.',
      export: 'Export', exporting: 'Exporting…', exported: 'File exported, with the secrets encrypted.', exportedNoSecrets: 'File exported, without the secrets.',
      importTitle: 'Import', importHelp: 'Choose a file exported from Cuadra. You will see what it carries before anything changes.', file: 'Exported file',
      fileInfo: (name, date, version) => `${name} · exported on ${date}${version ? ` with version ${version}` : ''}`,
      filePassword: 'File password', check: 'Check', passwordOk: 'Password correct', passwordBad: 'Password incorrect', secretsLocked: 'The file carries the Jira token and personal links, encrypted. Enter its password to bring them; without it everything else is imported.', secretsOpen: 'The password is correct: the Jira token and the personal links will be brought too.',
      what: 'What', inFile: 'In the file', here: 'Here now', wouldAdd: 'Would be added', wouldReplace: 'Would remain',
      rows: { projects: 'Projects', special_periods: 'Reduced-hours periods', days_off: 'Calendar days', telework_phases: 'Telework phases', attendance_months: 'Attendance months', worklogs: 'Jira hours', settings: 'Settings' },
      mode: 'How to import', modes: { merge: 'Merge', replace: 'Replace' },
      modesHelp: { merge: 'Adds what does not exist here and leaves what you already have as it is. Nothing is overwritten.', replace: 'Replaces everything on this computer with the file. A backup is made first. Your login password does not change.' },
      import: 'Import', importing: 'Importing…', confirmTitle: 'Replace the data on this computer?', confirmText: 'The projects, calendar, telework, attendance and Jira hours of this computer will be deleted and replaced by those of the file. A backup is saved first.', confirmReplace: 'Replace',
      doneMerge: (n) => `Imported: ${n} new items added.`, doneReplace: (n) => `Imported: the data was replaced with the file's (${n} items).`,
    },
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
    sesameCheck: {
      title: 'Jira and Sesame comparison', threshold: 'Mismatch threshold (minutes)',
      thresholdHelp: 'A day is flagged when Jira and Sesame differ by more than these minutes. Raise it if it is too noisy.',
      clockwork: 'Link to your Clockwork timesheet (optional)',
      clockworkHelp: 'Used to open Clockwork from each mismatched day. Clockwork cannot filter by day in the link; your timesheet opens and you look for the day. It is only stored in your database.',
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
  calendarView: {
    title: 'Calendar', subtitle: 'Holidays, vacation and absences at a glance. Click a day to see its notes and what Sesame says.',
    configure: 'Set up days', pickDay: 'Click a day to see its notes and what is linked with Sesame.',
    calendarSection: 'Calendar', sesameSection: 'Clock-ins (Sesame)', notes: 'Notes', noNotes: 'No notes.', weekend: 'Weekend', workday: 'Working day, not marked',
    reducedLegend: 'Reduced hours', reducedDay: (name, hours) => `Reduced hours: ${name} (${hours} a day)`,
    noPdf: 'This month has no PDF loaded.', goAttendance: 'Go to Attendance', noRow: 'Sesame has no clock-ins on this day.', draft: 'Month loaded as a draft: not validated yet.',
    worked: 'Worked', theoretical: 'Expected', clock: 'In and out',
  },
  calendar: {
    title: (year) => `${year} calendar`, previousYear: 'Previous year', thisYear: 'This year', nextYear: 'Next year',
    help: 'Click the first day and then the last one to add holidays, leave or absences. For a single day, click it twice. Weekends are not counted.',
    kinds: { vacation: 'Annual leave', holiday: 'Public holiday', absence: 'Absence', compensation: 'Company day' }, linked: (provider: string) => `Linked to ${provider}`, linkedLegend: 'Linked to attendance',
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
            <li>Copy the token and paste it in <Link to="/configuracion/jira">Configuration → Jira</Link> together with your email.</li>
          </ol>
        </section>
        <section className="card">
          <h2>2. Set your working time and days off</h2>
          <p>Check the standard week and the 7-hour periods (July, August, Christmas) in <Link to="/configuracion/jornada">Configuration → Working time</Link>, and enter holidays and leave in <Link to="/configuracion/dias">Configuration → Holidays and leave</Link>.</p>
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
