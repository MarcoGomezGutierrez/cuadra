import { useRef, useState } from 'react'
import { Navigate, useNavigate, useParams } from 'react-router-dom'
import { ApiError, api, type AttendanceImport, type AttendanceLabels, type AttendanceMonth, upload } from '../api'
import MonthDetail, { monthName } from './AttendanceMonth'
import MonthTile from './AttendanceTile'
import { t } from '../i18n'
import SesameGuide from '../SesameGuide'
import { Alert, ConfirmDialog, Dismissible, DropOverlay, Modal, Page, useEscape, useFileDrop, useLoad } from '../ui'

type Outcome = { id: number; file: string; kind: 'error' | 'success' | 'info'; text: string }

/** Igual que el límite del servidor (ATTENDANCE_MAX_BYTES): los PDF no se guardan y el límite solo corta lo absurdo. */
const MAX_PDF_BYTES = 25 * 1024 * 1024

// Pregunta el año de un PDF que no lo trae en ninguna parte.
function YearDialog({ file, initial, onAnswer }: { file: string; initial: number; onAnswer: (year: number | null) => void }) {
  const [value, setValue] = useState(String(initial))
  const valid = /^\d{4}$/.test(value) && Number(value) >= 2000 && Number(value) <= 2100
  useEscape(() => onAnswer(null))
  return (
    <div className="overlay center" role="presentation" onClick={() => onAnswer(null)}>
      <form className="card stack dialog" role="dialog" aria-modal="true" aria-labelledby="year-title" onClick={(e) => e.stopPropagation()}
        onSubmit={(e) => { e.preventDefault(); if (valid) onAnswer(Number(value)) }}>
        <h2 id="year-title">{t.attendance.yearAskTitle}</h2>
        <p>{t.attendance.yearAskText(file)}</p>
        <label>{t.attendance.yearLabel}<input type="number" min={2000} max={2100} value={value} autoFocus onChange={(e) => setValue(e.target.value)} /></label>
        <div className="row end">
          <button type="button" onClick={() => onAnswer(null)}>{t.attendance.yearSkip}</button>
          <button type="submit" className="primary" disabled={!valid}>{t.attendance.yearConfirm}</button>
        </div>
      </form>
    </div>
  )
}

const isPdf = (file: File) => file.type === 'application/pdf' || (file.type === '' && file.name.toLowerCase().endsWith('.pdf'))

export default function Attendance() {
  const { year: yearParam, month: monthParam } = useParams()
  const navigate = useNavigate()
  const [asking, setAsking] = useState<{ file: string; answer: (year: number | null) => void } | null>(null)
  const months = useLoad(() => api<AttendanceMonth[]>('/attendance/months'), [])
  const labels = useLoad(() => api<AttendanceLabels>('/attendance/labels'), [])
  const missing = useLoad(() => api<string[]>('/attendance/missing'), [])
  const input = useRef<HTMLInputElement>(null)
  const [busy, setBusy] = useState(false)
  const [outcomes, setOutcomes] = useState<Outcome[]>([])
  const closeOutcome = (id: number) => setOutcomes((list) => list.filter((o) => o.id !== id))
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [guide, setGuide] = useState(false)
  const [deleting, setDeleting] = useState<AttendanceMonth | null>(null)
  const rows = months.data ?? []
  const drafts = rows.filter((m) => m.status === 'draft')
  const hasValidated = (m: AttendanceMonth) => rows.some((o) => o.status === 'validated' && o.month === m.month)
  const thisYear = new Date().getFullYear()
  const withData = [...new Set(rows.map((m) => Number(m.month.slice(0, 4))))]
  const year = yearParam ? Number(yearParam) : (withData.length ? Math.max(...withData) : thisYear)
  const years = [...new Set([...withData, thisYear, year])].sort((a, b) => a - b)
  const missingInYear = (missing.data ?? []).filter((m) => m.startsWith(`${year}-`))
  const go = (y: number, month?: string) => navigate(`/fichajes/${y}${month ? `/${month}` : ''}`)
  // De cada mes se enseña el borrador si lo hay (lleva la actualización pendiente) y si no el validado.
  const rowOf = (month: number) => {
    const key = `${year}-${String(month).padStart(2, '0')}`
    const ofMonth = rows.filter((m) => m.month === key)
    return ofMonth.find((m) => m.status === 'draft') ?? ofMonth[0]
  }
  const selected = monthParam ? rowOf(Number(monthParam)) : undefined
  const askYear = (file: string) => new Promise<number | null>((resolve) => setAsking({ file, answer: (y) => { setAsking(null); resolve(y) } }))

  async function importFile(file: File): Promise<AttendanceImport | null> {
    if (file.size > MAX_PDF_BYTES) throw new Error(t.attendance.tooBig(MAX_PDF_BYTES / 1024 / 1024)) // el servidor corta la subida y el navegador no llega a leer su respuesta
    let given = ''
    for (;;) { // si el PDF no dice de qué año es, se pregunta y se vuelve a intentar con la respuesta
      try {
        return await upload<AttendanceImport>(`/attendance/import?provider=sesame${given}`, file)
      } catch (e) {
        if (!(e instanceof ApiError && e.code === 'year_required')) throw e
        const answer = await askYear(file.name)
        if (answer === null) return null
        given = `&year=${answer}`
      }
    }
  }

  async function load(files: FileList | File[] | null) {
    if (!files?.length || busy) return
    setBusy(true)
    setOutcomes([])
    const done: Omit<Outcome, 'id'>[] = []
    const loaded: string[] = []
    let replaced = 0
    for (const file of Array.from(files)) { // un PDF por llamada: así un fichero inválido no frena a los demás
      if (!isPdf(file)) { done.push({ file: file.name, kind: 'error', text: t.attendance.notPdf }); continue }
      try {
        const r = await importFile(file)
        if (!r) done.push({ file: file.name, kind: 'info', text: t.attendance.yearSkipped })
        else {
          loaded.push(r.month)
          if (r.replaces_validated) replaced += 1
          const attention = r.ignored || r.older_than_validated // lo que necesita que lo mires no se cierra solo
          done.push({ file: file.name, kind: attention ? 'info' : 'success',
            text: r.ignored ? t.attendance.ignored(monthName(r.month)) : r.older_than_validated ? t.attendance.olderThanValidated(monthName(r.month)) : t.attendance.loaded(monthName(r.month), r.replaces_validated === true) })
        }
      } catch (e) {
        done.push({ file: file.name, kind: 'error', text: (e as Error).message })
      }
    }
    // Los éxitos se resumen en un solo aviso que se cierra solo; lo que necesita atención (errores, omitidos) queda hasta que se cierre.
    const ok = done.filter((o) => o.kind === 'success')
    const rest = done.filter((o) => o.kind !== 'success')
    const summary = ok.length > 1 ? [{ file: '', kind: 'success' as const, text: t.attendance.loadedMany(ok.length, replaced) }] : ok
    setOutcomes([...summary, ...rest].map((o, i) => ({ ...o, id: Date.now() + i })))
    if (input.current) input.current.value = ''
    setBusy(false)
    await Promise.all([months.reload(), missing.reload(), labels.reload()])
    const last = loaded[loaded.length - 1]
    if (last) go(Number(last.slice(0, 4)), loaded.length === 1 ? last.slice(5) : undefined) // se lleva al usuario al año (y mes) cargado
  }

  async function act(run: () => Promise<unknown>) {
    setError('')
    try {
      await run()
      await Promise.all([months.reload(), missing.reload(), labels.reload()])
    } catch (e) {
      setError((e as Error).message)
    }
  }

  const dropping = useFileDrop('application/pdf', (files) => void load(files), !busy && !asking)
  if ((yearParam && !/^\d{4}$/.test(yearParam)) || (monthParam && !/^(0[1-9]|1[0-2])$/.test(monthParam))) return <Navigate to="/fichajes" replace />
  return (
    <Page title={t.attendance.title} subtitle={t.attendance.subtitle}
      actions={<>
        <input ref={input} type="file" accept="application/pdf" multiple hidden onChange={(e) => void load(e.target.files)} />
        <button onClick={() => setGuide(true)}>ⓘ {t.attendance.guide.button}</button>
        <button className="primary" disabled={busy} onClick={() => input.current?.click()}>{busy ? t.attendance.reading : t.attendance.upload}</button>
      </>}>
      <Alert>{months.error || error}</Alert>
      {notice && <Dismissible key={notice} kind="info" onClose={() => setNotice('')}>{notice}</Dismissible>}
      {outcomes.map((o) => (
        <Dismissible key={o.id} kind={o.kind} onClose={() => closeOutcome(o.id)}>
          {o.file && <strong>{o.file}: </strong>}{o.text}
        </Dismissible>
      ))}
      {(labels.data?.unknown ?? []).length > 0 && (
        <Alert kind="info">
          <strong>{t.attendance.unknownTitle}</strong> {t.attendance.unknownHelp}
          {labels.data?.unknown.map((u) => (
            <div key={u.label} className="row">
              <span>{t.attendance.unknownRow(u.label, u.segments)}</span>
              {(['telework', 'onsite'] as const).map((c) => (
                <button key={c} onClick={() => void act(() => api('/attendance/labels', 'PUT', { label: u.label, classification: c }))}>
                  {c === 'telework' ? t.attendance.asTelework : t.attendance.asOnsite}
                </button>
              ))}
            </div>
          ))}
        </Alert>
      )}
      {missingInYear.length > 0 && <Alert kind="info">{t.attendance.missing(missingInYear.map(monthName).join(', '))}</Alert>}
      {drafts.length > 1 && (
        <div className="row end">
          <button className="primary" onClick={() => void act(async () => { for (const m of drafts) await api(`/attendance/months/${m.id}/validate`, 'POST') })}>
            {t.attendance.validateAll(drafts.length)}
          </button>
        </div>
      )}
      {months.data && rows.length === 0 && <p className="muted">{t.attendance.none}</p>}
      <nav className="yearbar" aria-label={t.attendance.yearLabel}>
        <button type="button" onClick={() => go(year - 1)} aria-label={t.calendar.previousYear}>←</button>
        <div className="chips" role="tablist">
          {years.map((y) => <button key={y} type="button" role="tab" aria-selected={y === year} className={`chip${y === year ? ' on' : ''}`} onClick={() => go(y)}>{y}</button>)}
        </div>
        <button type="button" onClick={() => go(year + 1)} aria-label={t.calendar.nextYear}>→</button>
      </nav>
      <div className="mtiles">
        {Array.from({ length: 12 }, (_, i) => i + 1).map((month) => {
          const row = rowOf(month)
          const mm = String(month).padStart(2, '0')
          return <MonthTile key={month} year={year} month={month} row={row} update={row ? hasValidated(row) : false} selected={row !== undefined && row.id === selected?.id}
            onSelect={() => go(year, row?.id === selected?.id ? undefined : mm)} />
        })}
      </div>
      {selected && (
        <MonthDetail key={selected.id} m={selected} update={hasValidated(selected)}
          onValidate={(choices) => void act(() => api(`/attendance/months/${selected.id}/validate`, 'POST', { choices }))}
          onChanged={() => void months.reload()}
          onStale={() => { setNotice(t.attendance.staleNotice); void Promise.all([months.reload(), missing.reload(), labels.reload()]) }}
          onDiscard={() => (selected.status === 'draft' ? void act(() => api(`/attendance/months/${selected.id}`, 'DELETE')) : setDeleting(selected))} />
      )}
      <DropOverlay state={dropping} title={t.attendance.drop.title} hint={t.attendance.drop.hint} rejectTitle={t.attendance.drop.rejectTitle} rejectHint={t.attendance.drop.rejectHint} />
      {asking && <YearDialog file={asking.file} initial={year} onAnswer={asking.answer} />}
      {guide && <Modal title={t.attendance.guide.title} close={t.attendance.guide.close} onClose={() => setGuide(false)}><SesameGuide /></Modal>}
      {deleting && (
        <ConfirmDialog title={t.attendance.deleteTitle(monthName(deleting.month))} text={t.attendance.deleteText}
          confirm={t.common.delete} cancel={t.common.cancel} onCancel={() => setDeleting(null)}
          onConfirm={() => { const m = deleting; setDeleting(null); void act(() => api(`/attendance/months/${m.id}`, 'DELETE')) }} />
      )}
    </Page>
  )
}
