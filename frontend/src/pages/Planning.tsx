import { Fragment, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api, type Settings, type Telework, type Week, type WeekProject } from '../api'
import { hm, iso, longDate, parse, shiftDays, shortDate } from '../format'
import { t } from '../i18n'
import { Alert, Badge, Bar, Dot, IssueHours, Modal, OtherHours, Page, useLoad } from '../ui'
import BalanceDialog from '../BalanceDialog'
import KpiDetail, { detailTitle } from '../KpiDetail'
import PlanningKpis, { type PlanningKpi } from '../PlanningKpis'
import { useSync } from '../SyncProvider'
import TeleworkCard from '../TeleworkCard'

function advice(p: WeekProject): string {
  const behind = p.debt > 0
  const gap = hm(Math.abs(p.debt))
  const state = behind ? t.advice.behind(gap) : t.advice.ahead(gap)
  switch (p.outlook) {
    case 'balanced': return t.advice.balanced
    case 'this_week': return `${state} ${t.advice.thisWeek}`
    case 'before_end': return `${state} ${t.advice.beforeEnd(hm(Math.abs(p.needed_per_week ?? 0)), behind, p.weeks_left ?? 0)}`
    case 'open': return `${state} ${t.advice.open(p.weeks_to_balance)}`
    default: return `${state} ${t.advice.unrecoverable(hm(Math.abs(p.residual ?? p.debt)), behind)}`
  }
}

export default function Planning() {
  const navigate = useNavigate()
  const [day, setDay] = useState(iso(new Date()))
  const [open, setOpen] = useState<number | null>(null)
  const [kpi, setKpi] = useState<PlanningKpi | null>(null)
  const sync = useSync()
  const { data, error, reload } = useLoad(() => api<Week>(`/planning/week?day=${day}`), [day, sync.version])
  const settings = useLoad(() => api<Settings>('/settings'), [])
  const telework = useLoad(() => api<Telework>('/telework'), [])
  const base = settings.data?.jira.base_url ?? ''

  const k = data?.kpis
  const todayRows = data?.projects.filter((p) => p.today > 0 || p.logged_today > 0) ?? []
  return (
    <Page
      title={t.planning.title}
      subtitle={data ? t.planning.week(shortDate(data.start), longDate(data.end)) : undefined}
      actions={<>
        <button onClick={() => setDay(shiftDays(day, -7))} aria-label={t.planning.previousWeek}>←</button>
        <button onClick={() => setDay(iso(new Date()))}>{t.planning.today}</button>
        <button onClick={() => setDay(shiftDays(day, 7))} aria-label={t.planning.nextWeek}>→</button>
        <button className="primary" onClick={() => void sync.start()} disabled={sync.status?.running}>{sync.status?.running ? t.planning.reading : t.planning.reload}</button>
      </>}
    >
      <Alert>{error}</Alert>
      {settings.data && !settings.data.jira.has_token && (
        <Alert kind="info">{t.planning.start}</Alert>
      )}
      {data && k && <>
        <p className="muted small">
          {data.last_sync ? t.planning.lastSync(new Date(data.last_sync.at).toLocaleString(t.locale)) : t.planning.neverSynced}
          {data.last_sync && !data.last_sync.ok && <span className="tone-over"> · {data.last_sync.message}</span>}
        </p>
        <PlanningKpis data={data} telework={data.is_current && telework.data?.available ? telework.data : undefined} onOpen={setKpi} />

        {data.is_current && (
          <section className="card">
            <h2>{t.planning.todayTitle(hm(k.today_capacity), hm(k.today_logged))}</h2>
            {todayRows.length === 0 && <p className="muted">{t.planning.noToday}</p>}
            <div className="today">
              {todayRows.map((p) => (
                <div key={p.id}>
                  <div className="today-head"><span className="today-name"><Dot color={p.color} /><strong>{p.name}</strong></span><span className="big">{hm(p.today)}</span></div>
                  <span className="today-track" aria-hidden="true"><span style={{ width: `${p.today > 0 ? Math.min(100, (p.logged_today / p.today) * 100) : 100}%`, background: p.color }} /></span>
                  <small className="muted">{t.planning.todayDetail(hm(p.logged_today), hm(Math.max(0, p.today - p.logged_today)))}</small>
                </div>
              ))}
            </div>
          </section>
        )}

        <section className="card">
          <h2>{t.planning.byProject}</h2>
          <div className="scroll">
            <table>
              <thead><tr><th>{t.common.project}</th><th>{t.planning.allocation}</th><th>{t.common.logged}</th><th className="wide">{t.common.realVsAssigned}</th><th>{t.planning.recommended}</th><th>{t.planning.pending}</th><th>{t.common.status}</th></tr></thead>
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
                        {open === p.id && <IssueHours issues={p.issues} base={base} empty={t.planning.noHours} />}
                      </td>
                    </tr>
                  </Fragment>
                ))}
                {data.projects.length === 0 && <tr><td colSpan={7} className="muted">{t.planning.noProjects}</td></tr>}
              </tbody>
            </table>
          </div>
        </section>

        <div className="grid2">
          <section className="card">
            <h2>{t.planning.days}</h2>
            {data.days.map((d) => (
              <div className="dayrow" key={d.date}>
                <span>{parse(d.date).toLocaleDateString(t.locale, { weekday: 'short', day: 'numeric' })}</span>
                <Bar logged={d.logged} target={d.capacity} status={d.logged > d.capacity ? 'over' : 'ok'} />
                <span>{hm(d.logged)} / {hm(d.capacity)}</span>
              </div>
            ))}
          </section>
          <section className="card">
            <h2>{t.common.outside}</h2>
            <OtherHours items={data.other} base={base} empty={t.planning.nothing} />
          </section>
        </div>
        {(kpi === 'week' || kpi === 'split' || kpi === 'allocation') && (
          <Modal title={detailTitle(kpi)} close={t.common.close} onClose={() => setKpi(null)}><KpiDetail kpi={kpi} data={data} base={base} /></Modal>
        )}
        {kpi === 'telework' && telework.data && (
          <Modal title={t.telework.cardTitle} close={t.common.close} onClose={() => setKpi(null)}
            extra={<button type="button" onClick={() => navigate('/teletrabajo')}>{t.telework.details}</button>}><TeleworkCard data={telework.data} /></Modal>
        )}
        {kpi === 'balance' && data.workday_balance && (
          <BalanceDialog data={data.workday_balance} onChange={reload} onClose={() => setKpi(null)} />
        )}
      </>}
    </Page>
  )
}
