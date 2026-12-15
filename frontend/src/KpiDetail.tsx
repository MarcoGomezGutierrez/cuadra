import type { Week } from './api'
import { hm, parse } from './format'
import { t } from './i18n'
import type { PlanningKpi } from './PlanningKpis'
import { Dot, OtherHours } from './ui'

export type DetailKpi = Extract<PlanningKpi, 'week' | 'split' | 'allocation'>

const signed = (minutes: number) => `${minutes > 0 ? '+' : ''}${hm(minutes)}`
const tone = (minutes: number) => (minutes < 0 ? 'tone-under' : 'tone-ok')
const dayName = (date: string) => parse(date).toLocaleDateString(t.locale, { weekday: 'long', day: 'numeric', month: 'short' })

export const detailTitle = (kpi: DetailKpi) => ({ week: t.planning.kpis.week, split: t.planning.kpis.split, allocation: t.planning.kpis.allocation })[kpi]

/** Explica de dónde sale la cifra de un KPI de la semana. Se muestra dentro de una ventana. */
export default function KpiDetail({ kpi, data, base }: { kpi: DetailKpi; data: Week; base: string }) {
  const d = t.kpiDetail
  const k = data.kpis

  if (kpi === 'allocation') {
    const rows = data.projects
    return (
      <div className="stack">
        <p className="muted">{d.allocationHelp}</p>
        <div className="scroll"><table>
          <thead><tr><th>{t.common.project}</th><th>{t.planning.allocation}</th><th>{t.common.logged}</th><th>{t.planning.recommended}</th><th>{d.shouldHave}</th><th>{d.balanceCol}</th></tr></thead>
          <tbody>
            {rows.map((p) => <tr key={p.id}>
              <td><Dot color={p.color} />{p.name}</td>
              <td>{hm(p.target)}</td><td>{hm(p.logged)}</td><td><strong>{hm(p.recommended)}</strong></td><td>{hm(p.logged + p.debt)}</td>
              <td className={p.debt > 0 ? 'tone-under' : 'tone-ok'}>{hm(Math.abs(p.debt))} {p.debt > 0 ? d.owed : d.excess}</td>
            </tr>)}
            {rows.length === 0 && <tr><td colSpan={6} className="muted">{t.planning.noProjects}</td></tr>}
          </tbody>
          <tfoot><tr><td>{t.common.total}</td><td /><td /><td>{hm(k.recommended)}</td><td /><td>{hm(Math.abs(k.balance))}</td></tr></tfoot>
        </table></div>
      </div>
    )
  }

  if (kpi === 'split') {
    return (
      <div className="stack">
        <p className="muted">{d.internalHelp}</p>
        <OtherHours items={data.other} base={base} empty={t.planning.nothing} />
      </div>
    )
  }

  const days = data.calendar
  const past = days.filter((x) => x.elapsed)
  const sum = (rows: typeof days, key: 'capacity' | 'logged') => rows.reduce((a, x) => a + x[key], 0)
  const net = sum(days, 'logged') - sum(days, 'capacity')
  const late = sum(past, 'logged') - sum(past, 'capacity')
  return (
    <div className="stack">
      <p className="muted">{d.weekHelp}</p>
      <div className="scroll"><table>
        <thead><tr><th>{d.day}</th><th>{d.workday}</th><th>{t.common.logged}</th><th>{d.difference}</th></tr></thead>
        <tbody>
          {days.map((x) => {
            const off = x.capacity === 0
            const diff = x.logged - x.capacity
            return <tr key={x.date} className={off ? 'off' : ''}>
              <td>{dayName(x.date)}{!x.elapsed && <small className="muted"> · {d.notYet}</small>}</td>
              <td>{off ? d.noWork : hm(x.capacity)}</td>
              <td>{hm(x.logged)}</td>
              <td className={tone(diff)}>{diff === 0 ? '—' : signed(diff)}</td>
            </tr>
          })}
        </tbody>
        <tfoot><tr><td>{t.common.total}</td><td>{hm(sum(days, 'capacity'))}</td><td>{hm(sum(days, 'logged'))}</td><td className={tone(net)}>{signed(net)}</td></tr></tfoot>
      </table></div>
      <p><strong>{late < 0 ? d.lateResult(hm(-late)) : d.lateNone}</strong> {d.toLogResult(hm(k.remaining))}</p>
    </div>
  )
}
