import { Link } from 'react-router-dom'
import { type Telework } from './api'
import { hm, longDate } from './format'
import { t } from './i18n'
import { Bar } from './ui'

const share = (part: number, total: number) => (total > 0 ? Math.round((part / total) * 100) : 0)

/** Recomendación de hoy: cuántas horas de la jornada en casa y cuántas presenciales, y cómo va la ventana de teletrabajo. */
export default function TeleworkCard({ data }: { data: Telework }) {
  const w = t.telework
  const c = w.cardDetail
  const today = data.today
  const state = data.exceeded ? 'over' : data.status === 'ok' ? 'ok' : 'under'
  return (
    <div className="stack">
      {today.minutes === 0 ? <p className="muted">{w.noWorkToday}</p> : (
        <>
          <h3>{c.today}</h3>
          <div className="tw-hero">
            <div className="tw-stat onsite">
              <span>{t.planning.kpis.onsite}</span>
              <strong>{hm(today.onsite)}</strong>
              <small>{c.ofDay(share(today.onsite, today.minutes))}</small>
            </div>
            <div className="tw-stat telework">
              <span>{t.planning.kpis.remote}</span>
              <strong>{hm(today.telework)}</strong>
              <small>{c.ofDay(share(today.telework, today.minutes))}</small>
            </div>
          </div>
          <span className="pk-split tw-split" aria-hidden="true">
            <span className="onsite" style={{ width: `${share(today.onsite, today.minutes)}%` }} />
            <span className="telework" style={{ width: `${share(today.telework, today.minutes)}%` }} />
          </span>
          <p className={`tone-${state}`}>
            {data.exceeded ? w.exceeded(hm(-data.left)) : today.margin ? w.margin : w.left(hm(Math.max(0, data.left)))}
          </p>
        </>
      )}

      <h3>{c.windowProgress}</h3>
      <p className="muted small">{w.window(data.window_months, longDate(data.window_start), longDate(data.window_end))}</p>
      <Bar logged={data.used} target={data.limit} status={state} />
      <dl className="tw-facts">
        <div><dt>{w.percent}</dt><dd className={`tone-${state}`}>{data.percent_used.toFixed(1)} %</dd><small>{w.range(data.percent_confirmed.toFixed(1), data.percent_used.toFixed(1))}</small></div>
        <div><dt>{w.target}</dt><dd>{data.target} %</dd><small>{data.percent_used > data.target ? `+${(data.percent_used - data.target).toFixed(1)} %` : `${(data.percent_used - data.target).toFixed(1)} %`}</small></div>
        <div><dt>{w.used}</dt><dd>{hm(data.used)}</dd><small>{w.usedHint(hm(data.telework), hm(data.possible_telework))}</small></div>
        <div><dt>{w.limit}</dt><dd>{hm(data.limit)}</dd><small>{w.ofTotal(hm(data.total))}</small></div>
        <div><dt>{data.exceeded ? w.over : w.leftTitle}</dt><dd className={data.exceeded ? 'tone-over' : 'tone-ok'}>{hm(Math.abs(data.left))}</dd><small>{w.remaining(hm(data.remaining))}</small></div>
      </dl>
      {data.far_below && <p className="small tone-under">{w.farBelow}</p>}
      {data.pending_days > 0 && <p className="small tone-under">⚠ {w.pendingAlert(data.pending_days)} <Link to="/fichajes">{w.confirmNow}</Link></p>}
      <p><Link to="/teletrabajo">{w.details}</Link></p>
    </div>
  )
}
