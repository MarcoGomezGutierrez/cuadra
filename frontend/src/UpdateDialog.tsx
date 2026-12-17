import { type ReactNode, useEffect, useRef, useState } from 'react'
import { api, type UpdateCheck, type UpdateStatus } from './api'
import { t } from './i18n'
import { DownloadIcon } from './UpdateBell'
import { useUpdate } from './UpdateProvider'
import { Alert, useEscape } from './ui'

const LATER_KEY = 'cuadra-update-later' // "recordármelo más tarde": vale mientras dure esta ventana; una nueva vuelve a preguntar
const POLL_MS = 2000
const GIVE_UP_MS = 150_000

async function health(): Promise<string | null | undefined> {
  try {
    const reply = await fetch('/api/health', { cache: 'no-store' })
    return ((await reply.json()) as { version: string | null }).version
  } catch {
    return undefined // la app está parada mientras se actualiza
  }
}

/** Pide instalar y espera a que la app vuelva con la versión nueva, o a que el actualizador diga que falló y volvió a la anterior. */
export function useInstaller(target: string | null, installed: string | null) {
  const [phase, setPhase] = useState<'idle' | 'working' | 'failed'>('idle')
  const [error, setError] = useState('')
  const timer = useRef<number>(0)
  useEffect(() => () => window.clearInterval(timer.current), [])

  async function start() {
    if (!target) return
    setPhase('working')
    setError('')
    try {
      await api('/update/install', 'POST')
    } catch (e) {
      setPhase('failed')
      return setError((e as Error).message)
    }
    const began = Date.now()
    timer.current = window.setInterval(async () => {
      const running = await health()
      if (running === target) return window.location.reload()
      const failed = running !== undefined && running === installed && Date.now() - began > 8000
      const out = Date.now() - began > GIVE_UP_MS
      if (!failed && !out) return
      window.clearInterval(timer.current)
      const last = failed ? await api<UpdateStatus>('/update').then((s) => s.last_result).catch(() => null) : null
      if (failed && !(last && !last.ok && last.detail.startsWith(`${target} `))) return // aún es la versión de antes del cambio
      setPhase('failed')
      setError(last?.detail.slice(target.length + 1) || t.update.timeout)
    }, POLL_MS)
  }
  const overlay = phase === 'idle' ? null : (
    <div className="overlay center" role="presentation">
      <div className="card stack dialog" role="alertdialog" aria-modal="true" aria-labelledby="update-title">
        <h2 id="update-title">{phase === 'working' ? t.update.installing : t.update.failed}</h2>
        {phase === 'working' ? <p>{t.update.installingText}</p> : <Alert>{t.update.failedDetail(error)}</Alert>}
        {phase === 'failed' && <div className="row end"><button type="button" className="primary" autoFocus onClick={() => setPhase('idle')}>{t.common.close}</button></div>}
      </div>
    </div>
  )
  return { phase, start, overlay }
}

/** Las notas vienen de GitHub y son texto sin confianza: se pintan como texto (nunca como HTML) en títulos, viñetas y párrafos. */
function ReleaseNotes({ text }: { text: string }) {
  const blocks: ReactNode[] = []
  let items: string[] = []
  const flush = () => {
    if (items.length) blocks.push(<ul key={`l${blocks.length}`}>{items.map((item, i) => <li key={i}>{item}</li>)}</ul>)
    items = []
  }
  for (const raw of text.split('\n')) {
    const line = raw.trim()
    const bullet = /^[-*]\s+(.*)$/.exec(line)
    if (bullet) { items.push(bullet[1]); continue }
    flush()
    const heading = /^#{1,6}\s+(.*)$/.exec(line)
    if (heading) blocks.push(<h4 key={`h${blocks.length}`}>{heading[1]}</h4>)
    else if (line) blocks.push(<p key={`p${blocks.length}`}>{line}</p>)
  }
  flush()
  return <>{blocks}</>
}

/** Cabecera de una versión nueva: el icono de descarga, el título y la insignia. */
export function OfferHeader({ id }: { id?: string }) {
  return (
    <div className="update-offer-head">
      <span className="bell-circle small"><DownloadIcon /></span>
      <h2 id={id}>{t.update.title}</h2>
      <span className="badge new">{t.update.new}</span>
    </div>
  )
}

/** De qué versión a cuál se pasa, con sus novedades. */
export function Offer({ check }: { check: UpdateCheck }) {
  return (
    <>
      <div className="version-flow" aria-label={t.update.available(check.version ?? '', check.installed ?? '')}>
        <div className="version-block"><span className="version-pill old">{check.installed}</span><span className="muted small">{t.update.installedShort}</span></div>
        <span className="version-arrow" aria-hidden="true">→</span>
        <div className="version-block"><span className="version-pill new">{check.version}</span><span className="muted small">{t.update.availableShort}</span></div>
      </div>
      {check.notes && (
        <section className="release-notes">
          <h3>{t.update.notes}</h3>
          <ReleaseNotes text={check.notes} />
        </section>
      )}
    </>
  )
}

/** Las tres salidas de la ventana. Escape cuenta como «más tarde», pero solo mientras la ventana está abierta. */
function OfferDialog({ offer, onLater, onNever }: { offer: UpdateCheck; onLater: () => void; onNever: () => void }) {
  const installer = useInstaller(offer.version, offer.installed)
  useEscape(onLater)
  if (installer.phase !== 'idle') return installer.overlay
  return (
    <div className="overlay center" role="presentation">
      <div className="card stack dialog wide" role="dialog" aria-modal="true" aria-labelledby="update-title">
        <OfferHeader id="update-title" />
        <Offer check={offer} />
        <p className="muted small">{t.update.backupNote}</p>
        <div className="row between">
          <div className="row">
            <button type="button" onClick={onLater}>{t.update.later}</button>
            <button type="button" onClick={onNever}>{t.update.never}</button>
          </div>
          <button type="button" className="primary" autoFocus onClick={() => void installer.start()}>{t.update.install}</button>
        </div>
      </div>
    </div>
  )
}

/** Al abrir la aplicación: si hay una versión nueva y el usuario no la descartó, pregunta qué hacer.
 *  Rechazarla (más tarde o no volver a preguntar) solo cierra esta ventana: el indicador del menú sigue ahí hasta que se instale. */
export default function UpdateDialog() {
  const { prompt } = useUpdate()
  const [closed, setClosed] = useState(() => sessionStorage.getItem(LATER_KEY) !== null)
  if (!prompt || closed) return null
  const later = () => { sessionStorage.setItem(LATER_KEY, '1'); setClosed(true) }
  const never = () => { if (prompt.version) void api('/update/dismiss', 'POST', { version: prompt.version }).catch(() => undefined); setClosed(true) }
  return <OfferDialog offer={prompt} onLater={later} onNever={never} />
}
