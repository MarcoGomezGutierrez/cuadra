import type { WorkdayBalance } from './api'
import { hm, longDate, parse } from './format'
import { t } from './i18n'

const signed = (minutes: number) => `${minutes > 0 ? '+' : ''}${hm(minutes)}`
/** A partir de aquí no tiene sentido proponer compensarlo en lo que queda de semana. */
const MAX_PER_DAY = 120

const tone = (minutes: number) => (minutes < 0 ? 'tone-under' : 'tone-ok')

/** Horas de más o de menos respecto a la jornada en lo que va de año. */
export default function WorkdayBalanceCard({ data }: { data: WorkdayBalance }) {
  const w = t.workday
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
      <p className="muted small">{w.period(longDate(data.since), longDate(data.until), hm(data.logged), hm(data.capacity))}</p>
      {data.months.length > 0 && <details>
        <summary>{w.byMonth}</summary>
        <div className="scroll">
          <table>
            <thead><tr><th>{w.month}</th><th>{w.working}</th><th>{t.common.logged}</th><th>{w.difference}</th><th>{w.running}</th></tr></thead>
            <tbody>
              {data.months.map((m) => (
                <tr key={m.month}>
                  <td>{parse(`${m.month}-01`).toLocaleDateString(t.locale, { month: 'long' })}</td>
                  <td>{hm(m.capacity)}</td>
                  <td>{hm(m.logged)}</td>
                  <td className={tone(m.difference)}>{signed(m.difference)}</td>
                  <td className={tone(m.balance)}>{signed(m.balance)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>}
    </section>
  )
}
