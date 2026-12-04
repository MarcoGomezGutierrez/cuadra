import { type FormEvent, useEffect, useState } from 'react'
import { NavLink, Route, Routes } from 'react-router-dom'
import { api, type Settings } from './api'
import Allocations from './pages/Allocations'
import Config from './pages/Config'
import HistoryPage from './pages/History'
import Planning from './pages/Planning'
import Projects from './pages/Projects'
import Reports from './pages/Reports'
import Tutorial from './pages/Tutorial'
import { applyTheme } from './theme'
import { Alert } from './ui'

type Auth = { configured: boolean; logged_in: boolean }

function Login({ configured, onDone }: { configured: boolean; onDone: () => void }) {
  const [password, setPassword] = useState('')
  const [repeat, setRepeat] = useState('')
  const [error, setError] = useState('')
  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!configured && password !== repeat) return setError('Las contraseñas no coinciden')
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
        <p className="muted">{configured ? 'Introduce tu contraseña' : 'Primera vez: crea tu contraseña (mínimo 8 caracteres)'}</p>
        <label>Contraseña<input type="password" value={password} onChange={(e) => setPassword(e.target.value)} minLength={8} required autoFocus /></label>
        {!configured && <label>Repite la contraseña<input type="password" value={repeat} onChange={(e) => setRepeat(e.target.value)} required /></label>}
        <Alert>{error}</Alert>
        <button className="primary">{configured ? 'Entrar' : 'Crear y entrar'}</button>
      </form>
    </main>
  )
}

const LINKS: [string, [string, string][]][] = [
  ['Día a día', [['/', 'Planificación'], ['/informes', 'Informes']]],
  ['Gestión', [['/proyectos', 'Proyectos'], ['/asignaciones', 'Asignaciones'], ['/historico', 'Histórico']]],
  ['Ajustes', [['/configuracion', 'Configuración'], ['/tutorial', 'Tutorial']]],
]

export default function App() {
  const [auth, setAuth] = useState<Auth | null>(null)
  const [error, setError] = useState('')
  const check = () => api<Auth>('/auth/state').then(setAuth).catch((e) => setError(e.message))
  useEffect(() => void check(), [])
  useEffect(() => {
    if (auth?.logged_in) void api<Settings>('/settings').then((s) => applyTheme(s.preferences))
  }, [auth])

  if (!auth) return <main className="login">{error ? <Alert>{error}</Alert> : <p>Cargando…</p>}</main>
  if (!auth.logged_in) return <Login configured={auth.configured} onDone={check} />

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand"><img src="/favicon.svg" alt="" />Cuadra</div>
        <nav>
          {LINKS.map(([group, links]) => (
            <div key={group}>
              <h2>{group}</h2>
              {links.map(([to, label]) => <NavLink key={to} to={to} end={to === '/'}>{label}</NavLink>)}
            </div>
          ))}
        </nav>
        <button className="ghost" onClick={() => api('/auth/logout', 'POST').then(check)}>Cerrar sesión</button>
      </aside>
      <main className="content">
        <Routes>
          <Route path="/" element={<Planning />} />
          <Route path="/informes" element={<Reports />} />
          <Route path="/proyectos" element={<Projects />} />
          <Route path="/asignaciones" element={<Allocations />} />
          <Route path="/historico" element={<HistoryPage />} />
          <Route path="/configuracion" element={<Config />} />
          <Route path="/tutorial" element={<Tutorial />} />
          <Route path="*" element={<Planning />} />
        </Routes>
      </main>
    </div>
  )
}
