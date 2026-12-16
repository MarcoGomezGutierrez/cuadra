import { Fragment, useState } from 'react'
import { Link } from 'react-router-dom'
import type { WorkdayBalance } from './api'
import AdjustmentForm, { type AdjustmentOption, signed } from './AdjustmentForm'
import { hm, longDate, parse } from './format'
import { t } from './i18n'
import MismatchList from './MismatchList'
import { Modal } from './ui'

/** A partir de aquí no tiene sentido proponer compensarlo en lo que queda de semana. */
const MAX_PER_DAY = 120

type Series = 'jira' | 'sesame'
type Editing = { month: string; series: Series }
type Side = { difference: number; adjustment: number }

/** Atajos de importe para ajustar un mes: cuadrarlo, igualarlo con el otro balance o copiar el ajuste del otro. */
function quickOptions(own: Side, other: Side | undefined, series: Series): AdjustmentOption[] {
  const b = t.balanceDialog
  const otherSeries: Series = series === 'jira' ? 'sesame' : 'jira'
  const otherName = series === 'jira' ? b.sesameName : b.jiraName
  const options: AdjustmentOption[] = [{ id: 'square', label: b.optSquare, hint: b.optSquareHint, minutes: -own.difference }]
  if (other) {
    options.push({ id: 'match', label: b.optMatch(otherName), hint: b.optMatchHint(otherName), minutes: other.difference - own.difference, series: otherSeries })
    if (other.adjustment !== 0) options.push({ id: 'copy', label: b.optCopy(otherName), hint: b.optCopyHint(otherName), minutes: other.adjustment, series: otherSeries })
  }
  return options.filter((o, i) => o.minutes !== 0 && options.findIndex((x) => x.minutes === o.minutes) === i)
}

const tone = (minutes: number) => (minutes < 0 ? 'tone-under' : 'tone-ok')

/** Consejo para dejar el balance de la jornada a cero en lo que queda de semana. */
function advice(data: WorkdayBalance): string {
  const w = t.workday
  if (data.balance === 0) return w.even
  if (data.per_day === null) return ''
  const perDay = hm(Math.abs(data.per_day))
  if (Math.abs(data.per_day) > MAX_PER_DAY) return w.tooMuch(perDay, data.next_week)
  return data.balance < 0 ? w.more(perDay, data.days_left, data.next_week) : w.less(perDay, data.days_left, data.next_week)
}

/** Una celda con dos mitades, una encima de otra: arriba lo de Jira (jornada) y abajo lo de Sesame, cada una con su color. */
function Stack({ jira, sesame }: { jira: React.ReactNode; sesame?: React.ReactNode }) {
  return (
    <div className="bal-stack">
      <div className="bal-half jira">{jira}</div>
      {sesame !== undefined && <div className="bal-half sesame">{sesame}</div>}
    </div>
  )
}

/** Los balances en una sola ventana: Jira frente a la jornada y, si hay fichajes validados, Jira frente a Sesame. */
export default function BalanceDialog({ data, onChange, onClose }: { data: WorkdayBalance; onChange: () => Promise<void>; onClose: () => void }) {
  const w = t.workday
  const b = t.balanceDialog
  const sesame = data.sesame
  const [editing, setEditing] = useState<Editing | null>(null)
  const bySesame = new Map(sesame?.months.map((m) => [m.month, m]))
  const done = async () => { setEditing(null); await onChange() }
  const adjust = (month: string, series: Series, name: string) => (
    <button type="button" className="mini" onClick={() => setEditing({ month, series })} aria-label={w.adjustMonth(name)}>{w.adjust}</button>
  )

  const clockworkHint = sesame && !sesame.clockwork_url && sesame.mismatches.length > 0
    ? <p className="muted small foot-hint">{t.sesameCheck.clockworkHint} <Link to="/configuracion/planificacion">{t.sesameCheck.configure}</Link></p>
    : undefined

  return (
    <Modal title={b.title} close={t.common.close} onClose={onClose} extra={clockworkHint}>
      <div className="bal-summary">
        <section className="bal-block jira">
          <h3><i className="dot jira" />{b.jiraTitle}</h3>
          <p><strong className={`big ${tone(data.balance)}`}>{signed(data.balance)}</strong>{' '}
            {data.balance < 0 ? w.owed(hm(Math.abs(data.balance))) : data.balance > 0 ? w.surplus(hm(Math.abs(data.balance))) : ''}</p>
          <p className="small">{advice(data)}</p>
          <p className="muted small">{w.period(longDate(data.since), longDate(data.until), hm(data.logged), hm(data.capacity))}</p>
          {data.adjustment !== 0 && <p className="muted small">{w.includes(signed(data.adjustment))}</p>}
        </section>
        {sesame && (
          <section className="bal-block sesame">
            <h3><i className="dot sesame" />{b.sesameTitle}</h3>
            <p><strong className={`big ${tone(sesame.balance)}`}>{signed(sesame.balance)}</strong>{' '}
              {sesame.balance === 0 ? t.sesameCheck.even : sesame.balance < 0 ? t.sesameCheck.missing(hm(Math.abs(sesame.balance))) : t.sesameCheck.extra(hm(sesame.balance))}</p>
            <p className="muted small">{t.sesameCheck.period(sesame.months.length, longDate(`${sesame.months[0].month}-01`))}</p>
            {sesame.adjustment !== 0 && <p className="muted small">{w.includes(signed(sesame.adjustment))}</p>}
          </section>
        )}
      </div>

      <div className="scroll">
        <table className="bal-table">
          <thead>
            <tr>
              <th>{w.month}</th><th>{w.working}</th><th className="col-jira">{t.sesameCheck.jira}</th>
              {sesame && <th className="col-sesame">{t.sesameCheck.sesame}</th>}
              <th>{w.difference}</th><th>{w.adjustment}</th><th>{w.running}</th>
            </tr>
          </thead>
          <tbody>
            {data.months.map((m) => {
              const name = parse(`${m.month}-01`).toLocaleDateString(t.locale, { month: 'long' })
              const s = bySesame.get(m.month)
              return (
                <Fragment key={m.month}>
                  <tr>
                    <td>{name}</td>
                    <td>{hm(m.capacity)}</td>
                    <td className="col-jira">{hm(m.logged)}</td>
                    {sesame && <td className="col-sesame">{s ? hm(s.sesame) : <span className="muted" title={b.noSesame}>—</span>}</td>}
                    <td><Stack
                      jira={<span className={tone(m.difference)} title={b.vsJornada}>{signed(m.difference)}</span>}
                      sesame={sesame && (s ? <span className={tone(s.difference)} title={b.vsSesame}>{signed(s.difference)}</span> : <span className="muted" title={b.noSesame}>—</span>)} /></td>
                    <td><Stack
                      jira={<><span title={m.note}>{m.adjustment ? signed(m.adjustment) : '—'}</span>{adjust(m.month, 'jira', name)}</>}
                      sesame={sesame && (s ? <><span title={s.note}>{s.adjustment ? signed(s.adjustment) : '—'}</span>{adjust(m.month, 'sesame', name)}</> : <span className="muted">—</span>)} /></td>
                    <td><Stack
                      jira={<span className={tone(m.balance)}>{signed(m.balance)}</span>}
                      sesame={sesame && (s ? <span className={tone(s.balance)}>{signed(s.balance)}</span> : <span className="muted">—</span>)} /></td>
                  </tr>
                  {editing?.month === m.month && (
                    <tr><td colSpan={sesame ? 7 : 6}>
                      {editing.series === 'jira'
                        ? <AdjustmentForm heading={<><i className="dot jira" />{b.adjusting(name, b.jiraTitle)}</>} options={quickOptions(m, s, 'jira')} month={m.month} adjustment={m.adjustment} note={m.note} proposed={m.difference < 0 ? -m.difference : 0}
                            endpoint="/planning/balance-adjustments" help={w.help} reasonExample={w.reasonExample} onDone={done} onCancel={() => setEditing(null)} />
                        : s && <AdjustmentForm heading={<><i className="dot sesame" />{b.adjusting(name, b.sesameTitle)}</>} options={quickOptions(s, m, 'sesame')} month={m.month} adjustment={s.adjustment} note={s.note} proposed={s.difference < 0 ? -s.difference : 0}
                            endpoint="/planning/sesame-adjustments" help={t.sesameCheck.adjustHelp} reasonExample={t.sesameCheck.reasonExample} onDone={done} onCancel={() => setEditing(null)} />}
                    </td></tr>
                  )}
                </Fragment>
              )
            })}
          </tbody>
        </table>
      </div>
      {sesame && <p className="bal-legend small muted"><span><i className="dot jira" />{b.vsJornada}</span><span><i className="dot sesame" />{b.vsSesame}</span></p>}

      {sesame && <MismatchList data={sesame} />}
    </Modal>
  )
}
