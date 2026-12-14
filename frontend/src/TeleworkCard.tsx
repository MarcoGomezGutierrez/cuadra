import { Link } from 'react-router-dom'
import { type Telework } from './api'
import { hm } from './format'
import { t } from './i18n'

/** Recomendación de hoy: cuántas horas de la jornada en casa y cuántas presenciales, sin pasar del límite. */
export default function TeleworkCard({ data }: { data: Telework }) {
  const w = t.telework
  const today = data.today
  return (
    <section className="card stack">
      <div className="between">
        <h2>{w.cardTitle}</h2>
        <Link to="/teletrabajo">{w.details}</Link>
      </div>
      {today.minutes === 0
        ? <p className="muted">{w.noWorkToday}</p>
        : <p><span className="big">{w.todaySplit(hm(today.onsite), hm(today.telework))}</span></p>}
      <p className={`small ${data.exceeded ? 'tone-over' : data.status === 'ok' ? 'tone-ok' : 'tone-under'}`}>
        {data.exceeded ? w.exceeded(hm(-data.left)) : today.margin ? w.margin : w.left(hm(Math.max(0, data.left)))}
      </p>
      {data.pending_days > 0 && <p className="small tone-under">⚠ {w.pendingAlert(data.pending_days)} <Link to="/fichajes">{w.confirmNow}</Link></p>}
      <p className="muted small">{w.cardState(data.percent_used.toFixed(0), data.target.toFixed(0))}</p>
    </section>
  )
}
