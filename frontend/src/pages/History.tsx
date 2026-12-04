import { useState } from 'react'
import { api, type History, type Project } from '../api'
import { hm, longDate, parse } from '../format'
import { t } from '../i18n'
import { Alert, Bar, Dot, Page, useLoad } from '../ui'

function Detail({ id }: { id: number }) {
  const { data, error } = useLoad(() => api<History>(`/projects/${id}/history`), [id])
  if (!data) return <Alert>{error}</Alert>
  return (
    <>
      <section className="card scroll">
        <h2><Dot color={data.color} />{data.name} · {t.history.totalLogged(hm(data.total_logged))}</h2>
        <table>
          <thead><tr><th>{t.history.phase}</th><th>%</th><th>{t.common.assigned}</th><th>{t.common.logged}</th><th className="wide">{t.common.realVsAssigned}</th></tr></thead>
          <tbody>
            {data.phases.map((f) => (
              <tr key={f.start}>
                <td>{longDate(f.start)} – {f.end ? longDate(f.end) : t.history.open}</td><td>{f.percent}%</td><td>{hm(f.target)}</td><td>{hm(f.logged)}</td>
                <td><Bar logged={f.logged} target={f.target} status={f.logged > f.target ? 'over' : 'ok'} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </section>
      <section className="card scroll">
        <h2>{t.history.byMonth}</h2>
        <table>
          <thead><tr><th>{t.history.month}</th><th>{t.common.assigned}</th><th>{t.common.logged}</th><th className="wide">{t.common.realVsAssigned}</th></tr></thead>
          <tbody>
            {data.months.map((m) => (
              <tr key={m.month}>
                <td>{parse(`${m.month}-01`).toLocaleDateString(t.locale, { month: 'long', year: 'numeric' })}</td>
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
    <Page title={t.history.title} subtitle={t.history.subtitle}>
      <Alert>{error}</Alert>
      {data && finished.length === 0 && <p className="muted">{t.history.none}</p>}
      <div className="cards">
        {finished.map((p) => (
          <article className="card stack" key={p.id}>
            <h2><Dot color={p.color} />{p.name}</h2>
            <div className="row">
              <button className={selected === p.id ? 'primary' : ''} onClick={() => setSelected(p.id!)}>{t.history.view}</button>
              <button onClick={() => reactivate(p)}>{t.history.reactivate}</button>
            </div>
          </article>
        ))}
      </div>
      {selected && <Detail id={selected} />}
    </Page>
  )
}
