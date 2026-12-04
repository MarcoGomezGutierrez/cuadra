import { useState } from 'react'
import { api, type Report } from '../api'
import { hm, iso, longDate, parse, shiftDays, shortDate } from '../format'
import { Alert, Badge, Bar, Dot, Kpi, Page, useLoad } from '../ui'

type Mode = 'week' | 'month' | 'quarter'

function range(mode: Mode, offset: number): [string, string] {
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
  const [start, end] = range(mode, offset)
  const { data, error } = useLoad(() => api<Report>(`/planning/report?start=${start}&end=${end}`), [start, end])
  const label = mode === 'month'
    ? parse(start).toLocaleDateString('es-ES', { month: 'long', year: 'numeric' })
    : mode === 'quarter' ? `T${Math.floor(parse(start).getMonth() / 3) + 1} ${parse(start).getFullYear()}` : `${shortDate(start)} – ${longDate(end)}`
  const top = Math.max(1, ...(data?.weeks.map((w) => Math.max(w.logged, w.capacity)) ?? []))
  return (
    <Page title="Informes" subtitle={label} actions={<>
      {(['week', 'month', 'quarter'] as Mode[]).map((m) => (
        <button key={m} className={mode === m ? 'primary' : ''} onClick={() => { setMode(m); setOffset(0) }}>
          {{ week: 'Semana', month: 'Mes', quarter: 'Trimestre' }[m]}
        </button>
      ))}
      <button onClick={() => setOffset(offset - 1)} aria-label="Anterior">←</button>
      <button onClick={() => setOffset(offset + 1)} aria-label="Siguiente">→</button>
    </>}>
      <Alert>{error}</Alert>
      {data && <>
        <section className="kpis">
          <Kpi label="Jornada del periodo" value={hm(data.capacity)} />
          <Kpi label="Imputado" value={hm(data.logged)} hint={data.capacity ? `${Math.round((data.logged / data.capacity) * 100)}% de la jornada` : undefined} />
          <Kpi label="Interno / sin asignación" value={hm(data.other.reduce((a, o) => a + o.minutes, 0))} />
        </section>
        <section className="card scroll">
          <h2>Por proyecto</h2>
          <table>
            <thead><tr><th>Proyecto</th><th>Asignado</th><th>Asignado hasta ayer</th><th>Imputado</th><th className="wide">Real vs. asignado</th><th>Margen</th><th>Estado</th></tr></thead>
            <tbody>
              {data.projects.map((p) => (
                <tr key={p.id}>
                  <td><Dot color={p.color} />{p.name}{!p.active && <small className="muted"> (finalizado)</small>}</td>
                  <td>{hm(p.target)}</td><td>{hm(p.target_to_date)}</td><td>{hm(p.logged)}</td>
                  <td><Bar logged={p.logged} target={p.target} status={p.status} /></td>
                  <td className={`tone-${p.logged > p.target ? 'over' : 'ok'}`}>{hm(p.target - p.logged)}</td>
                  <td><Badge status={p.status} /></td>
                </tr>
              ))}
              {data.projects.length === 0 && <tr><td colSpan={7} className="muted">Sin datos en este periodo.</td></tr>}
            </tbody>
          </table>
        </section>
        <div className="grid2">
          <section className="card">
            <h2>Imputado por semana</h2>
            <div className="columns">
              {data.weeks.map((w) => (
                <div key={w.start} title={`Imputado ${hm(w.logged)} · jornada ${hm(w.capacity)} · asignado ${hm(w.assigned)}`}>
                  <div className="column"><i style={{ height: `${(w.capacity / top) * 100}%` }} /><b style={{ height: `${(w.logged / top) * 100}%` }} /></div>
                  <small>{shortDate(w.start)}</small>
                </div>
              ))}
            </div>
            <small className="muted">Barra de color: imputado. Fondo: jornada.</small>
          </section>
          <section className="card">
            <h2>Interno / fuera de asignación</h2>
            {data.other.length === 0 && <p className="muted">Nada en este periodo.</p>}
            {data.other.map((o) => <div className="between" key={o.key}><span>{o.name || o.key}</span><strong>{hm(o.minutes)}</strong></div>)}
          </section>
        </div>
      </>}
    </Page>
  )
}
