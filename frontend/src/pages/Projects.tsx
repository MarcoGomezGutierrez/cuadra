import { type FormEvent, useState } from 'react'
import { Link } from 'react-router-dom'
import { api, type Phase, type Project, type SourceKind } from '../api'
import { iso, longDate } from '../format'
import { t } from '../i18n'
import { Alert, Dismissible, Dot, NOTICE_SECONDS, Page, useLoad } from '../ui'

const empty = (): Project => ({
  name: '', color: '#0b5fff', active: true,
  sources: [{ kind: 'board', value: '' }],
  phases: [{ start_date: iso(new Date()), end_date: null, percent: 50 }],
})

function Editor({ initial, onClose, onSaved }: { initial: Project; onClose: () => void; onSaved: (message: string) => void }) {
  const [p, setP] = useState<Project>(structuredClone(initial))
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const setSource = (i: number, change: Partial<Project['sources'][number]>) =>
    setP({ ...p, sources: p.sources.map((s, j) => (i === j ? { ...s, ...change } : s)) })
  const setPhase = (i: number, change: Partial<Phase>) =>
    setP({ ...p, phases: p.phases.map((f, j) => (i === j ? { ...f, ...change } : f)) })

  async function save(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    try {
      const body = { ...p, sources: p.sources.filter((s) => s.value.trim()) }
      await api(p.id ? `/projects/${p.id}` : '/projects', p.id ? 'PUT' : 'POST', body)
      // Reclasifica las horas con los orígenes nuevos.
      const sync = await api<{ message: string }>('/sync', 'POST').catch((err: Error) => ({ message: t.projects.savedNoJira(err.message) }))
      onSaved(sync.message)
    } catch (err) {
      setError((err as Error).message)
      setBusy(false)
    }
  }

  function changeAllocation() {
    // Cierra la fase abierta el día anterior y abre una nueva desde hoy.
    const today = iso(new Date())
    const yesterday = new Date()
    yesterday.setDate(yesterday.getDate() - 1)
    const last = p.phases[p.phases.length - 1]
    const closed = last && !last.end_date && last.start_date < today
    setP({ ...p, phases: [...p.phases.slice(0, -1), ...(last ? [closed ? { ...last, end_date: iso(yesterday) } : last] : []), { start_date: today, end_date: null, percent: last?.percent ?? 50 }] })
  }

  return (
    <div className="overlay">
      <form className="drawer stack" onSubmit={save}>
        <div className="between"><h2>{p.id ? t.projects.editTitle : t.projects.newTitle}</h2><button type="button" onClick={onClose}>{t.common.close}</button></div>
        <div className="row">
          <label className="grow">{t.projects.name}<input value={p.name} onChange={(e) => setP({ ...p, name: e.target.value })} required /></label>
          <label>{t.projects.color}<input type="color" value={p.color} onChange={(e) => setP({ ...p, color: e.target.value })} /></label>
        </div>

        <h3>{t.projects.sourcesTitle}</h3>
        <p className="muted small">{t.projects.sourcesHelp} <Link to="/tutorial">{t.projects.howToLink}</Link></p>
        {p.sources.map((s, i) => (
          <div className="row" key={i}>
            <select value={s.kind} onChange={(e) => setSource(i, { kind: e.target.value as SourceKind })} aria-label={t.projects.sourceType}>
              {Object.entries(t.kinds).map(([key, [label]]) => <option key={key} value={key}>{label}</option>)}
            </select>
            <input className="grow" value={s.value} placeholder={t.kinds[s.kind][1]} onChange={(e) => setSource(i, { value: e.target.value })} aria-label={t.projects.sourceValue} />
            <button type="button" onClick={() => setP({ ...p, sources: p.sources.filter((_, j) => j !== i) })} aria-label={t.projects.removeSource}>✕</button>
          </div>
        ))}
        <button type="button" onClick={() => setP({ ...p, sources: [...p.sources, { kind: 'issue', value: '' }] })}>{t.projects.addSource}</button>

        <h3>{t.projects.phasesTitle}</h3>
        <p className="muted small">{t.projects.phasesHelp}</p>
        {p.phases.map((f, i) => (
          <div className="row" key={i}>
            <label>{t.common.from}<input type="date" value={f.start_date} onChange={(e) => setPhase(i, { start_date: e.target.value })} required /></label>
            <label>{t.common.to}<input type="date" value={f.end_date ?? ''} onChange={(e) => setPhase(i, { end_date: e.target.value || null })} /></label>
            <label>%<input type="number" min={1} max={100} step={0.5} value={f.percent} onChange={(e) => setPhase(i, { percent: Number(e.target.value) })} required /></label>
            <button type="button" onClick={() => setP({ ...p, phases: p.phases.filter((_, j) => j !== i) })} aria-label={t.projects.removePhase}>✕</button>
          </div>
        ))}
        <button type="button" onClick={changeAllocation}>{t.projects.changeFromToday}</button>
        <Alert>{error}</Alert>
        <button className="primary" disabled={busy}>{busy ? t.projects.saving : t.common.save}</button>
      </form>
    </div>
  )
}

export default function Projects() {
  const { data, error, reload } = useLoad(() => api<Project[]>('/projects'), [])
  const [editing, setEditing] = useState<Project | null>(null)
  const [notice, setNotice] = useState('')
  const active = data?.filter((p) => p.active) ?? []

  async function finish(p: Project) {
    if (!window.confirm(t.projects.confirmFinish(p.name))) return
    const today = iso(new Date())
    const phases = p.phases.filter((f) => f.start_date <= today).map((f) => ({ ...f, end_date: f.end_date && f.end_date < today ? f.end_date : today }))
    await api(`/projects/${p.id}`, 'PUT', { ...p, active: false, phases }).catch((e: Error) => setNotice(e.message))
    await reload()
  }
  async function remove(p: Project) {
    if (!window.confirm(t.projects.confirmDelete(p.name))) return
    await api(`/projects/${p.id}`, 'DELETE')
    await reload()
  }

  return (
    <Page title={t.projects.title} subtitle={t.projects.subtitle} actions={<button className="primary" onClick={() => setEditing(empty())}>{t.projects.new}</button>}>
      <Alert>{error}</Alert>
      {notice && <Dismissible key={notice} kind="info" seconds={NOTICE_SECONDS} onClose={() => setNotice('')}>{notice}</Dismissible>}
      <div className="cards">
        {active.map((p) => {
          const today = iso(new Date())
          const now = p.phases.find((f) => f.start_date <= today && (!f.end_date || f.end_date >= today))
          return (
            <article className="card stack" key={p.id}>
              <h2><Dot color={p.color} />{p.name}</h2>
              <p><span className="big">{now ? `${now.percent}%` : '—'}</span> <span className="muted">{now ? `${t.projects.since(longDate(now.start_date))}${now.end_date ? t.projects.until(longDate(now.end_date)) : ''}` : t.projects.noPhase}</span></p>
              <p className="muted small">{p.sources.map((s) => `${t.kinds[s.kind][0]}: ${s.value}`).join(' · ') || t.projects.noSource}</p>
              <div className="row">
                <button onClick={() => setEditing(p)}>{t.common.edit}</button>
                <button onClick={() => finish(p)}>{t.projects.finish}</button>
                <button className="danger" onClick={() => remove(p)}>{t.common.delete}</button>
              </div>
            </article>
          )
        })}
        {data && active.length === 0 && <p className="muted">{t.projects.none}</p>}
      </div>
      {editing && <Editor initial={editing} onClose={() => setEditing(null)} onSaved={(m) => { setEditing(null); setNotice(m); void reload() }} />}
    </Page>
  )
}
