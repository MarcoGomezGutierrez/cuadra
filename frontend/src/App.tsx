import { type FormEvent, useEffect, useRef, useState } from 'react'
import { NavLink, Route, Routes } from 'react-router-dom'
import { api, type Settings } from './api'
import { type Language, setLanguage, t, useLanguage } from './i18n'
import LanguageSelect from './LanguageSelect'
import Allocations from './pages/Allocations'
import Attendance from './pages/Attendance'
import CalendarView from './pages/CalendarView'
import Telework from './pages/Telework'
import Config from './pages/Config'
import HistoryPage from './pages/History'
import Planning from './pages/Planning'
import Projects from './pages/Projects'
import Reports from './pages/Reports'
import Tutorial from './pages/Tutorial'
import { SyncBar, SyncProvider } from './SyncProvider'
import { applyTheme } from './theme'
import { Alert } from './ui'
import UpdateBell from './UpdateBell'
import UpdateDialog from './UpdateDialog'
import { UpdateProvider } from './UpdateProvider'

type Auth = { configured: boolean; logged_in: boolean }

function Login({ configured, onDone, onLanguage }: { configured: boolean; onDone: () => void; onLanguage: (code: Language) => void }) {
  const [password, setPassword] = useState('')
  const [repeat, setRepeat] = useState('')
  const [error, setError] = useState('')
  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!configured && password !== repeat) return setError(t.login.mismatch)
    try {
      await api(configured ? '/auth/login' : '/auth/setup', 'POST', { password })
      onDone()
    } catch (err) {
      setError((err as Error).message)
    }
  }
  return (
    <main className="login">
      <form className="card stack" onSubmit={submit}>
        <h1>Cuadra</h1>
        <p className="muted">{configured ? t.login.enter : t.login.first}</p>
        <label>{t.login.password}<input type="password" value={password} onChange={(e) => setPassword(e.target.value)} minLength={8} required autoFocus /></label>
        {!configured && <label>{t.login.repeat}<input type="password" value={repeat} onChange={(e) => setRepeat(e.target.value)} required /></label>}
        <Alert>{error}</Alert>
        <button className="primary">{configured ? t.login.submit : t.login.create}</button>
        <LanguageSelect onSelect={(code) => { onLanguage(code); setError('') }} />
      </form>
    </main>
  )
}

/** Guarda el idioma en el servidor sin tocar el resto de preferencias. */
async function saveLanguage(code: Language) {
  const { preferences } = await api<Settings>('/settings')
  await api('/settings/preferences', 'PUT', { ...preferences, language: code })
}

const links = (): [string, [string, string][]][] => [
  [t.nav.daily, [['/', t.nav.planning], ['/informes', t.nav.reports], ['/teletrabajo', t.nav.telework]]],
  [t.nav.management, [['/proyectos', t.nav.projects], ['/asignaciones', t.nav.allocations], ['/fichajes', t.nav.attendance], ['/historico', t.nav.history]]],
  [t.nav.utilities, [['/calendario', t.nav.calendar]]],
  [t.nav.settings, [['/configuracion', t.nav.config], ['/tutorial', t.nav.tutorial]]],
]

export default function App() {
  // Al cambiar de idioma se repinta toda la aplicación.
  useLanguage()
  const [auth, setAuth] = useState<Auth | null>(null)
  const [error, setError] = useState('')
  const check = () => api<Auth>('/auth/state').then(setAuth).catch((e) => setError(e.message))
  useEffect(() => void check(), [])
  // Idioma elegido en la pantalla de acceso: tiene prioridad sobre el guardado.
  const picked = useRef<Language | null>(null)
  useEffect(() => {
    if (auth?.logged_in) void api<Settings>('/settings').then(async (s) => {
      applyTheme(s.preferences)
      if (picked.current) await saveLanguage(picked.current)
      else setLanguage(s.preferences.language)
      picked.current = null
    })
  }, [auth])

  function choose(code: Language) {
    setLanguage(code)
    if (auth?.logged_in) void saveLanguage(code)
    else picked.current = code
  }

  if (!auth) return <main className="login">{error ? <Alert>{error}</Alert> : <p>{t.common.loading}</p>}</main>
  if (!auth.logged_in) return <Login configured={auth.configured} onDone={check} onLanguage={choose} />

  return (
    <SyncProvider>
    <UpdateProvider>
    <UpdateDialog />
    <div className="layout">
      <aside className="sidebar">
        <div className="brand"><img src="/favicon.svg" alt="" />Cuadra</div>
        <nav>
          {links().map(([group, entries]) => (
            <div key={entries[0][0]}>
              <h2>{group}</h2>
              {entries.map(([to, label]) => <NavLink key={to} to={to} end={to === '/'}>{label}</NavLink>)}
            </div>
          ))}
        </nav>
        <UpdateBell />
        <LanguageSelect onSelect={choose} />
        <button className="ghost" onClick={() => api('/auth/logout', 'POST').then(check)}>{t.nav.logout}</button>
      </aside>
      <main className="content">
        <SyncBar />
        <Routes>
          <Route path="/" element={<Planning />} />
          <Route path="/informes" element={<Reports />} />
          <Route path="/proyectos" element={<Projects />} />
          <Route path="/asignaciones" element={<Allocations />} />
          <Route path="/fichajes/:year?/:month?" element={<Attendance />} />
          <Route path="/teletrabajo" element={<Telework />} />
          <Route path="/historico" element={<HistoryPage />} />
          <Route path="/calendario" element={<CalendarView />} />
          <Route path="/configuracion/:tab?" element={<Config />} />
          <Route path="/tutorial" element={<Tutorial />} />
          <Route path="*" element={<Planning />} />
        </Routes>
      </main>
    </div>
    </UpdateProvider>
    </SyncProvider>
  )
}
