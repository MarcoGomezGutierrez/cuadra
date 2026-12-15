import { type FormEvent, type ReactNode, useState } from 'react'
import { api } from './api'
import { hm } from './format'
import { t } from './i18n'
import { Alert } from './ui'

export const signed = (minutes: number) => `${minutes > 0 ? '+' : ''}${hm(minutes)}`

/** "4h 10m", "4:10", "45m" o "4,5", con signo opcional → minutos. null si no se entiende. */
export function signedMinutes(text: string): number | null {
  const value = text.trim().toLowerCase().replace(',', '.')
  const sign = value.startsWith('-') ? -1 : 1
  const body = value.replace(/^[+-]\s*/, '')
  let m = body.match(/^(\d{1,3})\s*[:h]\s*(?:([0-5]?\d)\s*m?)?$/)
  if (m) return sign * (Number(m[1]) * 60 + Number(m[2] || 0))
  m = body.match(/^(\d{1,4})\s*m$/)
  if (m) return sign * Number(m[1])
  return /^\d{1,3}(\.\d+)?$/.test(body) ? sign * Math.round(Number(body) * 60) : null
}

/** Un importe que se puede aplicar de un clic: lo que cuadra el mes, lo que haría el otro balance... */
export type AdjustmentOption = { id: string; label: string; hint: string; minutes: number; series?: 'jira' | 'sesame' }

type Props = {
  heading?: ReactNode; options?: AdjustmentOption[]
  month: string; adjustment: number; note: string; proposed: number
  /** Ruta que guarda el ajuste de ese mes, p. ej. /planning/balance-adjustments */
  endpoint: string; help: string; reasonExample: string
  onDone: () => Promise<void>; onCancel: () => void
}

/** Formulario para corregir un mes a mano (horas mal imputadas, pausas…). Con 0 se quita el ajuste. */
export default function AdjustmentForm({ heading, options = [], month, adjustment, note, proposed, endpoint, help, reasonExample, onDone, onCancel }: Props) {
  const w = t.workday
  const [amount, setAmount] = useState(adjustment || proposed ? signed(adjustment || proposed) : '')
  const [reason, setReason] = useState(note)
  const [error, setError] = useState('')

  async function save(minutes: number | null, text: string) {
    if (minutes === null) return setError(w.invalid)
    try {
      await api(`${endpoint}/${month}`, 'PUT', { minutes, note: text })
      await onDone()
    } catch (e) {
      setError((e as Error).message)
    }
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    void save(signedMinutes(amount), reason)
  }

  return (
    <div className="adj">
      {heading && <h4 className="adj-heading">{heading}</h4>}
      {options.length > 0 && (
        <div className="adj-options" role="group" aria-label={w.quickAmounts}>
          {options.map((o) => (
            <button key={o.id} type="button" className={`adj-option ${o.series ?? ''}${signedMinutes(amount) === o.minutes ? ' on' : ''}`}
              onClick={() => { setError(''); setAmount(signed(o.minutes)) }}>
              <span>{o.label}</span><strong>{signed(o.minutes)}</strong><small>{o.hint}</small>
            </button>
          ))}
        </div>
      )}
      <form className="row" onSubmit={submit}>
        <label>{w.amount}
          <input className="short" autoFocus value={amount} placeholder="4h 10m" onChange={(e) => { setError(''); setAmount(e.target.value) }} />
        </label>
        <label className="grow">{w.reason}
          <input value={reason} maxLength={200} placeholder={reasonExample} onChange={(e) => setReason(e.target.value)} />
        </label>
        <button className="primary" type="submit">{w.save}</button>
        {adjustment !== 0 && <button type="button" onClick={() => void save(0, '')}>{w.remove}</button>}
        <button type="button" onClick={onCancel}>{w.cancel}</button>
      </form>
      <small className="muted">{help}</small>
      <Alert>{error}</Alert>
    </div>
  )
}
