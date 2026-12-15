import type { Week } from './api'
import { hm, parse } from './format'
import { t } from './i18n'
import { Dot, OtherHours } from './ui'

export type KpiKey = 'logged' | 'recommended' | 'toLog' | 'late' | 'internal' | 'balance'

const signed = (minutes: number) => `${minutes > 0 ? '+' : ''}${hm(minutes)}`
const tone = (minutes: number) => (minutes < 0 ? 'tone-under' : 'tone-ok')
const dayName = (date: string) => parse(date).toLocaleDateString(t.locale, { weekday: 'long', day: 'numeric', month: 'short' })

/** Explica de dónde sale la cifra de un KPI de la semana. */
export default function KpiDetail({ kpi, data, base }: { kpi: KpiKey; data: Week; base: string }) {
  const d = t.kpiDetail
  const k = data.kpis

  if (kpi === 'recommended' || kpi === 'balance') {
    const rows = data.projects
    return (
      <section className="card kpi-detail">
        <h2>{kpi === 'recommended' ? t.planning.recommendedProjects : t.planning.balance}</h2>
        <p className="muted">{kpi === 'recommended' ? d.recommendedHelp : d.balanceHelp}</p>
        <div className="scroll"><table>
          <thead><tr><th>{t.common.project}</th>{kpi === 'recommended'
            ? <><th>{t.planning.allocation}</th><th>{t.common.logged}</th><th>{t.planning.recommended}</th></>
            : <><th>{d.shouldHave}</th><th>{t.common.logged}</th><th>{d.balanceCol}</th></>}</tr></thead>
          <tbody>
            {rows.map((p) => <tr key={p.id}>
              <td><Dot color={p.color} />{p.name}</td>
              {kpi === 'recommended'
                ? <><td>{hm(p.target)}</td><td>{hm(p.logged)}</td><td><strong>{hm(p.recommended)}</strong></td></>
                : <><td>{hm(p.logged + p.debt)}</td><td>{hm(p.logged)}</td><td className={p.debt > 0 ? 'tone-under' : 'tone-ok'}>{hm(Math.abs(p.debt))} {p.debt > 0 ? d.owed : d.excess}</td></>}
            </tr>)}
            {rows.length === 0 && <tr><td colSpan={4} className="muted">{t.planning.noProjects}</td></tr>}
          </tbody>
          <tfoot><tr><td>{t.common.total}</td><td /><td /><td>{kpi === 'recommended' ? hm(k.recommended) : hm(Math.abs(k.balance))}</td></tr></tfoot>
        </table></div>
      </section>
    )
  }

  if (kpi === 'internal') {
    return (
      <section className="card kpi-detail">
        <h2>{t.common.internal}</h2>
        <p className="muted">{d.internalHelp}</p>
        <OtherHours items={data.other} base={base} empty={t.planning.nothing} />
      </section>
    )
  }

  // Los demás se explican día a día.
  const days = data.calendar
  const shown = kpi === 'late' ? days.filter((x) => x.elapsed) : days
  const capacity = shown.reduce((a, x) => a + x.capacity, 0)
  const logged = shown.reduce((a, x) => a + x.logged, 0)
  const net = logged - capacity
  const title = kpi === 'late' ? t.planning.late : kpi === 'toLog' ? t.planning.toLog : t.planning.loggedHours
  const help = kpi === 'late' ? d.lateHelp : kpi === 'toLog' ? d.toLogHelp : d.loggedHelp
  const result = kpi === 'late'
    ? (net < 0 ? d.lateResult(hm(-net)) : d.lateNone)
    : kpi === 'toLog' ? d.toLogResult(hm(Math.max(0, -net))) : ''
  return (
    <section className="card kpi-detail">
      <h2>{title}</h2>
      <p className="muted">{help}</p>
      <div className="scroll"><table>
        <thead><tr><th>{d.day}</th><th>{d.workday}</th><th>{t.common.logged}</th><th>{d.difference}</th></tr></thead>
        <tbody>
          {shown.map((x) => {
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
        <tfoot><tr><td>{t.common.total}</td><td>{hm(capacity)}</td><td>{hm(logged)}</td><td className={tone(net)}>{signed(net)}</td></tr></tfoot>
      </table></div>
      {result && <p><strong>{result}</strong></p>}
    </section>
  )
}
