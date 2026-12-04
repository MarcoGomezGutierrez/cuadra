import { type FormEvent, useEffect, useState } from 'react'
import { api, type CalendarData, type Settings } from '../api'
import { clock, longDate, toMinutes } from '../format'
import { applyTheme } from '../theme'
import { Alert, Page, useLoad } from '../ui'
import YearCalendar from './YearCalendar'

type Notify = (kind: 'error' | 'success', text: string) => void
type Props = { settings: Settings; onChange: (s: Settings) => void; notify: Notify }

async function attempt(notify: Notify, action: () => Promise<string | void>) {
  try {
    notify('success', (await action()) || 'Guardado.')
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
      return `Conectado como ${next.jira.account_name}.`
    })
    setBusy(false)
  }
  return (
    <form className="card stack" onSubmit={save}>
      <h2>Conexión con Jira</h2>
      <p className="muted">Solo lectura. El token se guarda cifrado y no vuelve a mostrarse.</p>
      <label>URL de Jira<input value={form.base_url} onChange={(e) => setForm({ ...form, base_url: e.target.value })} required /></label>
      <label>Email de Atlassian<input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} required /></label>
      <label>API token<input type="password" value={form.token} onChange={(e) => setForm({ ...form, token: e.target.value })} placeholder={settings.jira.has_token ? 'Guardado · déjalo vacío para conservarlo' : ''} autoComplete="off" /></label>
      <p className="small"><a href="https://id.atlassian.com/manage-profile/security/api-tokens" target="_blank" rel="noreferrer">Crear un API token</a> (usa «Create API token», sin scopes). Caducan como máximo al año.</p>
      <button className="primary" disabled={busy}>{busy ? 'Probando…' : 'Probar y guardar'}</button>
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
      if (minutes.includes(null)) throw new Error('Usa el formato 8:45, 8h 45m o 7')
      onChange(await api<Settings>('/settings/workday', 'PUT', { week_template: minutes }))
    })
  }
  async function addPeriod(e: FormEvent) {
    e.preventDefault()
    await attempt(notify, async () => {
      const per_day = toMinutes(period.hours)
      if (per_day === null) throw new Error('Horas no válidas')
      calendar.setData(await api<CalendarData>('/calendar/periods', 'POST', { name: period.name, start_date: period.start_date, end_date: period.end_date, minutes_per_day: per_day }))
      setPeriod({ ...period, name: '', start_date: '', end_date: '' })
    })
  }
  return (
    <>
      <form className="card stack" onSubmit={saveWeek}>
        <h2>Jornada normal · {clock(total)} semanales</h2>
        <div className="row">
          {['Lunes', 'Martes', 'Miércoles', 'Jueves', 'Viernes'].map((day, i) => (
            <label key={day}>{day}<input className="short" value={week[i]} onChange={(e) => setWeek(week.map((v, j) => (i === j ? e.target.value : v)))} /></label>
          ))}
        </div>
        <button className="primary">Guardar jornada</button>
      </form>
      <section className="card stack">
        <h2>Jornadas especiales (verano, Navidad)</h2>
        <p className="muted">Entre esas fechas, todos los días de lunes a viernes usan estas horas.</p>
        {calendar.data?.periods.map((p) => (
          <div className="between" key={p.id}>
            <span><strong>{p.name}</strong> · {longDate(p.start_date)} – {longDate(p.end_date)} · {clock(p.minutes_per_day)} al día</span>
            <button onClick={() => attempt(notify, async () => calendar.setData(await api<CalendarData>(`/calendar/periods/${p.id}`, 'DELETE')))}>Quitar</button>
          </div>
        ))}
        <form className="row" onSubmit={addPeriod}>
          <label>Nombre<input value={period.name} placeholder="Verano 2026" onChange={(e) => setPeriod({ ...period, name: e.target.value })} required /></label>
          <label>Desde<input type="date" value={period.start_date} onChange={(e) => setPeriod({ ...period, start_date: e.target.value })} required /></label>
          <label>Hasta<input type="date" value={period.end_date} onChange={(e) => setPeriod({ ...period, end_date: e.target.value })} required /></label>
          <label>Horas/día<input className="short" value={period.hours} onChange={(e) => setPeriod({ ...period, hours: e.target.value })} required /></label>
          <button className="primary">Añadir</button>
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
      return `Importados ${result.imported} días laborables.`
    })
  }
  return (
    <>
      <Alert>{calendar.error}</Alert>
      <YearCalendar days={calendar.data?.days_off ?? []} onChange={calendar.setData} />
      <form className="card stack" onSubmit={importCalendar}>
        <h2>Importar desde Sesame a través de tu calendario</h2>
        <p className="muted">Es opcional y depende de que tu empresa permita publicar calendarios. Si no, márcalos a mano en el calendario. Así viajan los datos: Sesame → tu calendario de Outlook → enlace ICS → Cuadra.</p>
        <details className="guide">
          <summary>Cómo hacerlo paso a paso (solo si tu Outlook permite publicar)</summary>
          <p><strong>Compruébalo antes:</strong> en Outlook en la web, pulsa <strong>···</strong> (arriba a la derecha) → <strong>Configuración</strong> y escribe «publicar» en el buscador. Si no sale ningún resultado y en <strong>Calendario</strong> no aparece «Calendarios compartidos», tu cuenta no ofrece esta opción: márcalos a mano en el calendario. El botón <strong>Compartir</strong> del calendario no sirve, porque no genera un enlace ICS.</p>
          <h3>1. Vincula Sesame con Outlook (una sola vez)</h3>
          <ol>
            <li>Entra en Sesame desde el navegador con tu vista de empleado.</li>
            <li>Abre el apartado <strong>Vacaciones</strong> o <strong>Ausencias</strong>.</li>
            <li>Arriba a la izquierda, elige <strong>Outlook Calendar</strong>.</li>
            <li>Inicia sesión con tu cuenta de la empresa y pulsa <strong>Aceptar</strong> en los permisos.</li>
            <li>Abre tu calendario de Outlook y comprueba que aparecen tus vacaciones. Apunta cómo se titulan.</li>
          </ol>
          <h3>2. Publica el calendario en Outlook</h3>
          <ol>
            <li>Abre <a href="https://outlook.office.com/calendar" target="_blank" rel="noreferrer">Outlook en la web</a>.</li>
            <li>Pulsa <strong>···</strong> → <strong>Configuración</strong> → <strong>Calendario</strong> → <strong>Calendarios compartidos</strong>.</li>
            <li>En <strong>Publicar un calendario</strong>, elige el calendario donde has visto las vacaciones.</li>
            <li>En los permisos, elige ver <strong>títulos y ubicaciones</strong>. Con «solo disponibilidad» no se importa nada, porque faltan los títulos.</li>
            <li>Pulsa <strong>Publicar</strong> y copia el enlace <strong>ICS</strong> (no el HTML).</li>
          </ol>
          <h3>3. Impórtalo aquí</h3>
          <ol>
            <li>Pega el enlace en <strong>Enlace ICS</strong>.</li>
            <li>Comprueba que alguna palabra clave aparece en el título de tus vacaciones. Si no, añádela.</li>
            <li>Pulsa <strong>Importar</strong> y revisa el calendario de arriba.</li>
          </ol>
          <p><strong>Privacidad:</strong> cualquiera que tenga ese enlace puede ver los títulos de todas tus citas, no solo las vacaciones. No lo compartas y, si no quieres dejarlo activo, anula la publicación en la misma pantalla de Outlook después de importar.</p>
          <p><strong>Si no importa nada o falla:</strong></p>
          <ul>
            <li>Sesame no te deja vincular Outlook: puede que tu empresa lo tenga bloqueado.</li>
            <li>Importa 0 días: revisa las palabras clave y el nivel de permisos. Solo cuentan los eventos de día completo.</li>
            <li>Faltan festivos: márcalos a mano en el calendario.</li>
          </ul>
        </details>
        <p className="muted small">Cada importación sustituye a la anterior. Lo que hayas añadido a mano se respeta.</p>
        <label>Enlace ICS<input value={url} onChange={(e) => setUrl(e.target.value)} placeholder={settings.calendar.has_url ? 'Guardado · déjalo vacío para volver a leerlo' : 'https://outlook.office365.com/owa/calendar/…/calendar.ics'} /></label>
        <label>O fichero .ics<input type="file" accept=".ics,text/calendar" onChange={async (e) => setContent((await e.target.files?.[0]?.text()) ?? '')} /></label>
        <label>Palabras clave (separadas por comas)<input value={keywords} onChange={(e) => setKeywords(e.target.value)} required /></label>
        <button className="primary">Importar</button>
      </form>
    </>
  )
}

function PlanningTab({ settings, onChange, notify }: Props) {
  const [form, setForm] = useState(settings.planning)
  const field = (key: keyof Settings['planning'], label: string, help: string, max: number) => (
    <label>{label}<input type="number" min={0} max={max} value={form[key]} onChange={(e) => setForm({ ...form, [key]: Number(e.target.value) })} /><small className="muted">{help}</small></label>
  )
  return (
    <form className="card stack" onSubmit={(e) => { e.preventDefault(); void attempt(notify, async () => onChange(await api<Settings>('/settings/planning', 'PUT', form))) }}>
      <h2>Cómo se calculan las recomendaciones</h2>
      {field('max_shift_pct', 'Ajuste máximo por proyecto (%)', 'Cuánto puede subir o bajar un proyecto en una semana, como % de las horas asignadas de la semana.', 100)}
      {field('max_extra_minutes', 'Horas extra máximas (minutos por semana)', '0 = solo se redistribuye entre tus proyectos, sin superar lo asignado.', 1200)}
      {field('under_pct', 'Aviso «muy por debajo» (%)', 'Se avisa si llevas este porcentaje menos de lo que tocaba hasta ayer.', 100)}
      <button className="primary">Guardar</button>
    </form>
  )
}

function PreferencesTab({ settings, onChange, notify }: Props) {
  const [form, setForm] = useState(settings.preferences)
  useEffect(() => applyTheme(form), [form])
  return (
    <form className="card stack" onSubmit={(e) => { e.preventDefault(); void attempt(notify, async () => onChange(await api<Settings>('/settings/preferences', 'PUT', form))) }}>
      <h2>Apariencia</h2>
      <label>Tema<select value={form.theme} onChange={(e) => setForm({ ...form, theme: e.target.value as 'light' | 'dark' })}><option value="light">Claro</option><option value="dark">Oscuro</option></select></label>
      <label>Color principal<input type="color" value={form.accent} onChange={(e) => setForm({ ...form, accent: e.target.value })} /></label>
      <label>Color del menú lateral<input type="color" value={form.sidebar} onChange={(e) => setForm({ ...form, sidebar: e.target.value })} /></label>
      <button className="primary">Guardar</button>
    </form>
  )
}

function SecurityTab({ notify }: Props) {
  const [form, setForm] = useState({ current: '', new: '' })
  return (
    <form className="card stack" onSubmit={(e) => { e.preventDefault(); void attempt(notify, async () => { await api('/auth/password', 'POST', form); setForm({ current: '', new: '' }); return 'Contraseña cambiada.' }) }}>
      <h2>Cambiar contraseña</h2>
      <label>Actual<input type="password" value={form.current} onChange={(e) => setForm({ ...form, current: e.target.value })} required /></label>
      <label>Nueva<input type="password" minLength={8} value={form.new} onChange={(e) => setForm({ ...form, new: e.target.value })} required /></label>
      <button className="primary">Cambiar</button>
    </form>
  )
}

const TABS = { jira: ['Jira', JiraTab], jornada: ['Jornada', WorkdayTab], dias: ['Festivos y vacaciones', DaysOffTab], calculo: ['Planificación', PlanningTab], preferencias: ['Preferencias', PreferencesTab], seguridad: ['Seguridad', SecurityTab] } as const

export default function Config() {
  const { data, error, setData } = useLoad(() => api<Settings>('/settings'), [])
  const [tab, setTab] = useState<keyof typeof TABS>('jira')
  const [message, setMessage] = useState<{ kind: 'error' | 'success'; text: string } | null>(null)
  const Current = TABS[tab][1]
  return (
    <Page title="Configuración">
      <div className="tabs">
        {Object.entries(TABS).map(([key, [label]]) => <button key={key} className={tab === key ? 'primary' : ''} onClick={() => { setTab(key as keyof typeof TABS); setMessage(null) }}>{label}</button>)}
      </div>
      <Alert>{error}</Alert>
      <Alert kind={message?.kind}>{message?.text}</Alert>
      {data && <Current settings={data} onChange={setData} notify={(kind, text) => setMessage({ kind, text })} />}
    </Page>
  )
}
