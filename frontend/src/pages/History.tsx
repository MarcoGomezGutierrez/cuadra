import { useState } from 'react'
import { api, type History, type Project } from '../api'
import { hm, longDate, parse } from '../format'
import { Alert, Bar, Dot, Page, useLoad } from '../ui'

function Detail({ id }: { id: number }) {
  const { data, error } = useLoad(() => api<History>(`/projects/${id}/history`), [id])
  if (!data) return <Alert>{error}</Alert>
  return (
    <>
      <section className="card scroll">
        <h2><Dot color={data.color} />{data.name} · {hm(data.total_logged)} imputadas</h2>
        <table>
          <thead><tr><th>Fase</th><th>%</th><th>Asignado</th><th>Imputado</th><th className="wide">Real vs. asignado</th></tr></thead>
          <tbody>
            {data.phases.map((f) => (
              <tr key={f.start}>
                <td>{longDate(f.start)} – {f.end ? longDate(f.end) : 'abierta'}</td><td>{f.percent}%</td><td>{hm(f.target)}</td><td>{hm(f.logged)}</td>
                <td><Bar logged={f.logged} target={f.target} status={f.logged > f.target ? 'over' : 'ok'} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <section className="card scroll">
        <h2>Por mes</h2>
        <table>
          <thead><tr><th>Mes</th><th>Asignado</th><th>Imputado</th><th className="wide">Real vs. asignado</th></tr></thead>
          <tbody>
            {data.months.map((m) => (
              <tr key={m.month}>
                <td>{parse(`${m.month}-01`).toLocaleDateString('es-ES', { month: 'long', year: 'numeric' })}</td>
                <td>{hm(m.target)}</td><td>{hm(m.logged)}</td>
                <td><Bar logged={m.logged} target={m.target} status={m.logged > m.target ? 'over' : 'ok'} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
    </>
  )
}

export default function HistoryPage() {
  const { data, error, reload } = useLoad(() => api<Project[]>('/projects'), [])
  const [selected, setSelected] = useState<number | null>(null)
  const finished = data?.filter((p) => !p.active) ?? []

  async function reactivate(p: Project) {
    await api(`/projects/${p.id}`, 'PUT', { ...p, active: true })
    setSelected(null)
    await reload()
  }
  return (
    <Page title="Histórico" subtitle="Proyectos finalizados">
      <Alert>{error}</Alert>
      {data && finished.length === 0 && <p className="muted">No hay proyectos finalizados.</p>}
      <div className="cards">
        {finished.map((p) => (
          <article className="card stack" key={p.id}>
            <h2><Dot color={p.color} />{p.name}</h2>
            <div className="row">
              <button className={selected === p.id ? 'primary' : ''} onClick={() => setSelected(p.id!)}>Ver histórico</button>
              <button onClick={() => reactivate(p)}>Reactivar</button>
            </div>
          </article>
        ))}
      </div>
      {selected && <Detail id={selected} />}
    </Page>
  )
}
