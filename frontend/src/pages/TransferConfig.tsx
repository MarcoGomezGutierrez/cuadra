import { useEffect, useRef, useState } from 'react'
import { api, type Settings, type TransferResult, type TransferSummary } from '../api'
import { iso } from '../format'
import { setLanguage, t } from '../i18n'
import { applyTheme } from '../theme'
import { ConfirmDialog } from '../ui'

type Notify = (kind: 'error' | 'success', text: string) => void
type Mode = 'merge' | 'replace'

const ROWS = ['projects', 'special_periods', 'days_off', 'telework_phases', 'attendance_months', 'worklogs', 'settings'] as const

function Export({ notify }: { notify: Notify }) {
  const x = t.config.transfer
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)

  async function run() {
    setBusy(true)
    try {
      const file = await api<unknown>('/transfer/export', 'POST', { password })
      const link = document.createElement('a')
      link.href = URL.createObjectURL(new Blob([JSON.stringify(file)], { type: 'application/json' }))
      link.download = `cuadra-${iso(new Date())}.json`
      link.click()
      URL.revokeObjectURL(link.href)
      notify('success', password ? x.exported : x.exportedNoSecrets)
    } catch (e) {
      notify('error', (e as Error).message)
    }
    setBusy(false)
  }

  return (
    <form className="card stack" onSubmit={(e) => { e.preventDefault(); void run() }}>
      <h2>{x.exportTitle}</h2>
      <p className="muted small">{x.exportHelp}</p>
      <label>{x.password}<input type="password" minLength={8} value={password} autoComplete="new-password" onChange={(e) => setPassword(e.target.value)} /></label>
      <p className="muted small">{password ? x.passwordSet : x.passwordEmpty}</p>
      <button className="primary" disabled={busy}>{busy ? x.exporting : x.export}</button>
    </form>
  )
}

function Import({ onChange, notify }: { onChange: (s: Settings) => void; notify: Notify }) {
  const x = t.config.transfer
  const input = useRef<HTMLInputElement>(null)
  const [content, setContent] = useState('')
  const [name, setName] = useState('')
  const [password, setPassword] = useState('')
  const [summary, setSummary] = useState<TransferSummary | null>(null)
  const [mode, setMode] = useState<Mode>('merge')
  const [busy, setBusy] = useState(false)
  const [asking, setAsking] = useState(false)
  const [mark, setMark] = useState<'ok' | 'bad' | null>(null)
  useEffect(() => {
    if (!mark) return
    const timer = window.setTimeout(() => setMark(null), 3500)
    return () => window.clearTimeout(timer)
  }, [mark])

  function reset() {
    setMark(null)
    setContent('')
    setName('')
    setPassword('')
    setSummary(null)
    if (input.current) input.current.value = ''
  }

  async function analyze(text = content, secret = password) {
    setBusy(true)
    try {
      setSummary(await api<TransferSummary>('/transfer/inspect', 'POST', { content: text, password: secret }))
    } catch (e) {
      setSummary(null)
      notify('error', (e as Error).message)
    }
    setBusy(false)
  }

  /** Comprueba la contraseña del archivo y lo dice con una marca pasajera; el resumen se queda donde estaba. */
  async function checkPassword() {
    setBusy(true)
    try {
      setSummary(await api<TransferSummary>('/transfer/inspect', 'POST', { content, password }))
      setMark('ok')
    } catch {
      setMark('bad')
    }
    setBusy(false)
  }

  async function pick(file: File | undefined) {
    if (!file) return
    const text = await file.text()
    setContent(text)
    setName(file.name)
    setPassword('')
    await analyze(text, '')
  }

  async function run() {
    setAsking(false)
    setBusy(true)
    try {
      const result = await api<TransferResult>('/transfer/import', 'POST', { content, password, mode })
      const fresh = await api<Settings>('/settings')
      onChange(fresh)
      applyTheme(fresh.preferences)
      if (fresh.preferences.language) setLanguage(fresh.preferences.language)
      const added = Object.values(result.added).reduce((sum, n) => sum + n, 0)
      notify('success', mode === 'replace' ? x.doneReplace(added) : x.doneMerge(added))
      reset()
    } catch (e) {
      notify('error', (e as Error).message)
    }
    setBusy(false)
  }

  const needsPassword = summary?.has_secrets && !summary.secrets_opened
  return (
    <section className="card stack">
      <h2>{x.importTitle}</h2>
      <p className="muted small">{x.importHelp}</p>
      <label>{x.file}<input ref={input} type="file" accept=".json,application/json" onChange={(e) => void pick(e.target.files?.[0])} /></label>
      {summary && (
        <>
          <p className="small muted">{x.fileInfo(name, summary.exported_at.slice(0, 10), summary.app_version)}</p>
          {summary.has_secrets && (
            <form className="row password-check" onSubmit={(e) => { e.preventDefault(); void checkPassword() }}>
              <label className="grow">{x.filePassword}
                <span className="input-mark">
                  <input type="password" value={password} autoComplete="off" onChange={(e) => { setPassword(e.target.value); setMark(null) }} />
                  <span className={`check-mark ${mark ?? ''}`} role="status" aria-live="polite" aria-label={mark === 'ok' ? x.passwordOk : mark === 'bad' ? x.passwordBad : undefined} title={mark === 'ok' ? x.passwordOk : mark === 'bad' ? x.passwordBad : undefined}>
                    {mark === 'ok' && '✓'}
                    {mark === 'bad' && '✗'}
                  </span>
                </span>
              </label>
              <button disabled={busy || !password}>{x.check}</button>
            </form>
          )}
          {summary.has_secrets && <p className="small muted">{needsPassword ? x.secretsLocked : x.secretsOpen}</p>}
          <table>
            <thead><tr><th>{x.what}</th><th>{x.inFile}</th><th>{x.here}</th><th>{mode === 'merge' ? x.wouldAdd : x.wouldReplace}</th></tr></thead>
            <tbody>
              {ROWS.map((row) => {
                const r = summary.tables[row]
                return <tr key={row}><td>{x.rows[row]}</td><td>{r.file}</td><td>{r.current}</td><td>{mode === 'merge' ? r.added : r.file}</td></tr>
              })}
            </tbody>
          </table>
          <fieldset className="stack modes">
            <legend>{x.mode}</legend>
            {(['merge', 'replace'] as const).map((m) => (
              <label key={m} className="choice"><input type="radio" name="mode" checked={mode === m} onChange={() => setMode(m)} />
                <span><strong>{x.modes[m]}</strong><span className="muted small">{x.modesHelp[m]}</span></span></label>
            ))}
          </fieldset>
          <div className="row">
            <button className={mode === 'replace' ? 'danger' : 'primary'} disabled={busy} onClick={() => (mode === 'replace' ? setAsking(true) : void run())}>{busy ? x.importing : x.import}</button>
            <button type="button" onClick={reset}>{t.common.cancel}</button>
          </div>
        </>
      )}
      {asking && <ConfirmDialog title={x.confirmTitle} text={x.confirmText} confirm={x.confirmReplace} cancel={t.common.cancel} onCancel={() => setAsking(false)} onConfirm={() => void run()} />}
    </section>
  )
}

export default function TransferTab({ onChange, notify }: { onChange: (s: Settings) => void; notify: Notify }) {
  return (
    <div className="stack">
      <Export notify={notify} />
      <Import onChange={onChange} notify={notify} />
    </div>
  )
}
