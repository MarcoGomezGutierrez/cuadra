import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type AttendanceDay, type AttendanceDetail, type AttendanceMonth, type CalendarData } from '../api'
import { hm, iso, parse } from '../format'
import { t } from '../i18n'
import PeriodNav from '../PeriodNav'
import { Alert, Page, useLoad } from '../ui'
import { isLinked, isWeekend, KINDS, LinkedIcon, providerName } from './YearCalendar'

type DayOff = CalendarData['days_off'][number]
type Period = CalendarData['periods'][number]

const longDay = (day: string) => {
  const text = parse(day).toLocaleDateString(t.locale, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })
  return text.charAt(0).toUpperCase() + text.slice(1)
}
const reducedPeriod = (day: string, periods: Period[]) => periods.find((p) => p.start_date <= day && day <= p.end_date)

/** Lo que dice el PDF de ese día: se lee del mes cargado (el validado, y si no el borrador). */
function useSesameDay(day: string | null, months: AttendanceMonth[]) {
  const [state, setState] = useState<{ status: 'idle' | 'loading' | 'none' | 'ready'; row?: AttendanceDay; draft?: boolean }>({ status: 'idle' })
  const month = day ? day.slice(0, 7) : null
  const found = month ? months.filter((m) => m.month === month).sort((a, b) => (a.status === 'validated' ? -1 : 1) - (b.status === 'validated' ? -1 : 1))[0] : undefined
  useEffect(() => {
    if (!day) return setState({ status: 'idle' })
    if (!found) return setState({ status: 'none' })
    let current = true
    setState({ status: 'loading' })
    api<AttendanceDetail>(`/attendance/months/${found.id}`)
      .then((detail) => current && setState({ status: 'ready', row: detail.day_rows.find((r) => r.day === day), draft: found.status === 'draft' }))
      .catch(() => current && setState({ status: 'none' }))
    return () => { current = false }
  }, [day, found?.id]) // eslint-disable-line react-hooks/exhaustive-deps
  return state
}

function SesameDay({ day, months }: { day: string; months: AttendanceMonth[] }) {
  const v = t.calendarView
  const sesame = useSesameDay(day, months)
  if (sesame.status === 'loading') return <p className="muted small">{t.common.loading}</p>
  if (sesame.status === 'none') return <p className="muted small">{v.noPdf} <Link to="/fichajes">{v.goAttendance}</Link></p>
  const row = sesame.row
  if (!row) return <p className="muted small">{v.noRow}</p>
  return (
    <div className="stack tight">
      {sesame.draft && <p className="muted small">{v.draft}</p>}
      {row.kind !== 'none' ? <p><span className={`badge kind-${row.kind}`}>{t.attendance.kinds[row.kind]}</span></p> : (
        <>
          <dl className="facts">
            <div><dt>{v.worked}</dt><dd>{row.open ? t.attendance.open : hm(row.worked)}</dd></div>
            <div><dt>{v.theoretical}</dt><dd>{hm(row.theoretical)}</dd></div>
            {row.first_in && <div><dt>{v.clock}</dt><dd>{row.first_in} – {row.last_out ?? '…'}</dd></div>}
          </dl>
          {row.segments.length > 0 && (
            <ul className="day-segments">
              {row.segments.map((s) => <li key={s.id}><span>{s.start ?? '…'} – {s.end ?? '…'}</span><span className="muted">{s.label || t.attendance.worked}</span><strong>{hm(s.minutes)}</strong></li>)}
            </ul>
          )}
        </>
      )}
    </div>
  )
}

function DayPanel({ day, off, periods, months }: { day: string; off: DayOff | undefined; periods: Period[]; months: AttendanceMonth[] }) {
  const v = t.calendarView
  const period = !isWeekend(day) && !off ? reducedPeriod(day, periods) : undefined
  const linked = off && isLinked(off.origin)
  return (
    <aside className="card stack day-panel" aria-live="polite">
      <h2>{longDay(day)}</h2>
      <section className="stack tight">
        <h3>{v.calendarSection}</h3>
        {off ? (
          <p><span className="kind-line"><i className={`swatch ${off.kind}${off.fraction < 1 ? ' half' : ''}`} />{t.calendar.kinds[off.kind]}{off.fraction < 1 ? ` ${t.calendar.half}` : ''}</span></p>
        ) : <p className="muted">{isWeekend(day) ? v.weekend : v.workday}</p>}
        {period && <p className="small"><i className="reduced-dot" />{v.reducedDay(period.name, hm(period.minutes_per_day))}</p>}
        <div>
          <h4>{v.notes}</h4>
          <p className={off?.name ? '' : 'muted'}>{off?.name || v.noNotes}</p>
        </div>
        {linked && <p className="small"><LinkedIcon legend />{t.calendar.linked(providerName(off.origin))}</p>}
      </section>
      <section className="stack tight">
        <h3>{v.sesameSection}</h3>
        <SesameDay day={day} months={months} />
      </section>
    </aside>
  )
}

export default function CalendarView() {
  const v = t.calendarView
  const today = iso(new Date())
  const [anchor, setAnchor] = useState(new Date())
  const year = anchor.getFullYear()
  const [selected, setSelected] = useState<string | null>(null)
  const calendar = useLoad(() => api<CalendarData>('/calendar'), [])
  const months = useLoad(() => api<AttendanceMonth[]>('/attendance/months'), [])
  const days = calendar.data?.days_off ?? []
  const periods = (calendar.data?.periods ?? []).filter((p) => p.start_date <= `${year}-12-31` && p.end_date >= `${year}-01-01`)
  const byDay = new Map(days.map((d) => [d.day, d]))
  const total = (kind: string) => days.filter((d) => d.kind === kind && d.day.startsWith(String(year))).reduce((a, d) => a + d.fraction, 0)

  function cell(day: string, number: number) {
    const off = byDay.get(day)
    const linked = off && isLinked(off.origin)
    const reduced = !off && !isWeekend(day) && reducedPeriod(day, periods) !== undefined
    const classes = ['cal-day', isWeekend(day) && 'weekend', off && `off ${off.kind}`, off && off.fraction < 1 && 'half', reduced && 'reduced', day === selected && 'selected', day === today && 'today-mark', linked && 'linked']
    const label = parse(day).toLocaleDateString(t.locale, { day: 'numeric', month: 'long', year: 'numeric' }) + (off ? ` · ${t.calendar.kinds[off.kind]}${off.name ? ` · ${off.name}` : ''}` : '')
    return (
      <button type="button" key={day} className={classes.filter(Boolean).join(' ')} title={label} aria-label={label} aria-pressed={day === selected} onClick={() => setSelected(day === selected ? null : day)}>
        {number}
        {linked && <LinkedIcon />}
      </button>
    )
  }

  return (
    <Page title={v.title} subtitle={v.subtitle} actions={<Link className="button-link" to="/configuracion/dias">{v.configure}</Link>}>
      <Alert>{calendar.error}</Alert>
      <div className="calendar-layout">
        <section className="card stack">
          <div className="between">
            <h2>{t.calendar.title(year)}</h2>
            <PeriodNav mode="year" anchor={anchor} onChange={(d) => setAnchor(d ?? new Date())} />
          </div>
          <div className="legend">
            {KINDS.map((kind) => <span key={kind}><i className={`swatch ${kind}`} />{t.calendar.kinds[kind]}: <strong>{t.calendar.days(total(kind))}</strong></span>)}
            <span><i className="swatch vacation half" />{t.calendar.halfDay}</span>
            {days.some((d) => isLinked(d.origin)) && <span><LinkedIcon legend />{t.calendar.linkedLegend}</span>}
            {periods.length > 0 && <span><i className="reduced-dot" />{v.reducedLegend}</span>}
          </div>
          {periods.length > 0 && (
            <ul className="periods muted small">
              {periods.map((p) => <li key={p.id}><strong>{p.name}</strong> · {parse(p.start_date).toLocaleDateString(t.locale, { day: 'numeric', month: 'short' })} – {parse(p.end_date).toLocaleDateString(t.locale, { day: 'numeric', month: 'short' })} · {hm(p.minutes_per_day)}</li>)}
            </ul>
          )}
          <div className="year big">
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
        </section>
        {selected ? <DayPanel day={selected} off={byDay.get(selected)} periods={calendar.data?.periods ?? []} months={months.data ?? []} /> : <aside className="card day-panel empty"><p className="muted">{v.pickDay}</p></aside>}
      </div>
    </Page>
  )
}
