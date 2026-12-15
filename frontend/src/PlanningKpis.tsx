import type { ReactNode } from 'react'
import type { Telework, Week } from './api'
import { signed } from './AdjustmentForm'
import { hm } from './format'
import { t } from './i18n'

export type PlanningKpi = 'week' | 'split' | 'allocation' | 'telework' | 'balance'

type Part = { minutes: number; className: string; label: string }

type CardProps = { title: string; tip: string; value: ReactNode; tone?: 'ok' | 'under' | 'over'; sub?: ReactNode; visual?: ReactNode; onClick: () => void }

/** KPI en tarjeta pulsable: título con ayuda (tooltip), cifra principal, una visual y una línea de detalle. */
function KpiCard({ title, tip, value, tone, sub, visual, onClick }: CardProps) {
  return (
    <button type="button" className="card pk" onClick={onClick}>
      <span className="pk-head">
        <span className="pk-title">{title}</span>
        <span className="pk-info" tabIndex={0} role="img" aria-label={t.planning.kpis.info}>ⓘ<span className="pk-tip" role="tooltip">{tip}</span></span>
      </span>
      <strong className={`pk-value${tone ? ` tone-${tone}` : ''}`}>{value}</strong>
      {visual}
      <span className="pk-sub">{sub}</span>
    </button>
  )
}

/** Barra partida en dos o más partes con su leyenda; el ancho de cada parte es su peso sobre el total. */
function Split({ parts }: { parts: Part[] }) {
  const total = parts.reduce((a, p) => a + p.minutes, 0)
  return (
    <>
      <span className="pk-split" aria-hidden="true">
        {parts.map((p) => p.minutes > 0 && <span key={p.label} className={p.className} style={{ width: `${(p.minutes / total) * 100}%` }} />)}
      </span>
      <span className="pk-legend">
        {parts.map((p) => <span key={p.label}><i className={`dot ${p.className}`} />{p.label} <b>{hm(p.minutes)}</b></span>)}
      </span>
    </>
  )
}

/** Barra de avance: lo hecho frente a lo previsto (sin pasar del 100 %). */
function Progress({ done, goal }: { done: number; goal: number }) {
  return <span className="pk-progress" aria-hidden="true"><span style={{ width: `${goal > 0 ? Math.min(100, (done / goal) * 100) : 0}%` }} /></span>
}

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
        visual={<Progress done={k.logged} goal={k.capacity} />}
        sub={<><span>{g.toLog} <b>{hm(k.remaining)}</b></span><span className={k.missing_elapsed > 0 ? 'tone-under' : ''}>{g.late} <b>{hm(k.missing_elapsed)}</b></span></>} />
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
          visual={<Progress done={balance.logged} goal={balance.capacity} />}
          sub={<>
            <span><i className="dot jira" />{g.vsJornada}</span>
            {check && <span><i className="dot sesame" />{g.vsSesame}</span>}
            {check && <span className={check.mismatches.length ? 'tone-under' : 'tone-ok'}>{g.mismatches(check.mismatches.length)}</span>}
          </>} />
      )}
    </section>
  )
}
