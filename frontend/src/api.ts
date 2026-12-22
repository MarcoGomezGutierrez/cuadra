import { language } from './i18n'

export class ApiError extends Error {
  status: number
  code?: string // identificador estable del error (p. ej. year_required) para actuar sin leer el texto
  constructor(status: number, message: string, code?: string) {
    super(message)
    this.status = status
    this.code = code
  }
}

async function request<T>(path: string, method: string, contentType: string | null, body?: BodyInit): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    headers: { 'x-cuadra': '1', 'x-lang': language, ...(contentType ? { 'content-type': contentType } : {}) },
    body,
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith('/auth/')) window.location.reload()
    const detail = Array.isArray(data.detail)
      ? data.detail.map((d: { msg: string }) => d.msg.replace('Value error, ', '')).join('. ')
      : data.detail
    throw new ApiError(response.status, detail || `Error ${response.status}`, data.code)
  }
  return data as T
}

export const api = <T = unknown>(path: string, method = 'GET', body?: unknown) =>
  request<T>(path, method, body ? 'application/json' : null, body ? JSON.stringify(body) : undefined)

/** Sube un fichero como cuerpo de la petición, sin formulario multipart. */
export const upload = <T = unknown>(path: string, file: File) => request<T>(path, 'POST', file.type || 'application/pdf', file)

export type Status = 'over' | 'ok' | 'under' | 'none'
export type Issue = { key: string; summary: string; minutes: number }
export type Other = { key: string; name: string; minutes: number; issues: Issue[] }
export type WeekProject = {
  id: number; name: string; color: string; percent: number; target: number; logged: number
  recommended: number; remaining: number; today: number; logged_today: number; status: Status
  debt: number; weeks_left: number | null; needed_per_week: number | null; residual: number | null
  outlook: 'balanced' | 'this_week' | 'before_end' | 'unrecoverable' | 'open'; weeks_to_balance: number | null; issues: Issue[]
}
export type SyncInfo = { at: string; ok: boolean; message: string } | null
export type WorkdayBalance = {
  since: string; until: string; capacity: number; logged: number; balance: number; adjustment: number
  months: { month: string; capacity: number; logged: number; difference: number; adjustment: number; note: string; balance: number }[]
  days_left: number; next_week: boolean; per_day: number | null
  sesame: SesameCheck | null
}
export type SesameCheck = {
  sesame: number; jira: number; adjustment: number; balance: number; threshold: number; clockwork_url: string
  months: { month: string; sesame: number; jira: number; difference: number; adjustment: number; note: string; balance: number }[]
  mismatches: { date: string; sesame: number; jira: number; difference: number }[]
}
export type Week = {
  start: string; end: string; today: string; is_current: boolean
  kpis: Record<'capacity' | 'logged' | 'recommended' | 'other' | 'remaining' | 'missing_elapsed' | 'balance' | 'today_capacity' | 'today_logged', number>
  projects: WeekProject[]; other: Other[]; days: { date: string; capacity: number; logged: number }[]
  calendar: { date: string; capacity: number; logged: number; elapsed: boolean }[]; last_sync: SyncInfo
  workday_balance: WorkdayBalance | null
}
export type Report = {
  start: string; end: string; capacity: number; logged: number; other: Other[]
  projects: { id: number; name: string; color: string; active: boolean; target: number; target_to_date: number; logged: number; status: Status }[]
  weeks: { start: string; capacity: number; assigned: number; logged: number }[]
}
export type SourceKind = 'project' | 'board' | 'epic' | 'issue' | 'jql'
export type Phase = { start_date: string; end_date: string | null; percent: number }
export type Project = { id?: number; name: string; color: string; active: boolean; sources: { kind: SourceKind; value: string }[]; phases: Phase[] }
export type History = {
  id: number; name: string; color: string; active: boolean; total_logged: number
  phases: { start: string; end: string | null; percent: number; target: number; logged: number }[]
  months: { month: string; target: number; logged: number }[]
}
export type Settings = {
  workday: { week_template: number[] }
  planning: { under_pct: number; max_shift_pct: number; max_extra_minutes: number }
  preferences: { theme: 'light' | 'dark'; accent: string; sidebar: string; language: '' | 'es' | 'en' }
  jira: { base_url: string; email: string; has_token: boolean; account_name: string }
  calendar: { has_url: boolean; keywords: string[] }
  sesame_check: { threshold_minutes: number; clockwork_url: string }
}
export type UpdateStatus = {
  installed: string | null; development: boolean; configured: boolean; channel: 'prod' | 'test'
  check_on_start: boolean; dismissed_version: string; last_result: { ok: boolean; detail: string } | null
}
export type UpdateCheck = {
  state: 'development' | 'disabled' | 'unavailable' | 'up_to_date' | 'available'
  installed: string | null; version: string | null; notes: string; checked_at: string | null; channel: 'prod' | 'test'; code?: string
  muted?: boolean // hay versión nueva pero el usuario la descartó: no se abre la ventana, el indicador del menú sí
}
export type CalendarData = {
  periods: { id: number; name: string; start_date: string; end_date: string; minutes_per_day: number }[]
  days_off: { id: number; day: string; kind: 'holiday' | 'vacation' | 'absence' | 'compensation'; name: string; fraction: number; origin: string }[]
  imported?: number
}

export type SyncPhase = 'idle' | 'connect' | 'search' | 'worklogs' | 'classify' | 'save'
export type SyncStatus = {
  running: boolean; phase: SyncPhase; done: number; total: number; current: string; worklogs: number; issues: number
  elapsed_seconds: number | null; eta_seconds: number | null; finished_at: string | null; message: string; error: string; cancelled: boolean; cancelling: boolean
}

export type AttendanceStatus = 'draft' | 'validated'
export type AttendanceMonth = {
  id: number; provider: string; month: string; status: AttendanceStatus; period_start: string; period_end: string; generated_at: string | null
  theoretical: number; worked: number; balance: number; accumulated: number; accumulated_adjusted: number; balance_reliable: boolean
  days: number; open_days: number; holidays: number; vacations: number; company_days: number; strikes: number
  telework: number; onsite: number; possible_telework: number; pending_days: number; unclassified_days: number
}
export type AttendanceImport = AttendanceMonth & { ignored: boolean; replaces_validated?: boolean; older_than_validated?: boolean }
export type AttendanceSegment = { id: number; label: string; start: string | null; end: string | null; minutes: number; mode: string; classification: 'telework' | 'onsite' | 'unknown' }
export type AttendanceDay = {
  day: string; kind: 'none' | 'holiday' | 'vacation' | 'company_day' | 'strike'; worked: number; theoretical: number; first_in: string | null
  last_out: string | null; mode: string | null; open: boolean; telework: number; onsite: number; possible_telework: number; edited: boolean; unclassified: boolean; segments: AttendanceSegment[]
}
export type DayEditBody = { kind: AttendanceDay['kind']; worked: number; theoretical: number; telework: number; onsite: number; possible?: number; segments?: SegmentChange[] }
export type SegmentBody = { classification?: 'telework' | 'onsite'; start?: string; end?: string; minutes?: number }
export type SegmentChange = SegmentBody & { id: number }
export type CalendarState = 'same' | 'imported_only' | 'manual_only' | 'different'
export type CalendarRow = { day: string; imported: string | null; manual: string | null; manual_origin: string | null; state: CalendarState; default: 'imported' | 'manual' }
export type DayChange = { day: string; before: { kind: string; worked: number; theoretical: number } | null; after: { kind: string; worked: number; theoretical: number } | null }
export type AttendanceWeek = { start: string; worked: number; theoretical: number; jira: number }
export type AttendanceDetail = AttendanceMonth & {
  day_rows: (AttendanceDay & { jira: number })[]; weeks: AttendanceWeek[]; jira_total: number; calendar: CalendarRow[]; changes: DayChange[]
}

export type TeleworkPhase = { id: number; start_date: string; end_date: string | null; percent: number; window_months: number }
export type Telework = {
  available: boolean; pending_days: number; default_phase: boolean; phases: TeleworkPhase[]; missing_months: string[]
  thresholds: { amber_margin: number; low_target_above: number; low_gap: number }
  window_start: string; window_end: string; target: number; target_elapsed: number; window_months: number; segments: TeleworkSegment[]
  worked: number; telework: number; possible_telework: number; remaining: number; total: number; limit: number; used: number; left: number
  percent_confirmed: number; percent_used: number; status: 'ok' | 'warn' | 'over'; far_below: boolean; exceeded: boolean
  today: { minutes: number; telework: number; onsite: number; margin: boolean }
}
export type TeleworkSegment = { percent: number; start: string; end: string; default: boolean; worked: number; limit: number; used: number }
export type TeleworkBucket = {
  target: number
  start: string; end: string; worked: number; telework: number; possible_telework: number; onsite: number
  percent_confirmed: number; percent_used: number; days: number; telework_days: number
}
export type TeleworkRange = TeleworkBucket & {
  available: boolean; missing_months: string[]; pending_days: number; unit: 'day' | 'week' | 'month'
  status: 'ok' | 'warn' | 'over'; far_below: boolean; buckets: TeleworkBucket[]; segments: TeleworkSegment[]; varies: boolean
}
export type AttendanceLabels = { unknown: { label: string; segments: number }[]; known: { label: string; classification: 'telework' | 'onsite' }[] }

export type TransferSummary = {
  exported_at: string; app_version: string; has_secrets: boolean; secrets_opened: boolean
  tables: Record<string, { file: number; current: number; added: number; skipped: number }>
}
export type TransferResult = { mode: 'merge' | 'replace'; backup: string; added: Record<string, number>; skipped: Record<string, number> }
