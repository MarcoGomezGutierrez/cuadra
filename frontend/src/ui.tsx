import { type ReactNode, useCallback, useEffect, useState } from 'react'
import type { Status } from './api'
import { hm } from './format'

export function useLoad<T>(loader: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null)
  const [error, setError] = useState('')
  // eslint-disable-next-line react-hooks/exhaustive-deps
  const reload = useCallback(async () => {
    try {
      setData(await loader())
      setError('')
    } catch (e) {
      setError((e as Error).message)
    }
  }, deps)
  useEffect(() => {
    void reload()
  }, [reload])
  return { data, error, reload, setData }
}

export const Alert = ({ kind = 'error', children }: { kind?: 'error' | 'info' | 'success'; children: ReactNode }) =>
  children ? <div className={`alert ${kind}`} role={kind === 'error' ? 'alert' : 'status'}>{children}</div> : null

export const Page = ({ title, subtitle, actions, children }: { title: string; subtitle?: string; actions?: ReactNode; children: ReactNode }) => (
  <>
    <header className="page-head">
      <div>
        <h1>{title}</h1>
        {subtitle && <p className="muted">{subtitle}</p>}
      </div>
      <div className="row">{actions}</div>
    </header>
    {children}
  </>
)

export const Kpi = ({ label, value, hint, tone }: { label: string; value: string; hint?: string; tone?: Status }) => (
  <div className="card kpi">
    <span className="muted">{label}</span>
    <strong className={tone ? `tone-${tone}` : ''}>{value}</strong>
    {hint && <small className="muted">{hint}</small>}
  </div>
)

const LABELS: Record<Status, string> = { ok: 'En margen', over: 'Excedido', under: 'Muy por debajo', none: 'Sin asignación' }
export const Badge = ({ status }: { status: Status }) => <span className={`badge ${status}`}>{LABELS[status]}</span>

/** Barra de horas imputadas frente a objetivo; la marca vertical es el objetivo. */
export function Bar({ logged, target, status }: { logged: number; target: number; status: Status }) {
  const scale = Math.max(logged, target, 1) * 1.1
  return (
    <div className="bar" title={`${hm(logged)} de ${hm(target)}`}>
      <div className={`bar-fill ${status}`} style={{ width: `${(logged / scale) * 100}%` }} />
      {target > 0 && <div className="bar-mark" style={{ left: `${(target / scale) * 100}%` }} />}
    </div>
  )
}

export const Dot = ({ color }: { color: string }) => <span className="dot" style={{ background: color }} />

export const issueUrl = (base: string, key: string) => `${base}/browse/${key}`
