import { useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api, type TeleworkRange as Range, type TeleworkBucket, type TeleworkSegment } from '../api'
import { hm, iso, longDate, parse } from '../format'
import { t } from '../i18n'
import PeriodNav, { periodRange, type PeriodMode } from '../PeriodNav'
import { Alert, Kpi, useLoad } from '../ui'
import { monthName } from './AttendanceMonth'

type Mode = PeriodMode | 'custom'
const MODES: Mode[] = ['week', 'month', 'quarter', 'year', 'custom']
const tone = { ok: 'ok', warn: 'under', over: 'over' } as const

function bucketLabel(b: TeleworkBucket, unit: Range['unit']): string {
  const d = parse(b.start)
  if (unit === 'day') return String(d.getDate())
  if (unit === 'week') return d.toLocaleDateString(t.locale, { day: 'numeric', month: 'short' })
  return d.toLocaleDateString(t.locale, { month: 'short' })
}

const bucketTitle = (b: TeleworkBucket) =>
  `${b.start === b.end ? longDate(b.start) : `${longDate(b.start)} – ${longDate(b.end)}`}: ${t.attendance.onsite} ${hm(b.onsite)} · ${t.attendance.telework} ${hm(b.telework)}`
  + (b.possible_telework ? ` · ${t.attendance.possible} ${hm(b.possible_telework)}` : '') + ` · ${b.percent_used} % (${t.telework.target} ${b.target} %)`

// Columnas apiladas por tramo: horas (altura según lo trabajado) o porcentaje (todas a la misma altura, con la línea del objetivo).
function Chart({ r, view }: { r: Range; view: 'hours' | 'percent' }) {
  const max = Math.max(...r.buckets.map((b) => b.worked), 1)
  return (
    <div className={`tchart unit-${r.unit}`} role="img" aria-label={t.telework.period.chartTitle[r.unit]}>
      {r.buckets.map((b) => {
        const total = view === 'percent' ? Math.max(b.worked, 1) : max
        const height = (minutes: number) => ({ height: `${(minutes / total) * 100}%` })
        return (
          <div key={b.start} className="tcol" title={bucketTitle(b)}>
            <div className="tbar">
              <span className="unknown" style={height(b.possible_telework)} />
              <span className="telework" style={height(b.telework)} />
              <span className="onsite" style={height(b.onsite)} />
              {view === 'percent' && b.worked > 0 && <i className="tmark" style={{ bottom: `${b.target}%` }} />}
            </div>
            <span className="tlabel">{bucketLabel(b, r.unit)}</span>
          </div>
        )
      })}
    </div>
  )
}

/** Objetivo por fases: cada tramo del periodo contra la fase que lo cubría, para entender de dónde sale el objetivo. */
export function Segments({ parts }: { parts: TeleworkSegment[] }) {
  const p = t.telework.period
  if (parts.length === 0) return null
  return (
    <div className="stack">
      <h3>{p.segmentsTitle}</h3>
      <p className="muted small">{p.segmentsHelp}</p>
      <div className="scroll">
        <table>
          <thead><tr><th>{p.segPhase}</th><th>{p.segPeriod}</th><th>{t.attendance.worked}</th><th>{p.segLimit}</th><th>{p.segUsed}</th><th>%</th></tr></thead>
          <tbody>
            {parts.map((g) => {
              const pct = g.worked ? Math.round((g.used / g.worked) * 1000) / 10 : 0
              return (
                <tr key={`${g.start}-${g.percent}`}>
                  <td><strong>{g.percent} %</strong>{g.default && <small className="muted"> · {p.byDefault}</small>}</td>
                  <td>{longDate(g.start)} – {longDate(g.end)}</td>
                  <td>{hm(g.worked)}</td><td>{hm(g.limit)}</td><td>{hm(g.used)}</td>
                  <td className={pct > g.percent ? 'tone-under' : 'tone-ok'}>{pct} %</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
    </div>
  )
}

export default function TeleworkRange() {
  const w = t.telework
  const p = w.period
  const [params, setParams] = useSearchParams()
  const [view, setView] = useState<'hours' | 'percent'>('hours')
  const today = new Date()
  const mode = (MODES.find((m) => m === params.get('periodo')) ?? 'month') as Mode
  const anchor = params.get('fecha') ? parse(params.get('fecha')!) : today
  const customFrom = params.get('desde') ?? iso(new Date(today.getFullYear(), today.getMonth(), 1))
  const customTo = params.get('hasta') ?? iso(today)
  const [from, to] = mode === 'custom' ? [parse(customFrom), parse(customTo)] : periodRange(mode, anchor)
  const start = iso(from)
  const end = iso(to)
  const invalid = to < from
  const set = (changes: Record<string, string | null>) => {
    const next = new URLSearchParams(params)
    for (const [key, value] of Object.entries(changes)) (value === null ? next.delete(key) : next.set(key, value))
    setParams(next)
  }
  const { data, error } = useLoad(async () => (invalid ? null : api<Range>(`/telework/range?start=${start}&end=${end}`)), [start, end])

  return (
    <section className="card stack">
      <h2>{p.title}</h2>
      <p className="muted small">{p.help}</p>
      <div className="range-controls">
        <div className="chips" role="tablist">
          {MODES.map((m) => (
            <button key={m} type="button" role="tab" aria-selected={m === mode} className={`chip${m === mode ? ' on' : ''}`}
              onClick={() => set({ periodo: m === 'month' ? null : m, fecha: null, ...(m === 'custom' ? { desde: customFrom, hasta: customTo } : { desde: null, hasta: null }) })}>{p.modes[m]}</button>
          ))}
        </div>
        {mode === 'custom' ? (
          <div className="row">
            <label>{p.from}<input type="date" value={customFrom} max={customTo} onChange={(e) => e.target.value && set({ desde: e.target.value })} /></label>
            <label>{p.to}<input type="date" value={customTo} min={customFrom} onChange={(e) => e.target.value && set({ hasta: e.target.value })} /></label>
          </div>
        ) : (
          <PeriodNav mode={mode} anchor={anchor} onChange={(d) => set({ fecha: d ? iso(d) : null })} />
        )}
      </div>
      {invalid && <Alert>{p.invalid}</Alert>}
      <Alert>{error}</Alert>
      {data && (
        <>
          {data.pending_days > 0 && <div className="alert warning" role="status">⚠ {w.pendingAlert(data.pending_days)} <Link to="/fichajes">{w.confirmNow}</Link></div>}
          {data.missing_months.length > 0 && <Alert kind="info">{w.missing(data.missing_months.map(monthName).join(', '))}</Alert>}
          {!data.available ? <Alert kind="info">{p.empty}</Alert> : (
            <>
              <div className="kpis kpis-5">
                <Kpi label={p.percent} tip={p.tips.percent} value={`${data.percent_used.toFixed(1)} %`} tone={tone[data.status]} hint={w.range(data.percent_confirmed.toFixed(1), data.percent_used.toFixed(1))} />
                <Kpi label={w.target} tip={data.varies ? p.tips.targetWeighted : p.tips.target} value={`${data.target} %`} hint={data.varies ? p.targetWeighted : p.targetHint} />
                <Kpi label={t.attendance.onsite} tip={p.tips.onsite} value={hm(data.onsite)} />
                <Kpi label={t.attendance.telework} tip={p.tips.telework} value={hm(data.telework + data.possible_telework)} hint={w.usedHint(hm(data.telework), hm(data.possible_telework))} />
                <Kpi label={t.attendance.worked} tip={p.tips.worked} value={hm(data.worked)} hint={p.daysHint(data.days, data.telework_days)} />
              </div>
              <div className="row between">
                <h3>{p.chartTitle[data.unit]}</h3>
                <div className="chips" role="tablist">
                  {(['hours', 'percent'] as const).map((v) => (
                    <button key={v} type="button" role="tab" aria-selected={v === view} className={`chip${v === view ? ' on' : ''}`} onClick={() => setView(v)}>{p.views[v]}</button>
                  ))}
                </div>
              </div>
              <Chart r={data} view={view} />
              <div className="split-legend">
                <span className="split-item"><i className="dot onsite" /> {t.attendance.onsite}</span>
                <span className="split-item"><i className="dot telework" /> {t.attendance.telework}</span>
                {data.possible_telework > 0 && <span className="split-item"><i className="dot unknown" /> {t.attendance.possible}</span>}
                {view === 'percent' && <span className="split-item"><i className="dash" /> {p.targetMark}</span>}
              </div>
              <Segments parts={data.segments} />
              <div className="scroll">
                <table>
                  <thead><tr><th>{p.slice}</th><th>{t.attendance.worked}</th><th>{t.attendance.onsite}</th><th>{t.attendance.telework}</th><th>{t.attendance.possible}</th><th>%</th></tr></thead>
                  <tbody>
                    {data.buckets.filter((b) => b.worked > 0).map((b) => (
                      <tr key={b.start}>
                        <td>{b.start === b.end ? longDate(b.start) : `${longDate(b.start)} – ${longDate(b.end)}`}</td>
                        <td>{hm(b.worked)}</td><td>{hm(b.onsite)}</td><td>{hm(b.telework)}</td><td>{b.possible_telework ? hm(b.possible_telework) : ''}</td>
                        <td className={b.percent_used > b.target ? 'tone-under' : ''} title={`${w.target} ${b.target} %`}>{b.percent_used} %</td>
                      </tr>
                    ))}
                  </tbody>
                  <tfoot>
                    <tr><th>{t.common.total}</th><th>{hm(data.worked)}</th><th>{hm(data.onsite)}</th><th>{hm(data.telework)}</th><th>{data.possible_telework ? hm(data.possible_telework) : ''}</th><th>{data.percent_used} %</th></tr>
                  </tfoot>
                </table>
              </div>
            </>
          )}
        </>
      )}
    </section>
  )
}
