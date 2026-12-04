import { type FormEvent, useEffect, useState } from 'react'
import { api, type CalendarData } from '../api'
import { iso, longDate, parse, shiftDays } from '../format'
import { Alert } from '../ui'

type DayOff = CalendarData['days_off'][number]
type Props = { days: DayOff[]; onChange: (data: CalendarData) => void }

const KIND = { vacation: 'Vacaciones', holiday: 'Festivo', absence: 'Ausencia' } as const
const MONTHS = ['Enero', 'Febrero', 'Marzo', 'Abril', 'Mayo', 'Junio', 'Julio', 'Agosto', 'Septiembre', 'Octubre', 'Noviembre', 'Diciembre']
const WEEKDAYS = ['L', 'M', 'X', 'J', 'V', 'S', 'D']

const isWeekend = (day: string) => [0, 6].includes(parse(day).getDay())

function workingDays(from: string, to: string) {
  let count = 0
  for (let day = from; day <= to; day = shiftDays(day, 1)) if (!isWeekend(day)) count++
  return count
}

const plural = (n: number, one: string, many: string) => `${n.toLocaleString('es-ES')} ${n === 1 ? one : many}`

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
    const classes = ['cal-day', isWeekend(day) && 'weekend', off && `off ${off.kind}`, off && off.fraction < 1 && 'half', selected && 'selected', day === today && 'today-mark']
    const label = longDate(day) + (off ? ` · ${KIND[off.kind]}${off.fraction < 1 ? ' (medio día)' : ''}${off.name ? ` · ${off.name}` : ''}` : '')
    return (
      <button type="button" key={day} className={classes.filter(Boolean).join(' ')} title={label} aria-label={label} aria-pressed={selected}
        onClick={() => pick(day)} onMouseEnter={() => start && !end && setHover(day)}>
        {number}
      </button>
    )
  }

  return (
    <section className="card stack">
      <div className="between">
        <h2>Calendario {year}</h2>
        <div className="row">
          <button type="button" onClick={() => setYear(year - 1)} aria-label="Año anterior">←</button>
          <button type="button" onClick={() => setYear(new Date().getFullYear())}>Este año</button>
          <button type="button" onClick={() => setYear(year + 1)} aria-label="Año siguiente">→</button>
        </div>
      </div>
      <p className="muted">Pulsa el primer día y después el último para dar de alta vacaciones, festivos o ausencias. Para un solo día, púlsalo dos veces. Los fines de semana no se cuentan.</p>
      <div className="legend">
        {Object.entries(KIND).map(([kind, label]) => <span key={kind}><i className={`swatch ${kind}`} />{label}: <strong>{plural(total(kind), 'día', 'días')}</strong></span>)}
        <span><i className="swatch vacation half" />Medio día</span>
      </div>
      <div className="year">
        {MONTHS.map((month, m) => {
          const offset = (new Date(year, m, 1).getDay() + 6) % 7
          const length = new Date(year, m + 1, 0).getDate()
          return (
            <div className="month" key={month}>
              <h3>{month}</h3>
              <div className="month-grid">
                {WEEKDAYS.map((d) => <span className="weekday" key={d}>{d}</span>)}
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
            <strong>{start === last ? longDate(start) : `${longDate(start)} – ${longDate(last)}`} · {plural(working, 'día laborable', 'días laborables')}</strong>
            <button type="button" onClick={clear}>Cancelar</button>
          </div>
          {!end && <p className="small muted">Pulsa el último día (o el mismo otra vez si es solo uno).</p>}
          {marked.length > 0 && (
            <div className="between">
              <span className="small">
                Ya registrado: {marked.length === 1 ? `${KIND[marked[0].kind]}${marked[0].fraction < 1 ? ' (medio día)' : ''}${marked[0].name ? ` · ${marked[0].name}` : ''}` : plural(marked.length, 'día', 'días')}.
                {end && working > 0 && ' Si guardas, se sustituye.'}
              </span>
              <button type="button" className="danger" disabled={busy} onClick={remove}>Quitar {marked.length === 1 ? 'este día' : `estos ${marked.length} días`}</button>
            </div>
          )}
          {end && working > 0 && (
            <div className="row">
              <label>Tipo<select value={form.kind} onChange={(e) => setForm({ ...form, kind: e.target.value })}>{Object.entries(KIND).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
              <label>Duración<select value={form.fraction} onChange={(e) => setForm({ ...form, fraction: Number(e.target.value) })}><option value={1}>Día completo</option><option value={0.5}>Medio día</option></select></label>
              <label className="grow">Descripción (opcional)<input value={form.name} maxLength={120} onChange={(e) => setForm({ ...form, name: e.target.value })} /></label>
              <button className="primary" disabled={busy}>{busy ? 'Guardando…' : 'Guardar'}</button>
            </div>
          )}
          {end && working === 0 && <p className="small muted">Solo has marcado fin de semana: no hay nada que dar de alta.</p>}
          <Alert>{error}</Alert>
        </form>
      )}
    </section>
  )
}
