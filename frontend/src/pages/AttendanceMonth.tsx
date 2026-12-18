import { type Dispatch, type KeyboardEvent as ReactKeyboardEvent, type PointerEvent as ReactPointerEvent, type ReactNode, type SetStateAction, useEffect, useRef, useState } from 'react'
import { ApiError, api, type AttendanceDay, type AttendanceDetail, type AttendanceMonth, type CalendarRow, type DayEditBody, type SegmentBody, type SegmentChange } from '../api'
import { hm, longDate, parse } from '../format'
import { t } from '../i18n'
import { Alert, ConfirmDialog, useLoad } from '../ui'

export const monthName = (month: string) => parse(`${month}-01`).toLocaleDateString(t.locale, { month: 'long', year: 'numeric' })
// Como título, con la inicial en mayúscula en cualquier idioma (el español no la trae: «agosto de 2026»).
export const monthTitle = (month: string) => { const name = monthName(month); return name.charAt(0).toLocaleUpperCase(t.locale) + name.slice(1) }
export const signed = (minutes: number) => (minutes > 0 ? `+${hm(minutes)}` : hm(minutes))
const clock = (minutes: number) => `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}`
const minutesOf = (value: string) => { const [h, m] = value.split(':').map(Number); return (h || 0) * 60 + (m || 0) }
const kindName = (kind: string | null) => (kind ? t.calendar.kinds[kind as keyof typeof t.calendar.kinds] ?? kind : t.attendance.worked)

type Choice = 'onsite' | 'telework'
type Cls = Choice | 'unknown'
type DayRow = AttendanceDay & { jira: number }
type Part = { key: string; cls: Cls; label: string; minutes: number; start: string | null; end: string | null; id?: number; pending: boolean }
type Totals = { onsite: number; telework: number; possible: number }
const SNAP = 5 // minutos
const dateLabel = (day: string) => parse(day).toLocaleDateString(t.locale, { weekday: 'short', day: 'numeric' })
const totalsKey = { onsite: 'onsite', telework: 'telework', unknown: 'possible' } as const

// Filas de un día: sus fichajes y, si no los tiene, el reparto guardado.
function partsOf(d: AttendanceDay): Part[] {
  if (d.segments.length) {
    return d.segments.map((s) => ({ key: String(s.id), id: s.id, cls: s.classification, minutes: s.minutes, start: s.start, end: s.end,
      label: s.label || (t.attendance.modes[s.mode as 'onsite' | 'web' | 'other'] ?? s.mode), pending: s.classification === 'unknown' }))
  }
  const entry = (cls: Cls, minutes: number, pending = false): Part[] => (minutes > 0
    ? [{ key: cls, cls, minutes, start: null, end: null, pending, label: d.edited ? t.attendance.manualSplit : (pending ? t.attendance.modes.web : '') }]
    : [])
  return [...entry('onsite', d.onsite), ...entry('telework', d.telework), ...entry('unknown', d.possible_telework, true)]
}

const totalsOf = (d: AttendanceDay): Totals => ({ onsite: d.onsite, telework: d.telework, possible: d.possible_telework })

// Ventana horaria del día (con una hora de margen) para colocar los fichajes en una línea de tiempo.
function windowOf(d: AttendanceDay) {
  const starts = d.segments.flatMap((s) => (s.start ? [minutesOf(s.start)] : []))
  const ends = d.segments.flatMap((s) => (s.end ? [minutesOf(s.end)] : s.start ? [minutesOf(s.start)] : []))
  if (!starts.length) return null
  return { from: Math.max(0, Math.floor((Math.min(...starts) - 60) / 30) * 30), to: Math.min(1440, Math.ceil((Math.max(...ends) + 60) / 30) * 30) }
}

function DayBar({ d }: { d: AttendanceDay }) {
  const scale = Math.max(d.theoretical, d.onsite + d.telework + d.possible_telework, 1)
  const width = (minutes: number) => ({ width: `${(minutes / scale) * 100}%` })
  return (
    <div className="dbar" role="img" aria-label={`${t.attendance.onsite} ${hm(d.onsite)} · ${t.attendance.telework} ${hm(d.telework)}`}>
      <span className="dbar-fill onsite" style={width(d.onsite)} />
      <span className="dbar-fill telework" style={width(d.telework)} />
      <span className="dbar-fill unknown" style={width(d.possible_telework)} />
      {d.theoretical > 0 && <span className="dbar-mark" style={{ left: `${(d.theoretical / scale) * 100}%` }} />}
    </div>
  )
}

type TrackProps = {
  p: Part; win: { from: number; to: number } | null; scale: number; editing: boolean
  onTimes: (start: string, end: string) => void; onMinutes: (minutes: number) => void; onToggle: () => void
}

// Barra de un fichaje. En modo edición se arrastran sus extremos (Shift: de minuto en minuto), se ajustan con las flechas
// del teclado (Shift: de 5 en 5) y un clic cambia su tipo. La hora exacta también se escribe en la fila.
function Track({ p, win, scale, editing, onTimes, onMinutes, onToggle }: TrackProps) {
  const ref = useRef<HTMLSpanElement>(null)
  const timer = useRef<number | undefined>(undefined)
  const [drag, setDrag] = useState<{ start: number; end: number } | null>(null)
  const timed = p.start !== null && p.end !== null && win !== null
  if (!timed && !editing) return <span />
  const base = timed ? { start: minutesOf(p.start!), end: minutesOf(p.end!) } : { start: 0, end: p.minutes }
  const origin = timed ? win!.from : 0
  const range = timed ? win!.to - win!.from : scale
  const cur = drag ?? base
  const place = (edge: 'start' | 'end', value: number, from: { start: number; end: number }) => (edge === 'start'
    ? { start: Math.min(Math.max(value, origin), from.end - 1), end: from.end }
    : { start: from.start, end: Math.max(Math.min(value, origin + range), from.start + (timed ? 1 : 0)) })
  const commit = (next: { start: number; end: number }) => {
    if (next.start === base.start && next.end === base.end) return
    if (timed) onTimes(clock(next.start), clock(next.end)); else onMinutes(next.end - next.start)
  }
  const begin = (edge: 'start' | 'end') => (e: ReactPointerEvent<HTMLElement>) => {
    e.preventDefault(); e.stopPropagation()
    const width = ref.current!.getBoundingClientRect().width
    const x0 = e.clientX
    const handle = e.currentTarget
    handle.setPointerCapture(e.pointerId)
    let last = base
    const move = (ev: PointerEvent) => {
      const step = ev.shiftKey ? 1 : SNAP
      const delta = Math.round((((ev.clientX - x0) / width) * range) / step) * step
      last = place(edge, base[edge] + delta, base)
      setDrag(last)
    }
    const up = () => {
      handle.removeEventListener('pointermove', move); handle.removeEventListener('pointerup', up); handle.removeEventListener('pointercancel', up)
      setDrag(null)
      commit(last)
    }
    handle.addEventListener('pointermove', move); handle.addEventListener('pointerup', up); handle.addEventListener('pointercancel', up)
  }
  const key = (edge: 'start' | 'end') => (e: ReactKeyboardEvent<HTMLElement>) => {
    const sign = e.key === 'ArrowRight' || e.key === 'ArrowUp' ? 1 : e.key === 'ArrowLeft' || e.key === 'ArrowDown' ? -1 : 0
    if (!sign) return
    e.preventDefault()
    const next = place(edge, cur[edge] + sign * (e.shiftKey ? SNAP : 1), cur)
    setDrag(next)
    window.clearTimeout(timer.current) // se guarda cuando se deja de pulsar, no en cada pulsación
    timer.current = window.setTimeout(() => { setDrag(null); commit(next) }, 600)
  }
  const handle = (edge: 'start' | 'end') => (
    <i className={`handle ${edge === 'start' ? 'l' : 'r'}`} role="slider" tabIndex={0} aria-label={edge === 'start' ? t.attendance.startLabel : t.attendance.endLabel}
      aria-valuenow={cur[edge]} onPointerDown={begin(edge)} onKeyDown={key(edge)} onClick={(e) => e.stopPropagation()} />
  )
  const toggles = editing && p.cls !== 'unknown'
  return (
    <span ref={ref} className={`fseg-track${editing ? ' edit' : ''}`}>
      <span className={`fseg-fill ${p.cls}${toggles ? ' toggle' : ''}`} onClick={toggles && !drag ? onToggle : undefined}
        title={toggles ? t.attendance.clickToSwitch : undefined}
        style={{ left: `${((cur.start - origin) / range) * 100}%`, width: `${Math.max(((cur.end - cur.start) / range) * 100, 0.8)}%` }}>
        {editing && timed && handle('start')}
        {editing && handle('end')}
        {drag && <span className="tip">{timed ? `${clock(cur.start)} – ${clock(cur.end)} · ` : ''}{hm(cur.end - cur.start)}</span>}
      </span>
    </span>
  )
}

// Hora exacta de un fichaje (o su duración si no tiene horas), para teclearla en modo edición.
function TimeFields({ p, act }: { p: Part; act: { times: (start: string, end: string) => void; minutes: (minutes: number) => void } }) {
  const field = (value: string, label: string, apply: (v: string) => void) => (
    <input type="time" key={value} defaultValue={value} aria-label={label} onBlur={(e) => { if (e.target.value && e.target.value !== value) apply(e.target.value) }}
      onKeyDown={(e) => { if (e.key === 'Enter') e.currentTarget.blur() }} />
  )
  if (p.start && p.end) {
    return <span className="fseg-time fields">{field(p.start, t.attendance.startLabel, (v) => act.times(v, p.end!))}<span>–</span>{field(p.end, t.attendance.endLabel, (v) => act.times(p.start!, v))}</span>
  }
  return <span className="fseg-time fields">{field(clock(p.minutes), t.attendance.durationLabel, (v) => act.minutes(minutesOf(v)))}</span>
}

type QuickActions = { setClass: (d: DayRow, p: Part, c: Choice) => void }
type EditActions = {
  setTimes: (p: Part, start: string, end: string) => void
  setMinutes: (d: DayRow, p: Part, minutes: number) => void
  setAll: (d: DayRow, c: Choice) => void
  setKind: (d: DayRow, kind: AttendanceDay['kind']) => void
  setTheoretical: (d: DayRow, minutes: number) => void
  setWorked: (d: DayRow, minutes: number) => void
}
type Actions = QuickActions & EditActions
type RowActions = QuickActions & Partial<EditActions> // fuera del modo edición solo se cambia el tipo

function SegmentRow({ d, p, win, readOnly, editing, act }: { d: DayRow; p: Part; win: ReturnType<typeof windowOf>; readOnly: boolean; editing: boolean; act: RowActions }) {
  const scale = Math.min(Math.max(d.theoretical, d.worked, 60) * 1.15, 1440)
  const toggle = (c: Choice) => (
    <button className={p.cls === c ? `on ${c}` : ''} aria-pressed={p.cls === c} onClick={() => act.setClass(d, p, c)}>{t.attendance[c]}</button>
  )
  return (
    <div className={`fseg ${p.cls}${editing ? ' editing' : ''}`}>
      {editing
        ? <TimeFields p={p} act={{ times: (a, b) => act.setTimes?.(p, a, b), minutes: (m) => act.setMinutes?.(d, p, m) }} />
        : <span className="fseg-time">{p.start ? `${p.start} – ${p.end ?? '…'}` : '—'}</span>}
      <span className="fseg-label">{p.label || kindName(null)}</span>
      <Track p={p} win={win} scale={scale} editing={editing}
        onTimes={(s, e) => act.setTimes?.(p, s, e)} onMinutes={(m) => act.setMinutes?.(d, p, m)} onToggle={() => act.setClass(d, p, p.cls === 'onsite' ? 'telework' : 'onsite')} />
      <strong className="fseg-min">{p.minutes ? hm(p.minutes) : ''}</strong>
      <span className="fseg-control">
        {p.pending && <span className="fseg-warn">⚠ {t.attendance.toConfirm}</span>}
        {!readOnly && <span className="seg-toggle" role="group">{toggle('onsite')}{toggle('telework')}</span>}
      </span>
    </div>
  )
}

function DayTools({ d, hasParts, act, onCancel, onSave }: { d: DayRow; hasParts: boolean; act: Actions; onCancel: () => void; onSave: () => void }) {
  const time = (value: number, apply: (minutes: number) => void) => (
    <input type="time" key={value} defaultValue={clock(value)} onBlur={(e) => { if (minutesOf(e.target.value) !== value) apply(minutesOf(e.target.value)) }} />
  )
  return (
    <div className="fday-tools">
      <label>{t.attendance.kindLabel}
        <select value={d.kind} onChange={(e) => act.setKind(d, e.target.value as AttendanceDay['kind'])}>
          <option value="none">{t.attendance.worked}</option>
          {(['holiday', 'vacation', 'company_day', 'strike'] as const).map((k) => <option key={k} value={k}>{t.attendance.kinds[k]}</option>)}
        </select>
      </label>
      {d.kind === 'none' && <label>{t.attendance.theoretical}{time(d.theoretical, (m) => act.setTheoretical(d, m))}</label>}
      {d.kind === 'none' && !hasParts && <label>{t.attendance.worked}{time(d.worked, (m) => act.setWorked(d, m))}</label>}
      {d.kind === 'none' && hasParts && <>
        <button onClick={() => act.setAll(d, 'onsite')}>{t.attendance.allOnsite}</button>
        <button onClick={() => act.setAll(d, 'telework')}>{t.attendance.allTelework}</button>
      </>}
      <span className="muted small fday-hint">{t.attendance.dragHelp}</span>
      <span className="fday-buttons">
        <button onClick={onCancel}>{t.common.cancel}</button>
        <button className="primary" onClick={onSave}>{t.common.save}</button>
      </span>
    </div>
  )
}

type ViewProps = { d: DayRow; readOnly: boolean; editing: boolean; act: RowActions; onEdit?: () => void; tools?: ReactNode }

function DayView({ d, readOnly, editing, act, onEdit, tools }: ViewProps) {
  const free = d.kind !== 'none'
  const parts = free ? [] : partsOf(d)
  const win = windowOf(d)
  return (
    <div className={`fday${d.possible_telework > 0 ? ' pending' : ''}${d.unclassified ? ' unclassified' : ''}${free ? ' off' : ''}${editing ? ' editing' : ''}`}>
      <div className="fday-head">
        <strong className="fday-date">{dateLabel(d.day)}{d.edited && <span title={t.attendance.edited}> ✎</span>}</strong>
        {d.kind !== 'none' ? <span className={`badge kind-${d.kind}`}>{t.attendance.kinds[d.kind]}</span> : d.unclassified ? <span className="badge none" title={t.attendance.unclassifiedHelp}>{t.attendance.unclassified}</span> : <DayBar d={d} />}
        {free ? <span /> : <span className="fday-total"><strong>{hm(d.worked)}</strong> <span className="muted small">/ {hm(d.theoretical)}</span></span>}
        {free ? <span /> : <span className="small tone-under" title="Jira">{d.open ? t.attendance.open : d.jira > 0 && d.jira !== d.worked ? `Jira ${hm(d.jira)}` : ''}</span>}
        {editing || readOnly ? <span /> : <button onClick={onEdit}>{t.common.edit}</button>}
      </div>
      {parts.length > 0 && (
        <div className="fseg-list">
          {parts.map((p) => <SegmentRow key={p.key} d={d} p={p} win={win} readOnly={readOnly} editing={editing} act={act} />)}
        </div>
      )}
      {tools}
    </div>
  )
}

type SegState = { cls: Cls; start: string | null; end: string | null; minutes: number }
type Draft = { kind: AttendanceDay['kind']; theoretical: number; totals: Totals; segs: Record<number, SegState> }

const draftOf = (d: DayRow): Draft => ({ kind: d.kind, theoretical: d.theoretical, totals: totalsOf(d),
  segs: Object.fromEntries(d.segments.map((s) => [s.id, { cls: s.classification, start: s.start, end: s.end, minutes: s.minutes }])) })

// El día tal como quedaría con los cambios del borrador (mismas reglas que el servidor).
function applyDraft(d: DayRow, draft: Draft): DayRow {
  const segments = d.segments.map((s) => ({ ...s, classification: draft.segs[s.id].cls, start: draft.segs[s.id].start, end: draft.segs[s.id].end, minutes: draft.segs[s.id].minutes }))
  const sum = (cls: Cls, only = (_: AttendanceDay['segments'][number]) => true) => segments.filter((s) => s.classification === cls && only(s)).reduce((a, s) => a + s.minutes, 0)
  const totals: Totals = segments.length
    ? { onsite: sum('onsite'), telework: sum('telework'), possible: sum('unknown', (s) => !s.label.trim() && s.mode === 'web') }
    : draft.totals
  const before = totalsOf(d)
  const worked = segments.length
    ? d.worked + segments.reduce((a, s, i) => a + s.minutes - d.segments[i].minutes, 0)
    : d.worked + (totals.onsite + totals.telework + totals.possible) - (before.onsite + before.telework + before.possible)
  const starts = segments.flatMap((s) => (s.start ? [s.start] : [])).sort()
  const ends = segments.flatMap((s) => (s.end ? [s.end] : [])).sort()
  return { ...d, kind: draft.kind, theoretical: draft.theoretical, segments, onsite: totals.onsite, telework: totals.telework, possible_telework: totals.possible, worked,
    first_in: starts[0] ?? d.first_in, last_out: ends.length ? ends[ends.length - 1] : d.last_out }
}

function draftActions(setDraft: Dispatch<SetStateAction<Draft>>): Actions {
  const moveTo = (totals: Totals, from: Cls, to: Choice, minutes: number): Totals => ({ ...totals, [totalsKey[from]]: totals[totalsKey[from]] - minutes, [totalsKey[to]]: totals[totalsKey[to]] + minutes })
  const seg = (id: number, change: Partial<SegState>) => setDraft((x) => ({ ...x, segs: { ...x.segs, [id]: { ...x.segs[id], ...change } } }))
  return {
    setClass: (_, p, c) => (p.id !== undefined ? seg(p.id, { cls: c }) : setDraft((x) => ({ ...x, totals: moveTo(x.totals, p.cls, c, p.minutes) }))),
    setTimes: (p, start, end) => { if (minutesOf(end) > minutesOf(start)) seg(p.id!, { start, end, minutes: minutesOf(end) - minutesOf(start) }) },
    setMinutes: (_, p, minutes) => (p.id !== undefined ? seg(p.id, { minutes }) : setDraft((x) => ({ ...x, totals: { ...x.totals, [totalsKey[p.cls]]: minutes } }))),
    setAll: (d, c) => setDraft((x) => (d.segments.length
      ? { ...x, segs: Object.fromEntries(Object.entries(x.segs).map(([id, g]) => [id, { ...g, cls: c }])) }
      : { ...x, totals: { onsite: 0, telework: 0, possible: 0, [c]: x.totals.onsite + x.totals.telework + x.totals.possible } })),
    setKind: (_, kind) => setDraft((x) => ({ ...x, kind })),
    setTheoretical: (_, theoretical) => setDraft((x) => ({ ...x, theoretical })),
    setWorked: (_, minutes) => setDraft((x) => ({ ...x, totals: { onsite: minutes, telework: 0, possible: 0 } })),
  }
}

// Lo que se envía al guardar: solo los fichajes que han cambiado.
function bodyOf(d: DayRow, view: DayRow, draft: Draft): DayEditBody {
  if (view.kind !== 'none') return { kind: view.kind, worked: 0, theoretical: view.theoretical, telework: 0, onsite: 0 }
  const segments = d.segments.flatMap((s) => {
    const g = draft.segs[s.id]
    const change: SegmentChange = { id: s.id }
    if (g.cls !== s.classification && g.cls !== 'unknown') change.classification = g.cls
    if (g.start !== s.start || g.end !== s.end) { change.start = g.start ?? undefined; change.end = g.end ?? undefined } else if (g.minutes !== s.minutes) change.minutes = g.minutes
    return Object.keys(change).length > 1 ? [change] : []
  })
  const sum = view.onsite + view.telework + view.possible_telework
  return { kind: 'none', theoretical: view.theoretical, worked: Math.max(view.worked, sum), onsite: view.onsite, telework: view.telework, possible: view.possible_telework, segments }
}

// Edición de un día sobre un borrador: nada se guarda hasta pulsar Guardar.
function EditingDay({ d, onSave, onCancel }: { d: DayRow; onSave: (body: DayEditBody) => void; onCancel: () => void }) {
  const [draft, setDraft] = useState(() => draftOf(d))
  const [act] = useState(() => draftActions(setDraft))
  const view = applyDraft(d, draft)
  const tools = <DayTools d={view} hasParts={view.kind === 'none' && partsOf(view).length > 0} act={act} onCancel={onCancel} onSave={() => onSave(bodyOf(d, view, draft))} />
  return <DayView d={view} readOnly={false} editing act={act} tools={tools} />
}

type CardProps = { d: DayRow; readOnly: boolean; editing: boolean; act: QuickActions; onEdit: () => void; onSave: (body: DayEditBody) => void; onCancel: () => void }

function DayCard({ d, readOnly, editing, act, onEdit, onSave, onCancel }: CardProps) {
  return editing ? <EditingDay d={d} onSave={onSave} onCancel={onCancel} /> : <DayView d={d} readOnly={readOnly} editing={false} act={act} onEdit={onEdit} />
}

type DaysProps = { detail: AttendanceDetail; readOnly: boolean; reload: (data: AttendanceDetail) => void; onStale: () => void; onChanged: () => void }

// Un mes validado solo se puede tocar con la edición habilitada (readOnly = false); un borrador siempre.
function Days({ detail, readOnly, reload, onStale, onChanged }: DaysProps) {
  const [editing, setEditing] = useState('')
  const [error, setError] = useState('')
  const base = `/attendance/months/${detail.id}`
  useEffect(() => { if (readOnly) setEditing('') }, [readOnly])
  // Si el mes, el día o el fichaje ya no existen (se cambió desde otra pantalla), se recarga en vez de enseñar el error.
  function fail(e: unknown) {
    if (e instanceof ApiError && e.status === 404) { setEditing(''); onStale() } else setError((e as Error).message)
  }
  async function run(call: () => Promise<AttendanceDetail>) {
    try {
      reload(await call())
      setError('')
      onChanged()
    } catch (e) {
      fail(e)
    }
  }
  const patchDay = (d: DayRow, kind: AttendanceDay['kind'], theoretical: number, totals: Totals) => run(() => api<AttendanceDetail>(`${base}/days/${d.day}`, 'PATCH', {
    kind, theoretical, worked: totals.onsite + totals.telework + totals.possible, onsite: totals.onsite, telework: totals.telework, possible: totals.possible } as DayEditBody))
  const patchSegment = (id: number, body: SegmentBody) => run(() => api<AttendanceDetail>(`${base}/segments/${id}`, 'PATCH', body))
  const act: QuickActions = {
    setClass: (d, p, c) => {
      if (p.id !== undefined) return void patchSegment(p.id, { classification: c })
      const totals = totalsOf(d)
      totals[totalsKey[p.cls]] -= p.minutes
      totals[totalsKey[c]] += p.minutes
      void patchDay(d, d.kind, d.theoretical, totals)
    },
  }
  async function save(day: string, body: DayEditBody) {
    try {
      reload(await api<AttendanceDetail>(`${base}/days/${day}`, 'PATCH', body))
      setEditing('')
      setError('')
      onChanged()
    } catch (e) {
      fail(e)
    }
  }
  const resolve = (choice: Choice) => run(() => api<AttendanceDetail>(`${base}/resolve`, 'POST', { choice, day: null }))
  return (
    <div className="scroll">
      <Alert>{error}</Alert>
      {detail.unclassified_days > 0 && (
        <div className="alert info" role="status">
          <strong>{t.attendance.unclassifiedTitle(detail.unclassified_days)}</strong> {t.attendance.unclassifiedHelp}
        </div>
      )}
      {detail.pending_days > 0 && (
        <div className="alert warning" role="status">
          <strong className="tone-under">⚠ {t.attendance.pendingTitle(detail.pending_days)}</strong> {t.attendance.pendingHelp}
          {readOnly ? <p className="small">{t.attendance.enableEditHint}</p> : (
            <div className="row">
              <button className="mode-onsite" onClick={() => void resolve('onsite')}>{t.attendance.allPendingOnsite}</button>
              <button className="mode-telework" onClick={() => void resolve('telework')}>{t.attendance.allPendingTelework}</button>
            </div>
          )}
        </div>
      )}
      <p className="muted small">{t.attendance.legendHelp}</p>
      <div className="fdays">
        {detail.day_rows.map((d) => (
          <DayCard key={d.day} d={d} act={act} editing={editing === d.day} readOnly={readOnly}
            onEdit={() => setEditing(d.day)} onCancel={() => setEditing('')} onSave={(body) => void save(d.day, body)} />
        ))}
      </div>
    </div>
  )
}

function CalendarDiff({ rows, choices, setChoices }: { rows: CalendarRow[]; choices: Record<string, string>; setChoices: (c: Record<string, string>) => void }) {
  const differences = rows.filter((r) => r.state !== 'same')
  const same = rows.length - differences.length
  if (!rows.length) return null
  return (
    <section className="stack">
      <h3>{t.attendance.calendarTitle}</h3>
      <p className="muted small">{t.attendance.calendarHelp(same)}</p>
      {differences.map((r) => {
        const side = choices[r.day] ?? r.default
        const pick = (value: string) => setChoices({ ...choices, [r.day]: value })
        return (
          <div key={r.day} className="row wrap">
            <strong>{longDate(r.day)}</strong>
            <label className="inline"><input type="radio" name={`cal-${r.day}`} checked={side === 'imported'} onChange={() => pick('imported')} />{t.attendance.pdfSays(kindName(r.imported))}</label>
            <label className="inline"><input type="radio" name={`cal-${r.day}`} checked={side === 'manual'} onChange={() => pick('manual')} />{t.attendance.calendarHas(kindName(r.manual))}</label>
          </div>
        )
      })}
    </section>
  )
}

function Compare({ detail }: { detail: AttendanceDetail }) {
  const worked = detail.day_rows.reduce((a, d) => a + (d.kind === 'none' ? d.worked : 0), 0)
  return (
    <section className="stack">
      <h3>{t.attendance.jiraTitle}</h3>
      <p className="muted small">{t.attendance.jiraHelp(hm(worked), hm(detail.jira_total))}</p>
      <div className="scroll"><table>
        <thead><tr><th>{t.attendance.week}</th><th>{t.attendance.worked}</th><th>Jira</th><th>{t.attendance.difference}</th></tr></thead>
        <tbody>{detail.weeks.map((w) => (
          <tr key={w.start}><td>{longDate(w.start)}</td><td>{hm(w.worked)}</td><td>{hm(w.jira)}</td>
            <td className={w.jira > w.worked ? 'tone-over' : w.jira < w.worked ? 'tone-under' : 'tone-ok'}>{signed(w.jira - w.worked)}</td></tr>
        ))}</tbody>
      </table></div>
    </section>
  )
}

function Changes({ detail }: { detail: AttendanceDetail }) {
  if (!detail.changes.length) return null
  const text = (c: AttendanceDetail['changes'][number]['before']) => (!c ? t.attendance.noRow : c.kind === 'none' ? hm(c.worked) : kindName(c.kind === 'company_day' ? 'compensation' : c.kind === 'strike' ? 'absence' : c.kind))
  return (
    <section className="stack">
      <h3>{t.attendance.changesTitle(detail.changes.length)}</h3>
      {detail.changes.map((c) => <div key={c.day} className="small">{longDate(c.day)}: {text(c.before)} → {text(c.after)}</div>)}
    </section>
  )
}

const share = (minutes: number, total: number) => `${Math.round((minutes / total) * 100)} %`

// Resumen del mes en indicadores: horas con su barra, saldos, días con etiquetas y reparto presencial / teletrabajo.
function Summary({ s }: { s: AttendanceMonth }) {
  const total = Math.max(s.onsite + s.telework + s.possible_telework, 1)
  const tone = (minutes: number) => (minutes < 0 ? 'tone-under' : 'tone-ok')
  const arrow = (minutes: number) => (minutes < 0 ? '▼' : minutes > 0 ? '▲' : '●')
  const parts = [
    { cls: 'onsite', label: t.attendance.onsite, minutes: s.onsite },
    { cls: 'telework', label: t.attendance.telework, minutes: s.telework },
    { cls: 'unknown', label: t.attendance.possible, minutes: s.possible_telework },
  ]
  return (
    <div className="kpis">
      <div className="kpi">
        <span className="kpi-label">{t.attendance.worked}</span>
        <strong className="kpi-value">{hm(s.worked)}</strong>
        <span className="kpi-sub">{t.attendance.of(hm(s.theoretical))} · {share(s.worked, Math.max(s.theoretical, 1))}</span>
      </div>
      <div className="kpi">
        <span className="kpi-label">{t.attendance.balance}</span>
        <strong className={`kpi-value ${tone(s.balance)}`}><small>{arrow(s.balance)}</small> {signed(s.balance)}</strong>
        <span className="kpi-sub">{t.attendance.balanceHelp}</span>
      </div>
      <div className="kpi">
        <span className="kpi-label">{t.attendance.accumulated}</span>
        <strong className={`kpi-value ${tone(s.accumulated)}`}><small>{arrow(s.accumulated)}</small> {signed(s.accumulated)}</strong>
        <span className={`kpi-sub${s.balance_reliable ? '' : ' tone-under'}`}>{s.balance_reliable ? t.attendance.accumulatedHelp : t.attendance.unreliable(signed(s.accumulated_adjusted))}</span>
      </div>
      <div className="kpi">
        <span className="kpi-label">{t.attendance.daysTitle}</span>
        <strong className="kpi-value">{s.days} <small>{t.attendance.workedDays}</small></strong>
        <span className="kpi-sub pills">
          {s.vacations + s.holidays + s.company_days + s.strikes + s.open_days === 0 && t.attendance.noAbsences}
          {s.vacations > 0 && <span className="pill vacation">{t.attendance.chips.vacations(s.vacations)}</span>}
          {s.holidays + s.company_days > 0 && <span className="pill holiday">{t.attendance.chips.holidays(s.holidays + s.company_days)}</span>}
          {s.strikes > 0 && <span className="pill strike">{t.attendance.chips.strikes(s.strikes)}</span>}
          {s.open_days > 0 && <span className="pill open" title={t.attendance.openDays(s.open_days)}>{t.attendance.chips.open(s.open_days)}</span>}
        </span>
      </div>
      <div className="kpi wide">
        <span className="kpi-label">{t.attendance.workMode}</span>
        <span className="mtile-split big" role="img" aria-label={parts.map((p) => `${p.label} ${hm(p.minutes)}`).join(' · ')}>
          {parts.map((p) => <span key={p.cls} className={p.cls} style={{ width: `${(p.minutes / total) * 100}%` }} />)}
        </span>
        <span className="split-legend">
          {parts.filter((p) => p.cls !== 'unknown' || p.minutes > 0).map((p) => (
            <span key={p.cls} className="split-item"><i className={`dot ${p.cls}`} /> {p.label} <strong>{hm(p.minutes)}</strong> <span className="muted">{share(p.minutes, total)}</span></span>
          ))}
        </span>
      </div>
    </div>
  )
}

type Props = { m: AttendanceMonth; update: boolean; onValidate: (choices: Record<string, string>) => void; onDiscard: () => void; onStale: () => void; onChanged: () => void }

export default function MonthDetail({ m, update, onValidate, onDiscard, onStale, onChanged }: Props) {
  const [choices, setChoices] = useState<Record<string, string>>({})
  const [editMode, setEditMode] = useState(false) // solo un mes validado necesita habilitarla
  const [asking, setAsking] = useState(false)
  const draft = m.status === 'draft'
  const { data, error, setData, reload } = useLoad(() => api<AttendanceDetail>(`/attendance/months/${m.id}`), [m.id])
  const s = data ?? m
  return (
    <section className="card stack" aria-label={monthTitle(m.month)}>
      <div className="month-head">
        <h2>
          {monthTitle(m.month)} <span className={`badge ${draft ? 'under' : 'ok'}`}>{t.attendance.status[m.status]}</span>
          {update && draft && <> <span className="badge none">{t.attendance.update}</span></>}
          {s.unclassified_days > 0 && <> <span className="badge none" title={t.attendance.unclassifiedHelp}>{t.attendance.unclassifiedBadge(s.unclassified_days)}</span></>}
          {s.pending_days > 0 && <> <span className="badge pending" title={t.attendance.pendingHelp}>⚠ {t.attendance.pendingBadge(s.pending_days)}</span></>}
        </h2>
        <div className="row">
          {!draft && (editMode
            ? <button type="button" onClick={() => setEditMode(false)}>{t.attendance.finishEdit}</button>
            : <button type="button" className="primary" onClick={() => setAsking(true)}>{t.attendance.enableEdit}</button>)}
          <button type="button" className="danger trash" onClick={onDiscard}>
            <svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
              <path d="M3 6h18" /><path d="M8 6V4h8v2" /><path d="M6 6l1 14h10l1-14" /><path d="M10 11v6M14 11v6" />
            </svg>
            {draft ? t.attendance.discard : t.common.delete}
          </button>
        </div>
      </div>
      {!draft && editMode && <div className="alert info" role="status">{t.attendance.editEnabledNote}</div>}
      <p className="muted small">
        {t.attendance.period(longDate(m.period_start), longDate(m.period_end))}
        {m.generated_at && <> · {t.attendance.generated(new Date(m.generated_at).toLocaleString(t.locale))}</>}
      </p>
      <Summary s={s} />
      {draft && <div className="row end"><button className="primary" onClick={() => onValidate(choices)}>{t.attendance.validate}</button></div>}
      <Alert>{error}</Alert>
      {asking && (
        <ConfirmDialog title={t.attendance.editValidatedTitle} text={t.attendance.editValidatedText} confirm={t.attendance.editValidatedConfirm} cancel={t.common.cancel}
          onCancel={() => setAsking(false)} onConfirm={() => { setEditMode(true); setAsking(false) }} />
      )}
      {data && (
        <div className="stack">
          {draft && <Changes detail={data} />}
          {draft && <CalendarDiff rows={data.calendar} choices={choices} setChoices={setChoices} />}
          <Days detail={data} readOnly={!draft && !editMode} reload={setData} onChanged={onChanged} onStale={() => { void reload(); onStale() }} />
          <Compare detail={data} />
        </div>
      )}
    </section>
  )
}
