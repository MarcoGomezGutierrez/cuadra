import { Fragment, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Settings, type Week, type WeekProject } from '../api'
import { hm, iso, longDate, parse, shiftDays, shortDate } from '../format'
import { Alert, Badge, Bar, Dot, issueUrl, Kpi, Page, useLoad } from '../ui'

function advice(p: WeekProject): string {
  const behind = p.debt > 0
  const gap = hm(Math.abs(p.debt))
  const state = behind ? `Faltan ${gap} acumuladas.` : `Sobran ${gap} acumuladas.`
  const verb = behind ? 'de más' : 'de menos'
  switch (p.outlook) {
    case 'balanced': return 'Al día.'
    case 'this_week': return `${state} Se iguala esta semana con las horas recomendadas.`
    case 'before_end': return `${state} Para llegar igualado al final: unas ${hm(Math.abs(p.needed_per_week ?? 0))} ${verb} por semana (quedan ${p.weeks_left} semanas).`
    case 'open': return `${state} Sin fecha de fin: se compensa semana a semana${p.weeks_to_balance ? ` (unas ${p.weeks_to_balance} semanas al ritmo máximo)` : ''}.`
    default: return `${state} No se llega a igualar: con el ajuste máximo quedarían ${hm(Math.abs(p.residual ?? p.debt))} ${behind ? 'sin cubrir' : 'de exceso'}.`
  }
}

export default function Planning() {
  const [day, setDay] = useState(iso(new Date()))
  const [open, setOpen] = useState<number | null>(null)
  const [syncing, setSyncing] = useState(false)
  const [message, setMessage] = useState<{ kind: 'error' | 'success'; text: string } | null>(null)
  const { data, error, reload } = useLoad(() => api<Week>(`/planning/week?day=${day}`), [day])
  const settings = useLoad(() => api<Settings>('/settings'), [])
  const base = settings.data?.jira.base_url ?? ''

  async function sync() {
    setSyncing(true)
    setMessage(null)
    try {
      const result = await api<{ message: string }>('/sync', 'POST')
      setMessage({ kind: 'success', text: result.message })
      await reload()
    } catch (e) {
      setMessage({ kind: 'error', text: (e as Error).message })
    } finally {
      setSyncing(false)
    }
  }

  const k = data?.kpis
  const todayRows = data?.projects.filter((p) => p.today > 0 || p.logged_today > 0) ?? []
  return (
    <Page
      title="Planificación"
      subtitle={data ? `Semana del ${shortDate(data.start)} al ${longDate(data.end)}` : undefined}
      actions={<>
        <button onClick={() => setDay(shiftDays(day, -7))} aria-label="Semana anterior">←</button>
        <button onClick={() => setDay(iso(new Date()))}>Hoy</button>
        <button onClick={() => setDay(shiftDays(day, 7))} aria-label="Semana siguiente">→</button>
        <button className="primary" onClick={sync} disabled={syncing}>{syncing ? 'Leyendo Jira…' : '⟳ Recargar desde Jira'}</button>
      </>}
    >
      <Alert>{error}</Alert>
      <Alert kind={message?.kind}>{message?.text}</Alert>
      {settings.data && !settings.data.jira.has_token && (
        <Alert kind="info">Para empezar, <Link to="/configuracion">conecta Jira</Link> y <Link to="/proyectos">crea tus proyectos</Link>. El <Link to="/tutorial">tutorial</Link> lo explica paso a paso.</Alert>
      )}
      {data && k && <>
        <p className="muted small">
          {data.last_sync ? `Última lectura de Jira: ${new Date(data.last_sync.at).toLocaleString('es-ES')}` : 'Todavía no se han leído horas de Jira.'}
          {data.last_sync && !data.last_sync.ok && <span className="tone-over"> · {data.last_sync.message}</span>}
        </p>
        <section className="kpis">
          <Kpi label="Horas imputadas" value={hm(k.logged)} hint={`de ${hm(k.capacity)} de jornada`} />
          <Kpi label="Recomendadas a proyectos" value={hm(k.recommended)} hint="para esta semana" />
          <Kpi label="Por imputar" value={hm(k.remaining)} hint="hasta completar la semana" />
          <Kpi label="Atrasado sin imputar" value={hm(k.missing_elapsed)} hint="días ya pasados" tone={k.missing_elapsed > 0 ? 'under' : 'ok'} />
          <Kpi label="Interno / sin asignación" value={hm(k.other)} hint="fuera de tus proyectos activos" />
          <Kpi label="Balance acumulado" value={hm(Math.abs(k.balance))} hint={k.balance > 0 ? 'te faltan en proyectos' : 'imputadas de más'} tone={k.balance < 0 ? 'over' : 'ok'} />
        </section>

        {data.is_current && (
          <section className="card">
            <h2>Hoy · jornada {hm(k.today_capacity)} · imputado {hm(k.today_logged)}</h2>
            {todayRows.length === 0 && <p className="muted">No hay horas recomendadas para hoy.</p>}
            <div className="today">
              {todayRows.map((p) => (
                <div key={p.id}>
                  <Dot color={p.color} /><strong>{p.name}</strong>
                  <span className="big">{hm(p.today)}</span>
                  <small className="muted">hoy llevas {hm(p.logged_today)} · quedan {hm(Math.max(0, p.today - p.logged_today))}</small>
                </div>
              ))}
            </div>
          </section>
        )}

        <section className="card">
          <h2>Semana por proyecto</h2>
          <div className="scroll">
            <table>
              <thead><tr><th>Proyecto</th><th>Asignación</th><th>Imputado</th><th className="wide">Real vs. asignado</th><th>Recomendado</th><th>Pendiente</th><th>Estado</th></tr></thead>
              <tbody>
                {data.projects.map((p) => (
                  <Fragment key={p.id}>
                    <tr className="clickable" onClick={() => setOpen(open === p.id ? null : p.id)}>
                      <td><Dot color={p.color} />{p.name}</td>
                      <td>{p.percent}% · {hm(p.target)}</td>
                      <td>{hm(p.logged)}</td>
                      <td><Bar logged={p.logged} target={p.target} status={p.status} /></td>
                      <td><strong>{hm(p.recommended)}</strong></td>
                      <td>{hm(p.remaining)}</td>
                      <td><Badge status={p.status} /></td>
                    </tr>
                    <tr className="detail">
                      <td colSpan={7}>
                        <span className="muted">{advice(p)}</span>
                        {open === p.id && <ul>
                          {p.issues.map((i) => <li key={i.key}><a href={issueUrl(base, i.key)} target="_blank" rel="noreferrer">{i.key}</a> {i.summary} · <strong>{hm(i.minutes)}</strong></li>)}
                          {p.issues.length === 0 && <li>Sin horas esta semana.</li>}
                        </ul>}
                      </td>
                    </tr>
                  </Fragment>
                ))}
                {data.projects.length === 0 && <tr><td colSpan={7} className="muted">No hay proyectos con asignación esta semana.</td></tr>}
              </tbody>
            </table>
          </div>
        </section>

        <div className="grid2">
          <section className="card">
            <h2>Días</h2>
            {data.days.map((d) => (
              <div className="dayrow" key={d.date}>
                <span>{parse(d.date).toLocaleDateString('es-ES', { weekday: 'short', day: 'numeric' })}</span>
                <Bar logged={d.logged} target={d.capacity} status={d.logged > d.capacity ? 'over' : 'ok'} />
                <span>{hm(d.logged)} / {hm(d.capacity)}</span>
              </div>
            ))}
          </section>
          <section className="card">
            <h2>Interno / fuera de asignación</h2>
            {data.other.length === 0 && <p className="muted">Nada esta semana.</p>}
            {data.other.map((o) => <div className="between" key={o.key}><span>{o.name || o.key}</span><strong>{hm(o.minutes)}</strong></div>)}
          </section>
        </div>
      </>}
    </Page>
  )
}
