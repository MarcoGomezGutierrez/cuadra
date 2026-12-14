import { language } from './i18n'

export class ApiError extends Error {
  status: number
  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

export async function api<T = unknown>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const response = await fetch(`/api${path}`, {
    method,
    headers: { 'x-cuadra': '1', 'x-lang': language, ...(body ? { 'content-type': 'application/json' } : {}) },
    body: body ? JSON.stringify(body) : undefined,
  })
  const data = await response.json().catch(() => ({}))
  if (!response.ok) {
    if (response.status === 401 && !path.startsWith('/auth/')) window.location.reload()
    const detail = Array.isArray(data.detail)
      ? data.detail.map((d: { msg: string }) => d.msg.replace('Value error, ', '')).join('. ')
      : data.detail
    throw new ApiError(response.status, detail || `Error ${response.status}`)
  }
  return data as T
}

export type Status = 'over' | 'ok' | 'under' | 'none'
export type Issue = { key: string; summary: string; minutes: number }
export type Other = { key: string; name: string; minutes: number }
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
}
export type CalendarData = {
  periods: { id: number; name: string; start_date: string; end_date: string; minutes_per_day: number }[]
  days_off: { id: number; day: string; kind: 'holiday' | 'vacation' | 'absence'; name: string; fraction: number; origin: string }[]
  imported?: number
}

export type SyncPhase = 'idle' | 'connect' | 'search' | 'worklogs' | 'classify' | 'save'
export type SyncStatus = {
  running: boolean; phase: SyncPhase; done: number; total: number; current: string; worklogs: number; issues: number
  elapsed_seconds: number | null; eta_seconds: number | null; finished_at: string | null; message: string; error: string; cancelled: boolean; cancelling: boolean
}
