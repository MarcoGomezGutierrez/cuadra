import { useEffect, useRef, useState } from 'react'
import { iso, longDate, parse } from './format'
import { t } from './i18n'
import { monthName } from './pages/AttendanceMonth'
import { useEscape } from './ui'

export type PeriodMode = 'week' | 'month' | 'quarter' | 'year'

const addDays = (d: Date, n: number) => new Date(d.getFullYear(), d.getMonth(), d.getDate() + n)

// Rango que cubre un periodo alrededor de una fecha: la semana (lunes a domingo), el mes o el trimestre.
export function periodRange(mode: PeriodMode, anchor: Date): [Date, Date] {
  const y = anchor.getFullYear()
  const m = anchor.getMonth()
  if (mode === 'week') {
    const monday = addDays(anchor, -((anchor.getDay() + 6) % 7))
    return [monday, addDays(monday, 6)]
  }
  if (mode === 'month') return [new Date(y, m, 1), new Date(y, m + 1, 0)]
  if (mode === 'year') return [new Date(y, 0, 1), new Date(y, 11, 31)]
  const q = Math.floor(m / 3) * 3
  return [new Date(y, q, 1), new Date(y, q + 3, 0)]
}

const MONTHS_PER_STEP = { month: 1, quarter: 3, year: 12 }
export const shift = (mode: PeriodMode, anchor: Date, dir: number) =>
  mode === 'week' ? addDays(anchor, 7 * dir) : new Date(anchor.getFullYear(), anchor.getMonth() + MONTHS_PER_STEP[mode] * dir, 1)

export function periodTitle(mode: PeriodMode, from: Date, to: Date): string {
  if (mode === 'month') return monthName(iso(from).slice(0, 7)).replace(/^./, (c) => c.toLocaleUpperCase(t.locale))
  if (mode === 'year') return String(from.getFullYear())
  if (mode === 'quarter') return t.telework.period.quarter(Math.floor(from.getMonth() / 3) + 1, from.getFullYear())
  return `${longDate(iso(from))} – ${longDate(iso(to))}`
}

const YEARS_SHOWN = 12

// Título del periodo que se puede pulsar para saltar a otro sin dar muchos clics con las flechas.
function TitlePicker({ mode, anchor, label, onPick }: { mode: PeriodMode; anchor: Date; label: string; onPick: (d: Date) => void }) {
  const p = t.telework.period
  const [open, setOpen] = useState(false)
  const [year, setYear] = useState(anchor.getFullYear())
  const box = useRef<HTMLDivElement>(null)
  useEscape(() => setOpen(false))
  useEffect(() => { if (open) setYear(anchor.getFullYear()) }, [open, anchor])
  useEffect(() => {
    const away = (e: MouseEvent) => { if (box.current && !box.current.contains(e.target as Node)) setOpen(false) }
    document.addEventListener('mousedown', away)
    return () => document.removeEventListener('mousedown', away)
  }, [])
  const pick = (d: Date) => { setOpen(false); onPick(d) }
  const first = year - (year % YEARS_SHOWN)
  const step = mode === 'year' ? YEARS_SHOWN : 1
  const pickerTitle = mode === 'year' ? `${first} – ${first + YEARS_SHOWN - 1}` : String(year)
  return (
    <div className="range-picker" ref={box}>
      <button type="button" className="range-title" aria-haspopup="dialog" aria-expanded={open} title={p.jump} onClick={() => setOpen(!open)}>{label} <span aria-hidden="true">▾</span></button>
      {open && (
        <div className="range-pop" role="dialog" aria-label={p.jump}>
          {mode === 'week' ? (
            <label>{p.pickDay}<input type="date" value={iso(anchor)} onChange={(e) => e.target.value && pick(parse(e.target.value))} /></label>
          ) : (
            <>
              <div className="range-pop-head">
                <button type="button" aria-label={t.common.previous} onClick={() => setYear(year - step)}>←</button>
                <strong>{pickerTitle}</strong>
                <button type="button" aria-label={t.common.next} onClick={() => setYear(year + step)}>→</button>
              </div>
              <div className={`range-pop-grid grid-${mode}`}>
                {mode === 'month' && Array.from({ length: 12 }, (_, m) => (
                  <button key={m} type="button" className={year === anchor.getFullYear() && m === anchor.getMonth() ? 'on' : ''} onClick={() => pick(new Date(year, m, 1))}>
                    {new Date(year, m, 1).toLocaleDateString(t.locale, { month: 'short' })}
                  </button>
                ))}
                {mode === 'quarter' && [0, 1, 2, 3].map((q) => (
                  <button key={q} type="button" className={year === anchor.getFullYear() && q === Math.floor(anchor.getMonth() / 3) ? 'on' : ''} onClick={() => pick(new Date(year, q * 3, 1))}>
                    {p.quarterShort(q + 1)}
                  </button>
                ))}
                {mode === 'year' && Array.from({ length: YEARS_SHOWN }, (_, i) => first + i).map((y) => (
                  <button key={y} type="button" className={y === anchor.getFullYear() ? 'on' : ''} onClick={() => pick(new Date(y, 0, 1))}>{y}</button>
                ))}
              </div>
            </>
          )}
        </div>
      )}
    </div>
  )
}

/** Flechas, título que abre un selector y botón de hoy: sirve para semana, mes, trimestre y año. */
export default function PeriodNav({ mode, anchor, onChange }: { mode: PeriodMode; anchor: Date; onChange: (date: Date | null) => void }) {
  const [from, to] = periodRange(mode, anchor)
  return (
    <div className="row">
      <button type="button" aria-label={t.common.previous} onClick={() => onChange(shift(mode, anchor, -1))}>←</button>
      <TitlePicker mode={mode} anchor={anchor} label={periodTitle(mode, from, to)} onPick={onChange} />
      <button type="button" aria-label={t.common.next} onClick={() => onChange(shift(mode, anchor, 1))}>→</button>
      <button type="button" onClick={() => onChange(null)}>{t.telework.period.today}</button>
    </div>
  )
}
