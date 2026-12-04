import { useState } from 'react'
import { api, type Project } from '../api'
import { Alert, Dot, Page, useLoad } from '../ui'
import { iso } from '../format'
import { t } from '../i18n'

function percentIn(p: Project, first: string, last: string): number[] {
  return p.phases.filter((f) => f.start_date <= last && (!f.end_date || f.end_date >= first)).map((f) => f.percent)
}

export default function Allocations() {
  const [year, setYear] = useState(new Date().getFullYear())
  const { data, error } = useLoad(() => api<Project[]>('/projects'), [])
  const months = Array.from({ length: 12 }, (_, m) => {
    const first = iso(new Date(year, m, 1, 12))
    const last = iso(new Date(year, m + 1, 0, 12))
    return { first, last, label: new Date(year, m, 1).toLocaleDateString(t.locale, { month: 'short' }) }
  })
  // Total del mes: el mayor total simultáneo, mirando los días en que empieza alguna fase.
  const totals = months.map(({ first, last }) => {
    const cuts = [first, ...(data ?? []).flatMap((p) => p.phases.map((f) => f.start_date)).filter((d) => d > first && d <= last)]
    return Math.max(...cuts.map((d) => (data ?? []).reduce((sum, p) => sum + percentIn(p, d, d).reduce((a, b) => a + b, 0), 0)))
  })
  return (
    <Page title={t.allocations.title} subtitle={t.allocations.subtitle} actions={<>
      <button onClick={() => setYear(year - 1)}>←</button><strong className="year-label">{year}</strong><button onClick={() => setYear(year + 1)}>→</button>
    </>}>
      <Alert>{error}</Alert>
      <section className="card scroll">
        <table className="matrix">
          <thead><tr><th>{t.common.project}</th>{months.map((m) => <th key={m.first}>{m.label}</th>)}</tr></thead>
          <tbody>
            {data?.filter((p) => months.some((m) => percentIn(p, m.first, m.last).length)).map((p) => (
              <tr key={p.id}>
                <td><Dot color={p.color} />{p.name}</td>
                {months.map((m) => {
                  const values = percentIn(p, m.first, m.last)
                  return <td key={m.first}>{values.length > 0 && <span className="chip" style={{ background: p.color }}>{values.join('→')}%</span>}</td>
                })}
              </tr>
            ))}
            <tr><td><strong>{t.common.total}</strong></td>{totals.map((t, i) => <td key={i}><strong className={t > 100 ? 'tone-over' : ''}>{t}%</strong></td>)}</tr>
          </tbody>
        </table>
      </section>
      {totals.some((t) => t > 100) && <Alert>{t.allocations.over}</Alert>}
      <p className="muted small">{t.allocations.rest}</p>
    </Page>
  )
}
