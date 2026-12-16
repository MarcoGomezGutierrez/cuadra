import type { Report, Status } from './api'
import { hm } from './format'
import { KpiCard, type Part, Split } from './KpiCard'
import { t } from './i18n'

const sum = <T,>(items: T[], pick: (item: T) => number) => items.reduce((a, i) => a + pick(i), 0)
const STATES: Status[] = ['over', 'ok', 'under', 'none']

/** Hecho frente a previsto: lo hecho hasta el tope, lo que falta en gris y, si se pasa, el exceso en rojo. */
const progressParts = (done: number, goal: number, doneLabel: string, missingLabel: string): Part[] => [
  { minutes: Math.min(done, goal), className: 'logged', label: doneLabel },
  { minutes: Math.max(0, goal - done), className: 'pending', label: missingLabel, optional: true },
  { minutes: Math.max(0, done - goal), className: 'excess', label: t.common.excess, optional: true },
]

/** Los indicadores de Informes: lo imputado frente a la jornada, el reparto, lo asignado y cómo va cada proyecto. */
export default function ReportKpis({ data }: { data: Report }) {
  const g = t.reports.kpis
  const internal = sum(data.other, (o) => o.minutes)
  const projects = Math.max(0, data.logged - internal)
  const assigned = sum(data.projects, (p) => p.target_to_date)
  const onProjects = sum(data.projects, (p) => p.logged)
  const pct = data.capacity ? Math.round((data.logged / data.capacity) * 100) : 0
  return (
    <section className="pk-grid pk-4">
      <KpiCard title={g.logged} tip={g.loggedTip} value={<>{hm(data.logged)} <small>{t.planning.ofWorkday(hm(data.capacity))} · {pct} %</small></>}
        visual={<Split parts={progressParts(data.logged, data.capacity, g.logged, g.toLog)} />} />
      <KpiCard title={g.split} tip={g.splitTip}
        value={<><span className="series project">{hm(projects)}</span> <small>|</small> <span className="series internal">{hm(internal)}</span></>}
        visual={<Split parts={[{ minutes: projects, className: 'project', label: g.projects }, { minutes: internal, className: 'internal', label: t.common.internal }]} />} />
      <KpiCard title={g.assigned} tip={g.assignedTip} value={<>{hm(onProjects)} <small>{g.ofAssigned(hm(assigned))}</small></>}
        tone={onProjects > assigned ? 'over' : undefined}
        visual={<Split parts={progressParts(onProjects, assigned, g.logged, g.missingToAssigned)} />} />
      <KpiCard title={g.states} tip={g.statesTip} value={<>{data.projects.length} <small>{g.projectsCount(data.projects.length)}</small></>}
        visual={data.projects.length === 0 ? undefined : <Split parts={STATES.map((s) => {
          const count = data.projects.filter((p) => p.status === s).length
          return { minutes: count, className: `st-${s}`, label: t.status[s], display: count, optional: true }
        })} />}
        sub={data.projects.length === 0 ? g.noProjects : undefined} />
    </section>
  )
}
