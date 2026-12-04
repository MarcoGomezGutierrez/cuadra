import { useState } from 'react'
import { api, type Report } from '../api'
import { hm, iso, longDate, parse, shiftDays, shortDate } from '../format'
import { t } from '../i18n'
import { Alert, Badge, Bar, Dot, Kpi, Page, useLoad } from '../ui'

type Mode = 'week' | 'month' | 'quarter' | 'custom'
type Preset = Exclude<Mode, 'custom'>

/** Máximo que admite el informe del servidor. */
const MAX_DAYS = 400

function range(mode: Preset, offset: number): [string, string] {
  const now = new Date()
  if (mode === 'week') {
    const monday = shiftDays(iso(now), -((now.getDay() + 6) % 7) + offset * 7)
    return [monday, shiftDays(monday, 6)]
  }
  const size = mode === 'month' ? 1 : 3
  const first = mode === 'month' ? now.getMonth() : Math.floor(now.getMonth() / 3) * 3
  const month = first + offset * size
  return [iso(new Date(now.getFullYear(), month, 1, 12)), iso(new Date(now.getFullYear(), month + size, 0, 12))]
}

export default function Reports() {
  const [mode, setMode] = useState<Mode>('month')
  const [offset, setOffset] = useState(0)
  const [custom, setCustom] = useState<[string, string]>(() => range('month', 0))
  const [start, end] = mode === 'custom' ? custom : range(mode, offset)
  const days = (parse(end).getTime() - parse(start).getTime()) / 86_400_000
  const invalid = !start || !end ? t.reports.pickDates
    : days < 0 ? t.reports.endBeforeStart
    : days > MAX_DAYS ? t.reports.tooLong(MAX_DAYS) : ''
  const report = useLoad(
    () => invalid ? Promise.resolve(null) : api<Report>(`/planning/report?start=${start}&end=${end}`), [start, end])
  const data = invalid ? null : report.data
  const label = invalid ? ''
    : mode === 'custom' ? `${longDate(start)} – ${longDate(end)}`
    : mode === 'month'
    ? parse(start).toLocaleDateString(t.locale, { month: 'long', year: 'numeric' })
    : mode === 'quarter' ? `${t.reports.quarterShort}${Math.floor(parse(start).getMonth() / 3) + 1} ${parse(start).getFullYear()}` : `${shortDate(start)} – ${longDate(end)}`
  const top = Math.max(1, ...(data?.weeks.map((w) => Math.max(w.logged, w.capacity)) ?? []))
  return (
    <Page title={t.reports.title} subtitle={label} actions={<>
      {(['week', 'month', 'quarter'] as Mode[]).map((m) => (
        <button key={m} className={mode === m ? 'primary' : ''} onClick={() => { setMode(m); setOffset(0) }}>
          {t.reports[m]}
        </button>
      ))}
      {/* El rango parte del periodo que se está viendo. */}
      <button className={mode === 'custom' ? 'primary' : ''} onClick={() => { setCustom([start, end]); setMode('custom') }}>
        {t.reports.custom}
      </button>
      {mode === 'custom' ? <>
        <label className="inline">{t.reports.from}
          <input type="date" value={start} max={end} onChange={(e) => setCustom([e.target.value, end])} />
        </label>
        <label className="inline">{t.reports.to}
          <input type="date" value={end} min={start} onChange={(e) => setCustom([start, e.target.value])} />
        </label>
      </> : <>
        <button onClick={() => setOffset(offset - 1)} aria-label={t.common.previous}>←</button>
        <button onClick={() => setOffset(offset + 1)} aria-label={t.common.next}>→</button>
      </>}
    </>}>
      <Alert>{invalid || report.error}</Alert>
      {data && <>
        <section className="kpis">
          <Kpi label={t.reports.capacity} value={hm(data.capacity)} />
          <Kpi label={t.common.logged} value={hm(data.logged)} hint={data.capacity ? t.reports.ofWorkday(Math.round((data.logged / data.capacity) * 100)) : undefined} />
          <Kpi label={t.common.internal} value={hm(data.other.reduce((a, o) => a + o.minutes, 0))} />
        </section>
        <section className="card scroll">
          <h2>{t.reports.byProject}</h2>
          <table>
            <thead><tr><th>{t.common.project}</th><th>{t.common.assigned}</th><th>{t.reports.assignedToDate}</th><th>{t.common.logged}</th><th className="wide">{t.common.realVsAssigned}</th><th>{t.reports.margin}</th><th>{t.common.status}</th></tr></thead>
            <tbody>
              {data.projects.map((p) => (
                <tr key={p.id}>
                  <td><Dot color={p.color} />{p.name}{!p.active && <small className="muted"> {t.common.finished}</small>}</td>
                  <td>{hm(p.target)}</td><td>{hm(p.target_to_date)}</td><td>{hm(p.logged)}</td>
                  <td><Bar logged={p.logged} target={p.target} status={p.status} /></td>
                  <td className={`tone-${p.logged > p.target ? 'over' : 'ok'}`}>{hm(p.target - p.logged)}</td>
                  <td><Badge status={p.status} /></td>
                </tr>
              ))}
              {data.projects.length === 0 && <tr><td colSpan={7} className="muted">{t.reports.noData}</td></tr>}
            </tbody>
          </table>
        </section>
        <div className="grid2">
          <section className="card">
            <h2>{t.reports.byWeek}</h2>
            <div className="columns">
              {data.weeks.map((w) => (
                <div key={w.start} title={t.reports.weekTooltip(hm(w.logged), hm(w.capacity), hm(w.assigned))}>
                  <div className="column"><i style={{ height: `${(w.capacity / top) * 100}%` }} /><b style={{ height: `${(w.logged / top) * 100}%` }} /></div>
                  <small>{shortDate(w.start)}</small>
                </div>
              ))}
            </div>
            <small className="muted">{t.reports.legend}</small>
          </section>
          <section className="card">
            <h2>{t.common.outside}</h2>
            {data.other.length === 0 && <p className="muted">{t.reports.nothing}</p>}
            {data.other.map((o) => <div className="between" key={o.key}><span>{o.name || o.key}</span><strong>{hm(o.minutes)}</strong></div>)}
          </section>
        </div>
      </>}
    </Page>
  )
}
