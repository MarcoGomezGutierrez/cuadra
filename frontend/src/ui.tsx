import { type ReactNode, useCallback, useEffect, useRef, useState } from 'react'
import type { Issue, Other, Status } from './api'
import { hm } from './format'
import { language, t } from './i18n'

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
  }, [...deps, language]) // al cambiar de idioma se vuelven a pedir los textos del servidor
  useEffect(() => {
    void reload()
  }, [reload])
  return { data, error, reload, setData }
}

export type NoticeKind = 'error' | 'warning' | 'info' | 'success'

export const Alert = ({ kind = 'error', children }: { kind?: NoticeKind; children: ReactNode }) =>
  children ? <div className={`alert ${kind}`} role={kind === 'error' ? 'alert' : 'status'}>{children}</div> : null

/** Segundos que dura un aviso pasajero: el de éxito, informativo o de advertencia, y el de error (más largo, para dar tiempo a leerlo). */
const NOTICE_SECONDS = 5
const ERROR_NOTICE_SECONDS = 10
const noticeSeconds = (kind: NoticeKind) => (kind === 'error' ? ERROR_NOTICE_SECONDS : NOTICE_SECONDS)

/** EL aviso pasajero de la aplicación (resultado de una acción: guardado, comprobado, error al guardar…).
 *  Se cierra solo con una barra que cuenta el tiempo, se detiene mientras el ratón o el foco están encima y se cierra a mano con la ×.
 *  Los avisos pasajeros se hacen siempre con este componente y siempre con la misma duración (según el tipo: éxito, información,
 *  advertencia o error): `Alert` es solo para el estado fijo de una pantalla. Regla J de CLAUDE.md. */
export function Dismissible({ kind = 'info', onClose, className = '', children }: { kind?: NoticeKind; onClose: () => void; className?: string; children: ReactNode }) {
  const seconds = noticeSeconds(kind)
  const [paused, setPaused] = useState(false)
  const left = useRef((seconds ?? 0) * 1000)
  useEffect(() => {
    if (paused) return
    const since = Date.now()
    const timer = window.setTimeout(onClose, left.current)
    return () => { window.clearTimeout(timer); left.current -= Date.now() - since } // al pausar se guarda lo que falta
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [seconds, paused])
  return (
    <div
      className={`alert ${kind} dismissible ${paused ? 'paused' : ''} ${className}`} role={kind === 'error' ? 'alert' : 'status'}
      onMouseEnter={() => setPaused(true)} onMouseLeave={() => setPaused(false)} onFocus={() => setPaused(true)} onBlur={() => setPaused(false)}
    >
      <div className="alert-body">{children}</div>
      <button type="button" className="alert-close" aria-label={t.common.close} title={t.common.close} onClick={onClose}>×</button>
      <span className="alert-timer" style={{ animationDuration: `${seconds}s` }} />
    </div>
  )
}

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

/** Ayuda de un indicador: una frase y, debajo, los puntos que hay que saber, cada uno con su término en negrita. */
export type Tip = { lead: string; points?: { term: string; text: string }[]; foot?: string }

export function TipBody({ tip }: { tip: string | Tip }) {
  if (typeof tip === 'string') return <>{tip}</>
  return (
    <>
      <strong className="tip-lead">{tip.lead}</strong>
      {tip.points && <ul className="tip-list">{tip.points.map((p) => <li key={p.term}><b>{p.term}</b><span>{p.text}</span></li>)}</ul>}
      {tip.foot && <em className="tip-foot">{tip.foot}</em>}
    </>
  )
}

type KpiProps = { label: string; value: string; hint?: string; tip?: string | Tip; tone?: Status; open?: boolean; onClick?: () => void }

export const Kpi = ({ label, value, hint, tip, tone, open, onClick }: KpiProps) => {
  const body = <>
    <span className="kpi-head">
      <span className="muted">{label}</span>
      {tip && <span className="pk-info" tabIndex={0} role="img" aria-label={t.planning.kpis.info}>ⓘ<span className="pk-tip" role="tooltip"><TipBody tip={tip} /></span></span>}
    </span>
    <strong className={tone ? `tone-${tone}` : ''}>{value}</strong>
    {hint && <small className="muted">{hint}</small>}
  </>
  // Con onClick el KPI es un botón que despliega de dónde sale la cifra.
  return onClick
    ? <button type="button" className={`card kpi pressable${open ? ' open' : ''}`} aria-expanded={!!open} onClick={onClick}>{body}</button>
    : <div className="card kpi">{body}</div>
}

/** Diálogo de confirmación: seguir adelante (confirm) o quedarse (cancel, también con Escape). */
/** Cierra con Escape. */
export function useEscape(onClose: () => void) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => { if (e.key === 'Escape') onClose() }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose])
}

/** Ventana con información: se cierra con el botón, con Escape o pulsando fuera. */
/** extra: acciones secundarias del pie, a la izquierda y a la altura del botón de cerrar. */
export function Modal({ title, close, onClose, extra, children }: { title: string; close: string; onClose: () => void; extra?: ReactNode; children: ReactNode }) {
  useEscape(onClose)
  const closeButton = useRef<HTMLButtonElement>(null)
  useEffect(() => closeButton.current?.focus({ preventScroll: true }), [])  // sin saltar al final de una ventana larga
  return (
    <div className="overlay center" role="presentation" onClick={onClose}>
      <div className="card stack dialog wide" role="dialog" aria-modal="true" aria-labelledby="modal-title" onClick={(e) => e.stopPropagation()}>
        <h2 id="modal-title">{title}</h2>
        {children}
        <div className={`row ${extra ? 'between' : 'end'}`}>
          {extra}
          <button type="button" className="primary" ref={closeButton} onClick={onClose}>{close}</button>
        </div>
      </div>
    </div>
  )
}

export function ConfirmDialog({ title, text, confirm, cancel, onConfirm, onCancel }: { title: string; text: string; confirm: string; cancel: string; onConfirm: () => void; onCancel: () => void }) {
  useEscape(onCancel)
  return (
    <div className="overlay center" role="presentation">
      <div className="card stack dialog" role="alertdialog" aria-modal="true" aria-labelledby="dialog-title">
        <h2 id="dialog-title">{title}</h2>
        <p>{text}</p>
        <div className="row end">
          <button type="button" autoFocus onClick={onCancel}>{cancel}</button>
          <button type="button" className="primary" onClick={onConfirm}>{confirm}</button>
        </div>
      </div>
    </div>
  )
}

export const Badge = ({ status }: { status: Status }) => <span className={`badge ${status}`}>{t.status[status]}</span>

/** Barra de horas imputadas frente a objetivo; la marca vertical es el objetivo. */
export function Bar({ logged, target, status }: { logged: number; target: number; status: Status }) {
  const scale = Math.max(logged, target, 1) * 1.1
  return (
    <div className="bar" title={t.bar(hm(logged), hm(target))}>
      <div className={`bar-fill ${status}`} style={{ width: `${(logged / scale) * 100}%` }} />
      {target > 0 && <div className="bar-mark" style={{ left: `${(target / scale) * 100}%` }} />}
    </div>
  )
}

export const Dot = ({ color }: { color: string }) => <span className="dot" style={{ background: color }} />

export const issueUrl = (base: string, key: string) => `${base}/browse/${key}`

/** Horas fuera de los proyectos: un bloque por proyecto de Jira con el desglose de sus tarjetas y el total al pie. */
export function OtherHours({ items, base, empty }: { items: Other[]; base: string; empty: string }) {
  if (items.length === 0) return <p className="muted">{empty}</p>
  const sorted = [...items].sort((a, b) => b.minutes - a.minutes)
  const total = sorted.reduce((a, o) => a + o.minutes, 0)
  return (
    <ul className="hours-list">
      {sorted.map((o) => {
        const label = o.name || o.key
        const showKey = o.name && o.key && !o.key.startsWith('cuadra-')
        return (
          <li key={o.key}>
            <div className="hours-main">
              <span className="hours-name" title={label}>{label}</span>
              {showKey && <code className="hours-key">{o.key}</code>}
              <strong className="hours-value">{hm(o.minutes)}</strong>
            </div>
            <div className="hours-track" aria-hidden="true">
              <div style={{ width: `${total ? (o.minutes / total) * 100 : 0}%` }} />
            </div>
            {o.issues.length > 0 && (
              <ul className="issue-list nested">
                {o.issues.map((i) => (
                  <li key={i.key}>
                    {base ? <a className="issue-key" href={issueUrl(base, i.key)} target="_blank" rel="noreferrer">{i.key}</a> : <span className="issue-key">{i.key}</span>}
                    <span className="issue-summary" title={i.summary}>{i.summary}</span>
                    <strong className="hours-value">{hm(i.minutes)}</strong>
                    <div className="hours-track" aria-hidden="true"><div style={{ width: `${o.minutes ? (i.minutes / o.minutes) * 100 : 0}%` }} /></div>
                  </li>
                ))}
              </ul>
            )}
          </li>
        )
      })}
      <li className="hours-total"><span>{t.common.total}</span><strong>{hm(total)}</strong></li>
    </ul>
  )
}

/** Tareas de Jira de un proyecto en la semana: código enlazado, resumen, horas y peso sobre el total. */
export function IssueHours({ issues, base, empty }: { issues: Issue[]; base: string; empty: string }) {
  if (issues.length === 0) return <p className="muted">{empty}</p>
  const sorted = [...issues].sort((a, b) => b.minutes - a.minutes)
  const total = sorted.reduce((a, i) => a + i.minutes, 0)
  return (
    <ul className="issue-list">
      {sorted.map((i) => (
        <li key={i.key}>
          <a className="issue-key" href={issueUrl(base, i.key)} target="_blank" rel="noreferrer">{i.key}</a>
          <span className="issue-summary" title={i.summary}>{i.summary}</span>
          <strong className="hours-value">{hm(i.minutes)}</strong>
          <div className="hours-track" aria-hidden="true"><div style={{ width: `${total ? (i.minutes / total) * 100 : 0}%` }} /></div>
        </li>
      ))}
      <li className="issue-total"><span>{t.common.total}</span><strong>{hm(total)}</strong></li>
    </ul>
  )
}
