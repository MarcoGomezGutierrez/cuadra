import { type FormEvent, useEffect, useRef, useState } from 'react'
import { Navigate, useBlocker, useNavigate, useParams } from 'react-router-dom'
import { api, type CalendarData, type Settings, type UpdateCheck, type UpdateStatus } from '../api'
import { clock, longDate, toMinutes } from '../format'
import { LANGUAGES, type Language, language, setLanguage, t } from '../i18n'
import { applyTheme } from '../theme'
import { Alert, ConfirmDialog, Dismissible, Page, useLoad } from '../ui'
import { Offer, OfferHeader, useInstaller } from '../UpdateDialog'
import { useUpdate } from '../UpdateProvider'
import TeleworkTab from './TeleworkConfig'
import TransferTab from './TransferConfig'
import YearCalendar from './YearCalendar'

type Notify = (kind: 'error' | 'success', text: string) => void
type Props = { settings: Settings; onChange: (s: Settings) => void; notify: Notify; onDirty?: (dirty: boolean) => void }

async function attempt(notify: Notify, action: () => Promise<string | void>) {
  try {
    notify('success', (await action()) || t.common.saved)
  } catch (e) {
    notify('error', (e as Error).message)
  }
}

function JiraTab({ settings, onChange, notify }: Props) {
  const [form, setForm] = useState({ base_url: settings.jira.base_url, email: settings.jira.email, token: '' })
  const [busy, setBusy] = useState(false)
  async function save(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    await attempt(notify, async () => {
      const next = await api<Settings>('/settings/jira', 'PUT', form)
      onChange(next)
      setForm({ ...form, token: '' })
      return t.config.jira.connected(next.jira.account_name)
    })
    setBusy(false)
  }
  return (
    <form className="card stack" onSubmit={save}>
      <h2>{t.config.jira.title}</h2>
      <p className="muted">{t.config.jira.help}</p>
      <label>{t.config.jira.url}<input value={form.base_url} onChange={(e) => setForm({ ...form, base_url: e.target.value })} required /></label>
      <label>{t.config.jira.email}<input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required /></label>
      <label>{t.config.jira.token}<input type="password" value={form.token} onChange={(e) => setForm({ ...form, token: e.target.value })} placeholder={settings.jira.has_token ? t.config.jira.keep : ''} autoComplete="off" /></label>
      <p className="small"><a href="https://id.atlassian.com/manage-profile/security/api-tokens" target="_blank" rel="noreferrer">{t.config.jira.create}</a> {t.config.jira.createHelp}</p>
      <button className="primary" disabled={busy}>{busy ? t.config.jira.testing : t.config.jira.test}</button>
    </form>
  )
}

function WorkdayTab({ settings, onChange, notify }: Props) {
  const [week, setWeek] = useState(settings.workday.week_template.map(clock))
  const calendar = useLoad(() => api<CalendarData>('/calendar'), [])
  const [period, setPeriod] = useState({ name: '', start_date: '', end_date: '', hours: '7:00' })
  const minutes = week.map(toMinutes)
  const total = minutes.reduce<number>((a, m) => a + (m ?? 0), 0)

  async function saveWeek(e: FormEvent) {
    e.preventDefault()
    await attempt(notify, async () => {
      if (minutes.includes(null)) throw new Error(t.config.workday.format)
      onChange(await api<Settings>('/settings/workday', 'PUT', { week_template: minutes }))
    })
  }
  async function addPeriod(e: FormEvent) {
    e.preventDefault()
    await attempt(notify, async () => {
      const per_day = toMinutes(period.hours)
      if (per_day === null) throw new Error(t.config.workday.invalid)
      calendar.setData(await api<CalendarData>('/calendar/periods', 'POST', { name: period.name, start_date: period.start_date, end_date: period.end_date, minutes_per_day: per_day }))
      setPeriod({ ...period, name: '', start_date: '', end_date: '' })
    })
  }
  return (
    <>
      <form className="card stack" onSubmit={saveWeek}>
        <h2>{t.config.workday.title(clock(total))}</h2>
        <div className="row">
          {t.config.workday.weekdays.map((day, i) => (
            <label key={day}>{day}<input className="short" value={week[i]} onChange={(e) => setWeek(week.map((v, j) => (i === j ? e.target.value : v)))} /></label>
          ))}
        </div>
        <button className="primary">{t.config.workday.save}</button>
      </form>
      <section className="card stack">
        <h2>{t.config.workday.specialTitle}</h2>
        <p className="muted">{t.config.workday.specialHelp}</p>
        {calendar.data?.periods.map((p) => (
          <div className="between" key={p.id}>
            <span><strong>{p.name}</strong> · {longDate(p.start_date)} – {longDate(p.end_date)} · {t.config.workday.perDay(clock(p.minutes_per_day))}</span>
            <button onClick={() => attempt(notify, async () => calendar.setData(await api<CalendarData>(`/calendar/periods/${p.id}`, 'DELETE')))}>{t.common.remove}</button>
          </div>
        ))}
        <form className="row" onSubmit={addPeriod}>
          <label>{t.config.workday.name}<input value={period.name} placeholder={t.config.workday.namePlaceholder} onChange={(e) => setPeriod({ ...period, name: e.target.value })} required /></label>
          <label>{t.common.from}<input type="date" value={period.start_date} onChange={(e) => setPeriod({ ...period, start_date: e.target.value })} required /></label>
          <label>{t.common.to}<input type="date" value={period.end_date} onChange={(e) => setPeriod({ ...period, end_date: e.target.value })} required /></label>
          <label>{t.config.workday.hoursPerDay}<input className="short" value={period.hours} onChange={(e) => setPeriod({ ...period, hours: e.target.value })} required /></label>
          <button className="primary">{t.common.add}</button>
        </form>
      </section>
    </>
  )
}

function DaysOffTab({ settings, onChange, notify }: Props) {
  const calendar = useLoad(() => api<CalendarData>('/calendar'), [])
  const [url, setUrl] = useState('')
  const [content, setContent] = useState('')
  const [keywords, setKeywords] = useState(settings.calendar.keywords.join(', '))

  async function importCalendar(e: FormEvent) {
    e.preventDefault()
    await attempt(notify, async () => {
      const result = await api<CalendarData>('/calendar/import', 'POST', { url, content, keywords: keywords.split(',').map((k) => k.trim()).filter(Boolean) })
      calendar.setData(result)
      onChange(await api<Settings>('/settings'))
      return t.config.days.imported(result.imported ?? 0)
    })
  }
  return (
    <>
      <Alert>{calendar.error}</Alert>
      <YearCalendar days={calendar.data?.days_off ?? []} onChange={calendar.setData} />
      <form className="card stack" onSubmit={importCalendar}>
        <h2>{t.config.days.importTitle}</h2>
        <p className="muted">{t.config.days.importHelp}</p>
        {t.config.days.guide}
        <p className="muted small">{t.config.days.replaces}</p>
        <label>{t.config.days.link}<input value={url} onChange={(e) => setUrl(e.target.value)} placeholder={settings.calendar.has_url ? t.config.days.keepLink : 'https://outlook.office365.com/owa/calendar/…/calendar.ics'} /></label>
        <label>{t.config.days.file}<input type="file" accept=".ics,text/calendar" onChange={async (e) => setContent((await e.target.files?.[0]?.text()) ?? '')} /></label>
        <label>{t.config.days.keywords}<input value={keywords} onChange={(e) => setKeywords(e.target.value)} required /></label>
        <button className="primary">{t.config.days.import}</button>
      </form>
    </>
  )
}

function PlanningTab(props: Props) {
  return <><RecommendationsForm {...props} /><SesameCheckForm {...props} /></>
}

function RecommendationsForm({ settings, onChange, notify }: Props) {
  const [form, setForm] = useState(settings.planning)
  const field = (key: keyof Settings['planning'], label: string, help: string, max: number) => (
    <label>{label}<input type="number" min={0} max={max} value={form[key]} onChange={(e) => setForm({ ...form, [key]: Number(e.target.value) })} /><small className="muted">{help}</small></label>
  )
  return (
    <form className="card stack" onSubmit={(e) => { e.preventDefault(); void attempt(notify, async () => onChange(await api<Settings>('/settings/planning', 'PUT', form))) }}>
      <h2>{t.config.planning.title}</h2>
      {field('max_shift_pct', t.config.planning.shift, t.config.planning.shiftHelp, 100)}
      {field('max_extra_minutes', t.config.planning.overtime, t.config.planning.overtimeHelp, 1200)}
      {field('under_pct', t.config.planning.under, t.config.planning.underHelp, 100)}
      <button className="primary">{t.common.save}</button>
    </form>
  )
}

function SesameCheckForm({ settings, onChange, notify }: Props) {
  const c = t.config.sesameCheck
  const [form, setForm] = useState(settings.sesame_check)
  return (
    <form className="card stack" onSubmit={(e) => { e.preventDefault(); void attempt(notify, async () => onChange(await api<Settings>('/settings/sesame-check', 'PUT', form))) }}>
      <h2>{c.title}</h2>
      <label>{c.threshold}
        <input type="number" min={0} max={240} value={form.threshold_minutes} onChange={(e) => setForm({ ...form, threshold_minutes: Number(e.target.value) })} />
        <small className="muted">{c.thresholdHelp}</small>
      </label>
      <label>{c.clockwork}
        <input type="url" placeholder="https://" value={form.clockwork_url} onChange={(e) => setForm({ ...form, clockwork_url: e.target.value })} />
        <small className="muted">{c.clockworkHelp}</small>
      </label>
      <button className="primary">{t.common.save}</button>
    </form>
  )
}

function PreferencesTab({ settings, onChange, notify, onDirty }: Props) {
  const [form, setForm] = useState({ ...settings.preferences, language })
  // Vista previa en vivo: el tema se aplica mientras se edita, pero solo lo guardado es definitivo.
  useEffect(() => applyTheme(form), [form])
  const saved = useRef(settings.preferences)
  saved.current = settings.preferences
  const s = settings.preferences
  const dirty = form.theme !== s.theme || form.accent !== s.accent || form.sidebar !== s.sidebar || form.language !== language
  useEffect(() => onDirty?.(dirty), [dirty, onDirty])
  // Al salir de la pestaña se vuelve siempre a lo guardado (si se guardó, es lo nuevo).
  useEffect(() => () => { onDirty?.(false); applyTheme(saved.current) }, [onDirty])
  // Si se cambia desde el menú lateral, este desplegable lo refleja y no lo revierte al guardar.
  useEffect(() => setForm((f) => ({ ...f, language })), [language])
  return (
    <form className="card stack" onSubmit={(e) => { e.preventDefault(); void attempt(notify, async () => {
      onChange(await api<Settings>('/settings/preferences', 'PUT', form))
      setLanguage(form.language)
      return t.common.saved
    }) }}>
      <h2>{t.config.preferences.title}</h2>
      <label>{t.common.language}<select value={form.language} onChange={(e) => setForm({ ...form, language: e.target.value as Language })}>{LANGUAGES.map(([code, name]) => <option key={code} value={code}>{name}</option>)}</select></label>
      <label>{t.config.preferences.theme}<select value={form.theme} onChange={(e) => setForm({ ...form, theme: e.target.value as 'light' | 'dark' })}><option value="light">{t.config.preferences.light}</option><option value="dark">{t.config.preferences.dark}</option></select></label>
      <label>{t.config.preferences.accent}<input type="color" value={form.accent} onChange={(e) => setForm({ ...form, accent: e.target.value })} /></label>
      <label>{t.config.preferences.sidebar}<input type="color" value={form.sidebar} onChange={(e) => setForm({ ...form, sidebar: e.target.value })} /></label>
      <button className="primary">{t.common.save}</button>
    </form>
  )
}

function SecurityTab({ notify }: Props) {
  const [form, setForm] = useState({ current: '', new: '' })
  return (
    <form className="card stack" onSubmit={(e) => { e.preventDefault(); void attempt(notify, async () => { await api('/auth/password', 'POST', form); setForm({ current: '', new: '' }); return t.config.security.changed }) }}>
      <h2>{t.config.security.title}</h2>
      <label>{t.config.security.current}<input type="password" value={form.current} onChange={(e) => setForm({ ...form, current: e.target.value })} required /></label>
      <label>{t.config.security.new}<input type="password" minLength={8} value={form.new} onChange={(e) => setForm({ ...form, new: e.target.value })} required /></label>
      <button className="primary">{t.config.security.change}</button>
    </form>
  )
}

function UpdatesTab({ notify }: Props) {
  const status = useLoad(() => api<UpdateStatus>('/update'), [])
  const [result, setResult] = useState<UpdateCheck | null>(null)
  const [checking, setChecking] = useState(false)
  const { offer, setOffer } = useUpdate()
  const info = status.data
  const installer = useInstaller(result?.state === 'available' ? result.version : null, info?.installed ?? null)

  async function check() {
    setChecking(true)
    setResult(null)
    try {
      const found = await api<UpdateCheck>('/update/check', 'POST', { manual: true })
      setResult(found)
      setOffer(found.state === 'available' ? found : null) // el indicador del menú sigue lo que se acaba de comprobar
      if (found.state === 'up_to_date') notify('success', t.update.tab.upToDate) // resultado de una acción: aviso pasajero, no un cuadro fijo
    } catch (e) {
      notify('error', (e as Error).message)
    }
    setChecking(false)
  }
  // Si el menú ya avisa de una versión, se traen sus novedades al entrar aquí.
  const wanted = offer !== null && info?.configured && !info.development && result === null
  useEffect(() => { if (wanted) void check() }, [wanted]) // eslint-disable-line react-hooks/exhaustive-deps
  async function toggle(value: boolean) {
    await attempt(notify, async () => { await api('/settings/updates', 'PUT', { check_on_start: value }); status.reload() })
  }
  if (!info) return <Alert>{status.error}</Alert>
  const channel = info.development ? 'dev' : info.channel
  const blocked = info.development ? t.update.tab.development : !info.configured ? t.update.tab.notConfigured : '' // por qué no se puede buscar
  return (
    <div className="stack">
      <section className="card update-hero">
        <img src="/favicon.svg" alt="" />
        <div className="update-hero-text">
          <span className="muted small">{t.update.tab.installedLabel}</span>
          <div className="update-version">
            {info.installed ?? '—'}
            <span className={`badge channel-${channel}`}>{t.update.tab.channel[channel]}</span>
          </div>
          {info.development && <p className="muted small">{t.update.tab.development}</p>}
        </div>
        {/* El texto va en el contenedor: un botón desactivado no siempre enseña su propio tooltip */}
        <span title={blocked}>
          <button type="button" className={`primary${blocked ? ' blocked' : ''}`} disabled={checking || !!blocked} onClick={() => void check()}>
            {checking ? t.update.tab.checking : t.update.tab.check}
          </button>
        </span>
      </section>
      {!info.development && !info.configured && <Alert kind="info">{t.update.tab.notConfigured}</Alert>}
      {info.last_result && !info.last_result.ok && <Alert>{t.update.tab.lastFailed(info.last_result.detail)}</Alert>}
      {result?.state === 'available' && (
        <section className="card stack update-offer">
          <OfferHeader />
          <Offer check={result} />
          <div className="row between">
            <span className="muted small">{t.update.backupNote}</span>
            <button type="button" className="primary" onClick={() => void installer.start()}>{t.update.install}</button>
          </div>
        </section>
      )}
      {!info.development && (
        <section className="card stack">
          <label className="setting-row">
            <span className="text">
              <strong>{t.update.tab.checkOnStart}</strong>
              <span className="muted small">{t.update.tab.checkOnStartHelp}</span>
            </span>
            <input type="checkbox" className="switch" checked={info.check_on_start} onChange={(e) => void toggle(e.target.checked)} />
          </label>
          {info.dismissed_version && <p className="small muted">{t.update.tab.dismissed(info.dismissed_version)}</p>}
        </section>
      )}
      {installer.overlay}
    </div>
  )
}

const TABS = { jira: JiraTab, workday: WorkdayTab, days: DaysOffTab, planning: PlanningTab, telework: TeleworkTab, preferences: PreferencesTab, updates: UpdatesTab, transfer: TransferTab, security: SecurityTab } as const

/** Cada pestaña tiene su dirección (/configuracion/jira…): se puede enlazar y sobrevive a recargar la página. */
const SLUGS = { jira: 'jira', workday: 'jornada', days: 'dias', planning: 'planificacion', telework: 'teletrabajo', preferences: 'preferencias', updates: 'actualizaciones', transfer: 'transferencia', security: 'seguridad' } as const
const tabOf = (slug?: string) => (Object.keys(SLUGS) as (keyof typeof TABS)[]).find((key) => SLUGS[key] === slug)

export default function Config() {
  const { tab: slug } = useParams()
  const navigate = useNavigate()
  const tab = tabOf(slug) ?? 'jira'
  const { data, error, setData } = useLoad(() => api<Settings>('/settings'), [])
  const [message, setMessage] = useState<{ id: number; kind: 'error' | 'success'; text: string } | null>(null)
  const Current = TABS[tab]
  const [dirty, setDirty] = useState(false)
  const [wantedTab, setWantedTab] = useState<keyof typeof TABS | null>(null)
  // Navegar a otra pantalla con cambios sin guardar pide confirmación.
  // Cambiar de pestaña tiene su propio aviso: el bloqueo solo salta al salir de Configuración.
  const blocker = useBlocker(({ nextLocation }) => dirty && !nextLocation.pathname.startsWith('/configuracion'))
  useEffect(() => {
    if (!dirty) return
    const warn = (e: BeforeUnloadEvent) => e.preventDefault()
    window.addEventListener('beforeunload', warn)
    return () => window.removeEventListener('beforeunload', warn)
  }, [dirty])
  const go = (key: keyof typeof TABS) => { setDirty(false); setMessage(null); navigate(`/configuracion/${SLUGS[key]}`) }
  const asking = blocker.state === 'blocked' || wantedTab !== null
  if (slug && !tabOf(slug)) return <Navigate to="/configuracion" replace />
  return (
    <Page title={t.config.title}>
      <div className="tabs">
        {(Object.keys(TABS) as (keyof typeof TABS)[]).map((key) => <button key={key} className={tab === key ? 'primary' : ''} onClick={() => (dirty && key !== tab ? setWantedTab(key) : go(key))}>{t.config.tabs[key]}</button>)}
      </div>
      <Alert>{error}</Alert>
      {message && (
        <Dismissible key={message.id} kind={message.kind} onClose={() => setMessage(null)}>{message.text}</Dismissible>
      )}
      {data && <Current settings={data} onChange={setData} onDirty={setDirty} notify={(kind, text) => setMessage({ id: Date.now(), kind, text })} />}
      {asking && (
        <ConfirmDialog
          title={t.config.preferences.unsavedTitle} text={t.config.preferences.unsavedText}
          confirm={t.config.preferences.discard} cancel={t.config.preferences.stay}
          onCancel={() => { if (blocker.state === 'blocked') blocker.reset(); setWantedTab(null) }}
          onConfirm={() => {
            // Al cambiar de pestaña o de pantalla la pestaña se desmonta y revierte el tema.
            if (wantedTab) go(wantedTab)
            setWantedTab(null)
            if (blocker.state === 'blocked') blocker.proceed()
          }}
        />
      )}
    </Page>
  )
}
