import { createContext, type ReactNode, useCallback, useContext, useEffect, useRef, useState } from 'react'
import { api, type SyncStatus } from './api'
import { t } from './i18n'
import { Alert } from './ui'

type Result = { kind: 'error' | 'success' | 'info'; text: string }
type Sync = { status: SyncStatus | null; result: Result | null; version: number; start: () => Promise<void>; cancel: () => Promise<void>; dismiss: () => void }

const SyncContext = createContext<Sync | null>(null)

export function useSync(): Sync {
  const value = useContext(SyncContext)
  if (!value) throw new Error('useSync outside SyncProvider')
  return value
}

/** La lectura de Jira corre en el servidor: aquí solo se consulta, así sigue visible al cambiar de pantalla. */
export function SyncProvider({ children }: { children: ReactNode }) {
  const [status, setStatus] = useState<SyncStatus | null>(null)
  const [result, setResult] = useState<Result | null>(null)
  const [version, setVersion] = useState(0) // sube cuando termina una lectura: las pantallas se recargan
  const wasRunning = useRef(false)

  const apply = useCallback((next: SyncStatus) => {
    if (wasRunning.current && !next.running) {
      setResult(next.cancelled ? { kind: 'info', text: t.sync.cancelled }
        : next.error ? { kind: 'error', text: next.error } : { kind: 'success', text: next.message })
      setVersion((v) => v + 1)
    }
    wasRunning.current = next.running
    setStatus(next)
  }, [])

  const refresh = useCallback(() => api<SyncStatus>('/sync').then(apply).catch(() => undefined), [apply])
  useEffect(() => void refresh(), [refresh]) // por si se recarga la página con una lectura en marcha
  useEffect(() => {
    if (!status?.running) return
    const timer = setInterval(() => void refresh(), 1000)
    return () => clearInterval(timer)
  }, [status?.running, refresh])

  const start = useCallback(async () => {
    setResult(null)
    try {
      apply(await api<SyncStatus>('/sync', 'POST'))
    } catch (e) {
      setResult({ kind: 'error', text: (e as Error).message })
    }
  }, [apply])

  const cancel = useCallback(async () => {
    try {
      apply(await api<SyncStatus>('/sync', 'DELETE'))
    } catch (e) {
      setResult({ kind: 'error', text: (e as Error).message })
    }
  }, [apply])

  return (
    <SyncContext.Provider value={{ status, result, version, start, cancel, dismiss: () => setResult(null) }}>
      {children}
    </SyncContext.Provider>
  )
}

function duration(seconds: number): string {
  const m = Math.floor(seconds / 60)
  return m > 0 ? `${m} min ${String(seconds % 60).padStart(2, '0')} s` : `${seconds} s`
}

/** Barra fija sobre el contenido: avance, lo que se va leyendo y el tiempo estimado. */
export function SyncBar() {
  const { status, result, cancel, dismiss } = useSync()
  if (status?.running) {
    const known = status.phase === 'worklogs' && status.total > 0
    const pct = known ? Math.round((status.done / status.total) * 100) : null
    return (
      <div className="sync-bar" role="status">
        <div className="sync-line">
          <strong>{t.sync.title}</strong>
          <span>{t.sync.phases[status.phase]}{known && ` · ${t.sync.progress(status.done, status.total)}`}</span>
          {status.current && <code>{status.current}</code>}
        </div>
        <div className={`bar${pct === null ? ' indeterminate' : ''}`}>
          <div className="bar-fill" style={{ width: pct === null ? '35%' : `${pct}%` }} />
        </div>
        <div className="sync-line muted small">
          <span>{t.sync.found(status.issues, status.worklogs)}</span>
          {status.elapsed_seconds !== null && <span>{t.sync.elapsed(duration(status.elapsed_seconds))}</span>}
          <span>{status.eta_seconds !== null ? t.sync.remaining(duration(status.eta_seconds)) : t.sync.estimating}</span>
          <button className="ghost small sync-cancel" onClick={() => void cancel()} disabled={status.cancelling}>
            {status.cancelling ? t.sync.cancelling : t.sync.cancel}
          </button>
        </div>
      </div>
    )
  }
  return result ? <SyncResult key={result.text} result={result} onClose={dismiss} /> : null
}

const AUTO_CLOSE_MS = 5000

/** El resultado se cierra solo a los 5 s; con el ratón encima la cuenta atrás se detiene. */
function SyncResult({ result, onClose }: { result: Result; onClose: () => void }) {
  const [left, setLeft] = useState(AUTO_CLOSE_MS)
  const [paused, setPaused] = useState(false)
  useEffect(() => {
    if (paused) return
    const timer = setInterval(() => setLeft((ms) => ms - 100), 100)
    return () => clearInterval(timer)
  }, [paused])
  useEffect(() => {
    if (left <= 0) onClose()
  }, [left, onClose])
  return (
    <div className="sync-bar" onMouseEnter={() => setPaused(true)} onMouseLeave={() => setPaused(false)}>
      <Alert kind={result.kind}>{result.text}</Alert>
      <div className="sync-line muted small">
        <span>{paused ? t.sync.paused : t.sync.closingIn(Math.ceil(left / 1000))}</span>
        <button className="ghost small sync-cancel" onClick={onClose}>{t.common.close}</button>
      </div>
      <div className="bar"><div className="bar-fill" style={{ width: `${Math.max(left, 0) / AUTO_CLOSE_MS * 100}%` }} /></div>
    </div>
  )
}
