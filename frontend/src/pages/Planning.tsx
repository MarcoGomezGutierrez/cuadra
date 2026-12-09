import { Fragment, useState } from 'react'
import { api, type Settings, type Week, type WeekProject } from '../api'
import { hm, iso, longDate, parse, shiftDays, shortDate } from '../format'
import { t } from '../i18n'
import { Alert, Badge, Bar, Dot, issueUrl, Kpi, OtherHours, Page, useLoad } from '../ui'
import KpiDetail, { type KpiKey } from '../KpiDetail'
import WorkdayBalanceCard from '../WorkdayBalanceCard'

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
  const [day, setDay] = useState(iso(new Date()))
  const [open, setOpen] = useState<number | null>(null)
  const [kpi, setKpi] = useState<KpiKey | null>(null)
  const [syncing, setSyncing] = useState(false)
  const [message, setMessage] = useState<{ kind: 'error' | 'success'; text: string } | null>(null)
  const { data, error, reload } = useLoad(() => api<Week>(`/planning/week?day=${day}`), [day])
  const settings = useLoad(() => api<Settings>('/settings'), [])
  const base = settings.data?.jira.base_url ?? ''

  async function sync() {
    setSyncing(true)
    setMessage(null)
    try {
      const result = await api<{ message: string }>('/sync', 'POST')
      setMessage({ kind: 'success', text: result.message })
      await reload()
    } catch (e) {
      setMessage({ kind: 'error', text: (e as Error).message })
    } finally {
      setSyncing(false)
    }
  }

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
        <button className="primary" onClick={sync} disabled={syncing}>{syncing ? t.planning.reading : t.planning.reload}</button>
      </>}
    >
      <Alert>{error}</Alert>
      <Alert kind={message?.kind}>{message?.text}</Alert>
      {settings.data && !settings.data.jira.has_token && (
        <Alert kind="info">{t.planning.start}</Alert>
      )}
      {data && k && <>
        <p className="muted small">
          {data.last_sync ? t.planning.lastSync(new Date(data.last_sync.at).toLocaleString(t.locale)) : t.planning.neverSynced}
          {data.last_sync && !data.last_sync.ok && <span className="tone-over"> · {data.last_sync.message}</span>}
        </p>
        <section className="kpis">
          {([
            ['logged', t.planning.loggedHours, hm(k.logged), t.planning.ofWorkday(hm(k.capacity)), undefined],
            ['recommended', t.planning.recommendedProjects, hm(k.recommended), t.planning.thisWeek, undefined],
            ['toLog', t.planning.toLog, hm(k.remaining), t.planning.untilWeekEnd, undefined],
            ['late', t.planning.late, hm(k.missing_elapsed), t.planning.pastDays, k.missing_elapsed > 0 ? 'under' : 'ok'],
            ['internal', t.common.internal, hm(k.other), t.planning.outsideProjects, undefined],
            ['balance', t.planning.balance, hm(Math.abs(k.balance)), k.balance > 0 ? t.planning.missing : t.planning.extra, k.balance < 0 ? 'over' : 'ok'],
          ] as const).map(([key, label, value, hint, tone]) => (
            <Kpi key={key} label={label} value={value} hint={hint} tone={tone} open={kpi === key}
              onClick={() => setKpi(kpi === key ? null : key)} />
          ))}
        </section>
        {kpi && <KpiDetail kpi={kpi} data={data} />}

        {data.workday_balance && <WorkdayBalanceCard data={data.workday_balance} onChange={reload} />}

        {data.is_current && (
          <section className="card">
            <h2>{t.planning.todayTitle(hm(k.today_capacity), hm(k.today_logged))}</h2>
            {todayRows.length === 0 && <p className="muted">{t.planning.noToday}</p>}
            <div className="today">
              {todayRows.map((p) => (
                <div key={p.id}>
                  <Dot color={p.color} /><strong>{p.name}</strong>
                  <span className="big">{hm(p.today)}</span>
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
                        {open === p.id && <ul>
                          {p.issues.map((i) => <li key={i.key}><a href={issueUrl(base, i.key)} target="_blank" rel="noreferrer">{i.key}</a> {i.summary} · <strong>{hm(i.minutes)}</strong></li>)}
                          {p.issues.length === 0 && <li>{t.planning.noHours}</li>}
                        </ul>}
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
            <OtherHours items={data.other} empty={t.planning.nothing} />
          </section>
        </div>
      </>}
    </Page>
  )
}
