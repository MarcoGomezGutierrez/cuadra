import { type FormEvent, useState } from 'react'
import { api, type Telework } from '../api'
import { longDate } from '../format'
import { t } from '../i18n'
import { Alert, useLoad } from '../ui'

/** Pestaña «Teletrabajo» de Configuración: fases del objetivo y márgenes. La página Teletrabajo solo informa. */
export default function TeleworkTab({ notify }: { notify: (kind: 'error' | 'success', text: string) => void }) {
  const { data, error, setData } = useLoad(() => api<Telework>('/telework'), [])
  const [phase, setPhase] = useState({ start_date: '', end_date: '', percent: 30, window_months: 3 })
  const [limits, setLimits] = useState<Telework['thresholds'] | null>(null)
  const [editing, setEditing] = useState<{ id: number; start_date: string; end_date: string; percent: number; window_months: number } | null>(null)
  const w = t.telework

  async function run(action: () => Promise<Telework>, after?: () => void) {
    try {
      setData(await action())
      after?.()
      notify('success', t.common.saved)
    } catch (e) {
      notify('error', (e as Error).message)
    }
  }

  const addPhase = (e: FormEvent) => {
    e.preventDefault()
    void run(() => api<Telework>('/telework/phases', 'POST', { ...phase, end_date: phase.end_date || null }),
      () => setPhase({ ...phase, start_date: '', end_date: '' }))
  }
  const startEdit = (p: Telework['phases'][number]) => setEditing({ id: p.id, start_date: p.start_date, end_date: p.end_date ?? '', percent: p.percent, window_months: p.window_months })
  const saveEdit = () => {
    if (!editing) return
    const { id, ...body } = editing
    void run(() => api<Telework>(`/telework/phases/${id}`, 'PUT', { ...body, end_date: body.end_date || null }), () => setEditing(null))
  }
  const th = limits ?? data?.thresholds

  return (
    <>
      <Alert>{error}</Alert>
      {data && (
        <>
          <section className="card stack">
            <h2>{w.phases}</h2>
            <p className="muted small">{data.default_phase ? w.defaultPhase : w.phasesHelp}</p>
            {data.phases.length > 0 && (
              <div className="scroll"><table>
                <thead><tr><th>{t.common.from}</th><th>{t.common.to}</th><th>{w.target}</th><th>{w.windowTitle}</th><th /></tr></thead>
                <tbody>{data.phases.map((p) => editing?.id === p.id ? (
                  <tr key={p.id}>
                    <td><input type="date" value={editing.start_date} onChange={(e) => setEditing({ ...editing, start_date: e.target.value })} required /></td>
                    <td><input type="date" value={editing.end_date} onChange={(e) => setEditing({ ...editing, end_date: e.target.value })} /></td>
                    <td><input className="short" type="number" min={0} max={100} step="any" value={editing.percent} onChange={(e) => setEditing({ ...editing, percent: Number(e.target.value) })} /></td>
                    <td><input className="short" type="number" min={1} max={12} value={editing.window_months} onChange={(e) => setEditing({ ...editing, window_months: Number(e.target.value) })} /></td>
                    <td className="row-actions"><button className="primary" onClick={saveEdit}>{t.common.save}</button><button onClick={() => setEditing(null)}>{t.common.cancel}</button></td>
                  </tr>
                ) : (
                  <tr key={p.id}><td>{longDate(p.start_date)}</td><td>{p.end_date ? longDate(p.end_date) : w.open}</td><td>{p.percent} %</td>
                    <td>{w.months(p.window_months)}</td>
                    <td className="row-actions"><button onClick={() => startEdit(p)}>{t.common.edit}</button><button onClick={() => void run(() => api<Telework>(`/telework/phases/${p.id}`, 'DELETE'))}>{t.common.remove}</button></td></tr>
                ))}</tbody>
              </table></div>
            )}
            <h3>{w.addPhase}</h3>
            <form className="row" onSubmit={addPhase}>
              <label>{t.common.from}<input type="date" title={w.fieldHelp.from} value={phase.start_date} onChange={(e) => setPhase({ ...phase, start_date: e.target.value })} required /></label>
              <label>{t.common.to}<input type="date" title={w.fieldHelp.to} value={phase.end_date} onChange={(e) => setPhase({ ...phase, end_date: e.target.value })} /></label>
              <label>{w.target} (%)<input type="number" title={w.fieldHelp.target} min={0} max={100} step="any" value={phase.percent} onChange={(e) => setPhase({ ...phase, percent: Number(e.target.value) })} required /></label>
              <label>{w.windowTitle}<input type="number" title={w.fieldHelp.window} min={1} max={12} value={phase.window_months} onChange={(e) => setPhase({ ...phase, window_months: Number(e.target.value) })} required /></label>
              <button className="primary">{t.common.add}</button>
            </form>
            <ul className="muted small help-list">
              <li>{w.fieldHelp.from} {w.fieldHelp.to}</li>
              <li>{w.fieldHelp.target}</li>
              <li>{w.fieldHelp.window}</li>
            </ul>
          </section>
          {th && (
            <section className="card stack">
              <h2>{w.thresholds}</h2>
              <p className="muted small">{w.thresholdsHelp}</p>
              <form className="row" onSubmit={(e) => { e.preventDefault(); void run(() => api<Telework>('/telework/thresholds', 'PUT', th), () => setLimits(null)) }}>
                <label>{w.amberMargin}<input type="number" min={0} max={100} step="any" value={th.amber_margin} onChange={(e) => setLimits({ ...th, amber_margin: Number(e.target.value) })} /></label>
                <label>{w.lowTarget}<input type="number" min={0} max={100} step="any" value={th.low_target_above} onChange={(e) => setLimits({ ...th, low_target_above: Number(e.target.value) })} /></label>
                <label>{w.lowGap}<input type="number" min={0} max={100} step="any" value={th.low_gap} onChange={(e) => setLimits({ ...th, low_gap: Number(e.target.value) })} /></label>
                <button className="primary">{t.common.save}</button>
              </form>
            </section>
          )}
        </>
      )}
    </>
  )
}
