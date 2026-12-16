import { type AttendanceMonth } from '../api'
import { hm } from '../format'
import { t } from '../i18n'
import { signed } from './AttendanceMonth'

type Props = { year: number; month: number; row: AttendanceMonth | undefined; update: boolean; selected: boolean; onSelect: () => void }

const monthLabel = (year: number, month: number) => new Date(year, month - 1, 1).toLocaleDateString(t.locale, { month: 'long' })

// Tarjeta de un mes: de un vistazo cuánto se trabajó, el saldo y el reparto presencial / teletrabajo.
export default function MonthTile({ year, month, row, update, selected, onSelect }: Props) {
  const name = monthLabel(year, month)
  if (!row) {
    return <div className="mtile empty" aria-label={name}><span className="mtile-name">{name}</span><span className="muted small">{t.attendance.emptyMonth}</span></div>
  }
  const draft = row.status === 'draft'
  const worked = Math.min(row.worked / Math.max(row.theoretical, 1), 1)
  const split = Math.max(row.onsite + row.telework + row.possible_telework, 1)
  const percent = split > 1 ? Math.round(((row.telework + row.possible_telework) / split) * 100) : null // el posible cuenta como teletrabajo, como en la página de Teletrabajo
  const width = (minutes: number) => ({ width: `${(minutes / split) * 100}%` })
  return (
    <button type="button" className={`mtile ${draft ? 'draft' : 'validated'}${selected ? ' selected' : ''}${row.pending_days > 0 ? ' pending' : ''}`} aria-pressed={selected} onClick={onSelect}>
      <span className="mtile-head">
        <span className="mtile-name">{name}</span>
        <span className="mtile-badges">
          <span className={`badge ${draft ? 'under' : 'ok'}`}>{t.attendance.status[row.status]}</span>
          {update && draft && <span className="badge none">{t.attendance.update}</span>}
        </span>
      </span>
      <span className="mtile-main">
        <strong>{hm(row.worked)}</strong><span className="muted small"> {t.attendance.of(hm(row.theoretical))}</span>
      </span>
      <span className="mtile-bar" role="img" aria-label={`${hm(row.worked)} / ${hm(row.theoretical)}`}><span style={{ width: `${worked * 100}%` }} /></span>
      <span className="mtile-row">
        <span className="muted small">{t.attendance.balance}</span>
        <strong className={row.balance < 0 ? 'tone-under' : 'tone-ok'}>{signed(row.balance)}</strong>
      </span>
      <span className="mtile-split" role="img" aria-label={`${t.attendance.onsite} ${hm(row.onsite)} · ${t.attendance.telework} ${hm(row.telework)}`}>
        <span className="onsite" style={width(row.onsite)} /><span className="telework" style={width(row.telework)} /><span className="unknown" style={width(row.possible_telework)} />
      </span>
      <span className="mtile-legend small">
        <span title={t.attendance.onsiteTip(hm(row.onsite))}><i className="dot onsite" /> {hm(row.onsite)}</span>
        <span title={t.attendance.teleworkTip(hm(row.telework), hm(row.possible_telework))}><i className="dot telework" /> {hm(row.telework + row.possible_telework)}</span>
        {percent !== null && <span className="mtile-pct" title={t.attendance.percentTip(percent)}>{percent} %</span>}
      </span>
      {row.unclassified_days > 0 && <span className="muted small" title={t.attendance.unclassifiedHelp}>{t.attendance.unclassifiedBadge(row.unclassified_days)}</span>}
      {row.pending_days > 0 && <span className="mtile-warn small">⚠ {t.attendance.pendingBadge(row.pending_days)}</span>}
    </button>
  )
}
