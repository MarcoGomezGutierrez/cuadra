import { type FormEvent, useEffect, useState } from 'react'
import { api, type CalendarData } from '../api'
import { iso, longDate, parse, shiftDays } from '../format'
import { t } from '../i18n'
import { Alert } from '../ui'

type DayOff = CalendarData['days_off'][number]
type Props = { days: DayOff[]; onChange: (data: CalendarData) => void }

export const KINDS = ['vacation', 'holiday', 'absence', 'compensation'] as const
export const isLinked = (origin: string) => origin !== 'manual' && origin !== 'calendar'
/** Cadena de dos eslabones entrelazados: marca un día vinculado con el proveedor de fichajes. */
export const LinkedIcon = ({ legend = false }: { legend?: boolean }) => (
  <svg className={legend ? 'linked-icon in-legend' : 'linked-icon'} viewBox="0 0 24 24" aria-hidden="true">
    <g transform="rotate(-45 12 12)">
      <rect x="0.8" y="7.6" width="12.4" height="8.8" rx="4.4" />
      <rect x="10.8" y="7.6" width="12.4" height="8.8" rx="4.4" />
    </g>
  </svg>
)
export const providerName = (origin: string) => origin.charAt(0).toUpperCase() + origin.slice(1)

export const isWeekend = (day: string) => [0, 6].includes(parse(day).getDay())

function workingDays(from: string, to: string) {
  let count = 0
  for (let day = from; day <= to; day = shiftDays(day, 1)) if (!isWeekend(day)) count++
  return count
}

/** Año completo, mes a mes. Se marca un rango con dos pulsaciones: primer y último día. */
export default function YearCalendar({ days, onChange }: Props) {
  const today = iso(new Date())
  const [year, setYear] = useState(new Date().getFullYear())
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [hover, setHover] = useState('')
  const [form, setForm] = useState({ kind: 'vacation', fraction: 1, name: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const byDay = new Map(days.map((d) => [d.day, d]))
  const other = end || hover || start
  const [from, to] = start <= other ? [start, other] : [other, start]
  // El panel trabaja solo con lo pulsado: pasar el ratón pinta el rango pero no cambia qué se guarda o se quita.
  const last = end || start
  const marked = start ? days.filter((d) => d.day >= start && d.day <= last) : []
  const working = start ? workingDays(start, last) : 0

  function clear() {
    setStart('')
    setEnd('')
    setHover('')
    setError('')
    setForm({ ...form, name: '' })
  }

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === 'Escape' && clear()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  })

  function pick(day: string) {
    setError('')
    if (!start || end) {
      setStart(day)
      setEnd('')
      setHover('')
    } else if (day < start) {
      setEnd(start)
      setStart(day)
    } else {
      setEnd(day)
    }
  }

  async function run(action: () => Promise<void>) {
    setBusy(true)
    setError('')
    try {
      await action()
      clear()
    } catch (e) {
      setError((e as Error).message)
    }
    setBusy(false)
  }

  function save(e: FormEvent) {
    e.preventDefault()
    void run(async () => onChange(await api<CalendarData>('/calendar/days-off', 'POST', { ...form, start_date: start, end_date: last })))
  }

  const remove = () => run(async () => {
    for (const d of marked) onChange(await api<CalendarData>(`/calendar/days-off/${d.id}`, 'DELETE'))
  })

  const total = (kind: string) => days.filter((d) => d.kind === kind && d.day.startsWith(String(year))).reduce((a, d) => a + d.fraction, 0)

  function cell(day: string, number: number) {
    const off = byDay.get(day)
    const selected = start !== '' && day >= from && day <= to
    const linked = off && isLinked(off.origin)
    const classes = ['cal-day', isWeekend(day) && 'weekend', off && `off ${off.kind}`, off && off.fraction < 1 && 'half', selected && 'selected', day === today && 'today-mark', linked && 'linked']
    const label = longDate(day) + (off ? ` · ${t.calendar.kinds[off.kind]}${off.fraction < 1 ? ` ${t.calendar.half}` : ''}${off.name ? ` · ${off.name}` : ''}${linked ? ` · ${t.calendar.linked(providerName(off.origin))}` : ''}` : '')
    return (
      <button type="button" key={day} className={classes.filter(Boolean).join(' ')} title={label} aria-label={label} aria-pressed={selected}
        onClick={() => pick(day)} onMouseEnter={() => start && !end && setHover(day)}>
        {number}
        {linked && <LinkedIcon />}
      </button>
    )
  }

  return (
    <section className="card stack">
      <div className="between">
        <h2>{t.calendar.title(year)}</h2>
        <div className="row">
          <button type="button" onClick={() => setYear(year - 1)} aria-label={t.calendar.previousYear}>←</button>
          <button type="button" onClick={() => setYear(new Date().getFullYear())}>{t.calendar.thisYear}</button>
          <button type="button" onClick={() => setYear(year + 1)} aria-label={t.calendar.nextYear}>→</button>
        </div>
      </div>
      <p className="muted">{t.calendar.help}</p>
      <div className="legend">
        {KINDS.map((kind) => <span key={kind}><i className={`swatch ${kind}`} />{t.calendar.kinds[kind]}: <strong>{t.calendar.days(total(kind))}</strong></span>)}
        <span><i className="swatch vacation half" />{t.calendar.halfDay}</span>
        {days.some((d) => isLinked(d.origin)) && <span><LinkedIcon legend />{t.calendar.linkedLegend}</span>}
      </div>
      <div className="year">
        {t.calendar.months.map((month, m) => {
          const offset = (new Date(year, m, 1).getDay() + 6) % 7
          const length = new Date(year, m + 1, 0).getDate()
          return (
            <div className="month" key={month}>
              <h3>{month}</h3>
              <div className="month-grid">
                {t.calendar.weekdays.map((d, i) => <span className="weekday" key={i}>{d}</span>)}
                {Array.from({ length: offset }, (_, i) => <span key={`gap${i}`} />)}
                {Array.from({ length }, (_, i) => cell(iso(new Date(year, m, i + 1)), i + 1))}
              </div>
            </div>
          )
        })}
      </div>
      {start && (
        <form className="selection stack" onSubmit={save}>
          <div className="between">
            <strong>{start === last ? longDate(start) : `${longDate(start)} – ${longDate(last)}`} · {t.calendar.workingDays(working)}</strong>
            <button type="button" onClick={clear}>{t.common.cancel}</button>
          </div>
          {!end && <p className="small muted">{t.calendar.pickLast}</p>}
          {marked.length > 0 && (
            <div className="between">
              <span className="small">
                {t.calendar.registered} {marked.length === 1 ? `${t.calendar.kinds[marked[0].kind]}${marked[0].fraction < 1 ? ` ${t.calendar.half}` : ''}${marked[0].name ? ` · ${marked[0].name}` : ''}` : t.calendar.days(marked.length)}.
                {end && working > 0 && ` ${t.calendar.replaces}`}
              </span>
              <button type="button" className="danger" disabled={busy} onClick={remove}>{t.calendar.removeDays(marked.length)}</button>
            </div>
          )}
          {end && working > 0 && (
            <div className="row">
              <label>{t.calendar.type}<select value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>{KINDS.map((k) => <option key={k} value={k}>{t.calendar.kinds[k]}</option>)}</select></label>
              <label>{t.calendar.duration}<select value={form.fraction} onChange={(e) => setForm({ ...form, fraction: Number(e.target.value) })}><option value={1}>{t.calendar.fullDay}</option><option value={0.5}>{t.calendar.halfDay}</option></select></label>
              <label className="grow">{t.calendar.description}<input value={form.name} maxLength={120} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
              <button className="primary" disabled={busy}>{busy ? t.calendar.saving : t.common.save}</button>
            </div>
          )}
          {end && working === 0 && <p className="small muted">{t.calendar.weekendOnly}</p>}
          <Alert>{error}</Alert>
        </form>
      )}
    </section>
  )
}
