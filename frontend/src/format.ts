import { t } from './i18n'

export function hm(minutes: number): string {
  const total = Math.round(Math.abs(minutes))
  const h = Math.floor(total / 60)
  const m = total % 60
  const text = h && m ? `${h}h ${m}m` : h ? `${h}h` : `${m}m`
  return minutes < 0 && total ? `-${text}` : text
}

export const iso = (d: Date) =>
  `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
export const parse = (s: string) => new Date(`${s}T12:00:00`)
export const shiftDays = (s: string, n: number) => {
  const d = parse(s)
  d.setDate(d.getDate() + n)
  return iso(d)
}
export const shortDate = (s: string) => parse(s).toLocaleDateString(t.locale, { day: 'numeric', month: 'short' })
export const longDate = (s: string) => parse(s).toLocaleDateString(t.locale, { day: 'numeric', month: 'short', year: 'numeric' })

/** "8:45", "8h 45m", "8,5" o "7" → minutos. Devuelve null si no se entiende. */
export function toMinutes(text: string): number | null {
  const t = text.trim().toLowerCase().replace(',', '.')
  let m = t.match(/^(\d{1,2})\s*(?::|h)\s*(\d{1,2})?\s*m?$/)
  if (m) return Number(m[1]) * 60 + Number(m[2] || 0)
  m = t.match(/^\d{1,2}(\.\d+)?$/)
  return m ? Math.round(Number(t) * 60) : null
}
export const clock = (minutes: number) => `${Math.floor(minutes / 60)}:${String(minutes % 60).padStart(2, '0')}`
