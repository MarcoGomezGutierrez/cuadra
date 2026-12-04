import { type FormEvent, Fragment, useState } from 'react'
import { api, type WorkdayBalance } from './api'
import { hm, longDate, parse } from './format'
import { t } from './i18n'
import { Alert } from './ui'

const signed = (minutes: number) => `${minutes > 0 ? '+' : ''}${hm(minutes)}`
/** A partir de aquí no tiene sentido proponer compensarlo en lo que queda de semana. */
const MAX_PER_DAY = 120

const tone = (minutes: number) => (minutes < 0 ? 'tone-under' : 'tone-ok')

/** "4h 10m", "4:10", "45m" o "4,5", con signo opcional → minutos. null si no se entiende. */
function signedMinutes(text: string): number | null {
  const value = text.trim().toLowerCase().replace(',', '.')
  const sign = value.startsWith('-') ? -1 : 1
  const body = value.replace(/^[+-]\s*/, '')
  let m = body.match(/^(\d{1,3})\s*[:h]\s*(?:([0-5]?\d)\s*m?)?$/)
  if (m) return sign * (Number(m[1]) * 60 + Number(m[2] || 0))
  m = body.match(/^(\d{1,4})\s*m$/)
  if (m) return sign * Number(m[1])
  return /^\d{1,3}(\.\d+)?$/.test(body) ? sign * Math.round(Number(body) * 60) : null
}

type Draft = { month: string; amount: string; note: string }

/** Horas de más o de menos respecto a la jornada en lo que va de año. */
export default function WorkdayBalanceCard({ data, onChange }: { data: WorkdayBalance; onChange: () => Promise<void> }) {
  const w = t.workday
  const [draft, setDraft] = useState<Draft | null>(null)
  const [error, setError] = useState('')

  function edit(m: WorkdayBalance['months'][number]) {
    // Sin ajuste previo se propone justo lo que falta para cuadrar el mes.
    const proposed = m.adjustment || (m.difference < 0 ? -m.difference : 0)
    setError('')
    setDraft({ month: m.month, amount: proposed ? signed(proposed) : '', note: m.note })
  }

  async function save(month: string, minutes: number | null, note: string) {
    if (minutes === null) return setError(w.invalid)
    try {
      await api(`/planning/balance-adjustments/${month}`, 'PUT', { minutes, note })
      setDraft(null)
      setError('')
      await onChange()
    } catch (e) {
      setError((e as Error).message)
    }
  }

  function submit(event: FormEvent) {
    event.preventDefault()
    if (draft) void save(draft.month, signedMinutes(draft.amount), draft.note)
  }

  const amount = hm(Math.abs(data.balance))
  const advice = data.balance === 0 ? w.even
    : data.per_day === null ? ''
    : Math.abs(data.per_day) > MAX_PER_DAY ? w.tooMuch(hm(Math.abs(data.per_day)), data.next_week)
    : data.balance < 0 ? w.more(hm(Math.abs(data.per_day)), data.days_left, data.next_week)
    : w.less(hm(Math.abs(data.per_day)), data.days_left, data.next_week)
  return (
    <section className="card">
      <h2>{w.title}</h2>
      <p>
        <strong className={`big ${tone(data.balance)}`}>{signed(data.balance)}</strong>{' '}
        {data.balance < 0 ? w.owed(amount) : data.balance > 0 ? w.surplus(amount) : ''}
      </p>
      <p>{advice}</p>
      {data.adjustment !== 0 && <p className="muted small">{w.includes(signed(data.adjustment))}</p>}
      <p className="muted small">{w.period(longDate(data.since), longDate(data.until), hm(data.logged), hm(data.capacity))}</p>
      {data.months.length > 0 && <details>
        <summary>{w.byMonth}</summary>
        <div className="scroll">
          <table>
            <thead><tr><th>{w.month}</th><th>{w.working}</th><th>{t.common.logged}</th><th>{w.difference}</th><th>{w.adjustment}</th><th>{w.running}</th><th /></tr></thead>
            <tbody>
              {data.months.map((m) => {
                const name = parse(`${m.month}-01`).toLocaleDateString(t.locale, { month: 'long' })
                return (
                  <Fragment key={m.month}>
                    <tr>
                      <td>{name}</td>
                      <td>{hm(m.capacity)}</td>
                      <td>{hm(m.logged)}</td>
                      <td className={tone(m.difference)}>{signed(m.difference)}</td>
                      <td title={m.note}>{m.adjustment ? signed(m.adjustment) : '—'}{m.note && <small className="muted note">{m.note}</small>}</td>
                      <td className={tone(m.balance)}>{signed(m.balance)}</td>
                      <td><button onClick={() => edit(m)} aria-label={w.adjustMonth(name)}>{w.adjust}</button></td>
                    </tr>
                    {draft?.month === m.month && <tr>
                      <td colSpan={7}>
                        <form className="row" onSubmit={submit}>
                          <label>{w.amount}
                            <input className="short" autoFocus value={draft.amount} placeholder="4h 10m"
                              onChange={(e) => { setError(''); setDraft({ ...draft, amount: e.target.value }) }} />
                          </label>
                          <label className="grow">{w.reason}
                            <input value={draft.note} maxLength={200} placeholder={w.reasonExample}
                              onChange={(e) => setDraft({ ...draft, note: e.target.value })} />
                          </label>
                          <button className="primary" type="submit">{w.save}</button>
                          {m.adjustment !== 0 && <button type="button" onClick={() => void save(m.month, 0, '')}>{w.remove}</button>}
                          <button type="button" onClick={() => { setDraft(null); setError('') }}>{w.cancel}</button>
                        </form>
                        <small className="muted">{w.help}</small>
                        <Alert>{error}</Alert>
                      </td>
                    </tr>}
                  </Fragment>
                )
              })}
            </tbody>
          </table>
        </div>
      </details>}
    </section>
  )
}
