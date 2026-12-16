import type { ReactNode } from 'react'
import { hm } from './format'
import { t } from './i18n'
import { TipBody, type Tip } from './ui'

/** Una parte de la barra: su peso (minutes), su color (className), su nombre y, si no son horas, lo que muestra la leyenda. optional: se oculta si pesa 0. */
export type Part = { minutes: number; className: string; label: string; display?: ReactNode; optional?: boolean }

type CardProps = { title: string; tip: string | Tip; value: ReactNode; tone?: 'ok' | 'under' | 'over'; sub?: ReactNode; visual?: ReactNode; onClick?: () => void }

/** KPI en tarjeta: título con ayuda (tooltip), cifra principal, una visual y una línea de detalle. Pulsable si tiene onClick. */
export function KpiCard({ title, tip, value, tone, sub, visual, onClick }: CardProps) {
  const body = (
    <>
      <span className="pk-head">
        <span className="pk-title">{title}</span>
        <span className="pk-info" tabIndex={0} role="img" aria-label={t.planning.kpis.info}>ⓘ<span className="pk-tip" role="tooltip"><TipBody tip={tip} /></span></span>
      </span>
      <strong className={`pk-value${tone ? ` tone-${tone}` : ''}`}>{value}</strong>
      {visual}
      {sub && <span className="pk-sub">{sub}</span>}
    </>
  )
  return onClick
    ? <button type="button" className="card pk" onClick={onClick}>{body}</button>
    : <div className="card pk static">{body}</div>
}

/** Barra partida en dos o más partes con su leyenda; el ancho de cada parte es su peso sobre el total. */
export function Split({ parts, extra }: { parts: Part[]; extra?: ReactNode }) {
  const total = parts.reduce((a, p) => a + p.minutes, 0)
  const legend = parts.filter((p) => !p.optional || p.minutes > 0)
  return (
    <>
      <span className="pk-split" aria-hidden="true">
        {parts.map((p) => p.minutes > 0 && <span key={p.label} className={p.className} style={{ width: `${(p.minutes / total) * 100}%` }} />)}
      </span>
      <span className="pk-legend">
        {legend.map((p) => <span key={p.label}><i className={`dot ${p.className}`} />{p.label} <b>{p.display ?? hm(p.minutes)}</b></span>)}
        {extra}
      </span>
    </>
  )
}

/** Barra de avance: lo hecho frente a lo previsto (sin pasar del 100 %). */
export function Progress({ done, goal }: { done: number; goal: number }) {
  return <span className="pk-progress" aria-hidden="true"><span style={{ width: `${goal > 0 ? Math.min(100, (done / goal) * 100) : 0}%` }} /></span>
}

