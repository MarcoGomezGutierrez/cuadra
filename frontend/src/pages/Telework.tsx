import { Link } from 'react-router-dom'
import { api, type Telework as State } from '../api'
import { hm, longDate } from '../format'
import { t } from '../i18n'
import { Alert, Bar, Kpi, Page, useLoad } from '../ui'
import { monthName } from './AttendanceMonth'
import TeleworkRange, { Segments } from './TeleworkRange'

const tone = { ok: 'ok', warn: 'under', over: 'over' } as const

export default function Telework() {
  const { data, error } = useLoad(() => api<State>('/telework'), [])
  const w = t.telework

  return (
    <Page title={w.title} subtitle={w.subtitle}>
      <Alert>{error}</Alert>
      {data && (
        <>
          {data.pending_days > 0 && <div className="alert warning" role="status">⚠ {w.pendingAlert(data.pending_days)} <Link to="/fichajes">{w.confirmNow}</Link></div>}
          {!data.available && <Alert kind="info">{w.noData}</Alert>}
          {data.missing_months.length > 0 && <Alert kind="info">{w.missing(data.missing_months.map(monthName).join(', '))}</Alert>}
          {data.available && (
            <>
              <section className="kpis">
                <Kpi label={w.percent} tip={w.tips.percent} value={`${data.percent_used.toFixed(1)} %`} tone={tone[data.status]}
                  hint={data.target_elapsed !== data.target ? w.againstAverage(data.target_elapsed) : w.range(data.percent_confirmed.toFixed(1), data.percent_used.toFixed(1))} />
                <Kpi label={w.target} tip={w.tips.target} value={`${data.target} %`} hint={w.window(data.window_months, longDate(data.window_start), longDate(data.window_end))} />
                <Kpi label={w.limit} tip={w.tips.limit} value={hm(data.limit)} hint={w.ofTotal(hm(data.total))} />
                <Kpi label={w.used} tip={w.tips.used} value={hm(data.used)} hint={w.usedHint(hm(data.telework), hm(data.possible_telework))} />
                <Kpi label={data.exceeded ? w.over : w.leftTitle} tip={w.tips.left} value={hm(Math.abs(data.left))} tone={data.exceeded ? 'over' : 'ok'}
                  hint={w.remaining(hm(data.remaining))} />
              </section>
              <section className="card stack">
                <h2>{w.barTitle}</h2>
                <Bar logged={data.used} target={data.limit} status={data.exceeded ? 'over' : data.status === 'ok' ? 'ok' : 'under'} />
                {data.far_below && <Alert kind="info">{w.farBelow}</Alert>}
                <p className="muted small">{w.possibleNote}</p>
                {data.segments.length > 1 && <Segments parts={data.segments} />}
              </section>
              <section className="card stack">
                <h2>{w.today}</h2>
                {data.today.minutes === 0 ? <p className="muted">{w.noWorkToday}</p>
                  : <p><span className="big">{w.todaySplit(hm(data.today.onsite), hm(data.today.telework))}</span></p>}
              </section>
              <TeleworkRange />
            </>
          )}

          <p className="muted small">{data.default_phase ? w.defaultPhase : w.configHint} <Link to="/configuracion/teletrabajo">{w.configure}</Link></p>
        </>
      )}
    </Page>
  )
}
