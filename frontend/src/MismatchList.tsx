import { useState } from 'react'
import { Link } from 'react-router-dom'
import type { SesameCheck } from './api'
import { signed } from './AdjustmentForm'
import { hm, parse } from './format'
import { t } from './i18n'

const SHOWN = 8

/** Días en que lo imputado en Jira y lo fichado en Sesame difieren más que el umbral, con enlaces para revisarlos. */
export default function MismatchList({ data }: { data: SesameCheck }) {
  const s = t.sesameCheck
  const [all, setAll] = useState(false)
  const shown = all ? data.mismatches : data.mismatches.slice(0, SHOWN)
  return (
    <div className="stack">
      <h3>{s.mismatchTitle(data.mismatches.length)}</h3>
      <p className="muted small">{s.threshold(data.threshold)} <Link to="/configuracion/planificacion">{s.changeThreshold}</Link></p>
      {data.mismatches.length === 0 ? <p className="muted">{s.noMismatch}</p> : (
        <div className="scroll">
          <table>
            <thead><tr><th>{t.kpiDetail.day}</th><th>{s.jira}</th><th>{s.sesame}</th><th>{s.difference}</th><th /></tr></thead>
            <tbody>
              {shown.map((m) => (
                <tr key={m.date}>
                  <td>{parse(m.date).toLocaleDateString(t.locale, { weekday: 'short', day: 'numeric', month: 'short' })}</td>
                  <td className="col-jira">{hm(m.jira)}</td>
                  <td className="col-sesame">{hm(m.sesame)}</td>
                  <td className={m.difference < 0 ? 'tone-under' : 'tone-over'}>{signed(m.difference)}</td>
                  <td className="row-actions">
                    <Link to={`/fichajes/${m.date.slice(0, 4)}/${m.date.slice(5, 7)}`}>{s.seeAttendance}</Link>
                    {data.clockwork_url && <a href={data.clockwork_url} target="_blank" rel="noreferrer">{s.openClockwork}</a>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {data.mismatches.length > SHOWN && <button type="button" onClick={() => setAll(!all)}>{all ? s.fewer : s.all(data.mismatches.length)}</button>}
      {!data.clockwork_url && data.mismatches.length > 0 && (
        <p className="muted small">{s.clockworkHint} <Link to="/configuracion/planificacion">{s.configure}</Link></p>
      )}
    </div>
  )
}
