import type { Telework, Week } from './api'
import { signed } from './AdjustmentForm'
import { hm } from './format'
import { KpiCard, Progress, Split } from './KpiCard'
import { t } from './i18n'

export type PlanningKpi = 'week' | 'split' | 'allocation' | 'telework' | 'balance'

/** Los indicadores de Planificación, agrupados por lo que se compara. Cada uno abre su detalle en una ventana. */
export default function PlanningKpis({ data, telework, onOpen }: { data: Week; telework?: Telework; onOpen: (kpi: PlanningKpi) => void }) {
  const k = data.kpis
  const g = t.planning.kpis
  const projects = Math.max(0, k.logged - k.other)
  const balance = data.workday_balance
  const check = balance?.sesame
  const today = telework?.today
  const balanceHint = k.balance === 0 ? g.balanceEven : k.balance > 0 ? g.balanceMissing(hm(k.balance)) : g.balanceExtra(hm(-k.balance))
  return (
    <section className="pk-grid">
      <KpiCard title={g.week} tip={g.weekTip} onClick={() => onOpen('week')}
        value={<>{hm(k.logged)} <small>{t.planning.ofWorkday(hm(k.capacity))}</small></>}
        visual={<Split parts={[
          { minutes: Math.min(k.logged, k.capacity), className: 'logged', label: t.common.logged },
          { minutes: Math.max(0, k.capacity - k.logged), className: 'pending', label: g.toLog, optional: true },
          { minutes: Math.max(0, k.logged - k.capacity), className: 'excess', label: t.common.excess, optional: true },
        ]} extra={<span className={k.missing_elapsed > 0 ? 'tone-under' : ''}>{g.late} <b>{hm(k.missing_elapsed)}</b></span>} />} />
      <KpiCard title={g.split} tip={g.splitTip} onClick={() => onOpen('split')} value={hm(k.logged)}
        visual={<Split parts={[{ minutes: projects, className: 'project', label: g.projects }, { minutes: k.other, className: 'internal', label: t.common.internal }]} />} />
      <KpiCard title={g.allocation} tip={g.allocationTip} onClick={() => onOpen('allocation')}
        value={<>{hm(k.recommended)} <small>{g.recommendedWeek}</small></>} tone={undefined}
        sub={<span className={k.balance > 0 ? 'tone-under' : 'tone-ok'}>{balanceHint}</span>} />
      {today && (
        <KpiCard title={g.telework} tip={g.teleworkTip} onClick={() => onOpen('telework')}
          value={today.minutes === 0 ? '—' : <><span className="series onsite">{hm(today.onsite)}</span> <small>|</small> <span className="series telework">{hm(today.telework)}</span></>}
          visual={today.minutes === 0 ? undefined : <Split parts={[{ minutes: today.onsite, className: 'onsite', label: g.onsite }, { minutes: today.telework, className: 'telework', label: g.remote }]} />}
          sub={today.minutes === 0 ? g.teleworkOff
            : <span className={telework.exceeded ? 'tone-over' : telework.status === 'ok' ? 'tone-ok' : 'tone-under'}>{telework.exceeded ? g.teleworkOver(hm(-telework.left)) : g.teleworkLeft(hm(Math.max(0, telework.left)))}</span>} />
      )}
      {balance && (
        <KpiCard title={g.balance} tip={check ? g.balanceTipBoth : g.balanceTip} onClick={() => onOpen('balance')}
          value={<><span className="series jira">{signed(balance.balance)}</span>{check && <> <small>|</small> <span className="series sesame">{signed(check.balance)}</span></>}</>}
          visual={<>
            <Progress done={balance.logged} goal={balance.capacity} />
            <span className="pk-legend">
              <span><i className="dot jira" />{g.vsJornada}</span>
              {check && <span><i className="dot sesame" />{g.vsSesame}</span>}
            </span>
          </>}
          sub={check && <span className={check.mismatches.length ? 'tone-under' : 'tone-ok'}>{g.mismatches(check.mismatches.length)}</span>} />
      )}
    </section>
  )
}
