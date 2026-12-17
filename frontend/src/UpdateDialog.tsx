import { useEffect, useRef, useState } from 'react'
import { api, type UpdateCheck, type UpdateStatus } from './api'
import { t } from './i18n'
import Markdown from './Markdown'
import { DownloadIcon } from './UpdateBell'
import { useUpdate } from './UpdateProvider'
import UpdateScreen, { type Progress, progressOf } from './UpdateScreen'
import { useEscape } from './ui'

const LATER_KEY = 'cuadra-update-later' // "recordármelo más tarde": vale mientras dure esta ventana; una nueva vuelve a preguntar
const TICK_MS = 500
const HEALTH_EVERY = 4 // cada 4 ticks (2 s) mientras la app se cambia
const GIVE_UP_MS = 150_000
const READY_MS = 700 // el 100 % se ve un instante antes de recargar

type Server = { phase: string; received: number; total: number; elapsed: number }
const IDLE: Server = { phase: 'idle', received: 0, total: 0, elapsed: 0 }

async function health(): Promise<string | null | undefined> {
  try {
    const reply = await fetch('/api/health', { cache: 'no-store' })
    return ((await reply.json()) as { version: string | null }).version
  } catch {
    return undefined // la app está parada mientras se actualiza
  }
}

/** Pide instalar y enseña cómo va: la descarga y la preparación las mide el servidor mientras sigue vivo; el cambio de versión se
 *  avanza por tiempo (la app está parada y no puede contestar) hasta que vuelve con la versión nueva, o hasta que el actualizador
 *  dice que falló y volvió a la anterior. */
export function useInstaller(target: string | null, installed: string | null) {
  const [phase, setPhase] = useState<'idle' | 'working' | 'failed'>('idle')
  const [error, setError] = useState('')
  const [progress, setProgress] = useState<Progress>(() => progressOf(IDLE, null, null, false))
  const timer = useRef<number>(0)
  useEffect(() => () => window.clearInterval(timer.current), [])

  async function start() {
    if (!target) return
    setPhase('working')
    setError('')
    setProgress(progressOf(IDLE, null, null, false))
    let swapAt: number | null = null // cuándo terminó el servidor de preparar: desde ahí manda el actualizador
    let server = IDLE
    let speed: number | null = null
    let last = { at: Date.now(), received: 0 }
    let ticks = 0
    const fail = (text: string) => { window.clearInterval(timer.current); setPhase('failed'); setError(text) }

    timer.current = window.setInterval(async () => {
      ticks += 1
      if (swapAt === null) {
        server = await api<Server>('/update/progress').catch(() => server)
        const now = Date.now()
        if (server.received > last.received && now > last.at) {
          const instant = ((server.received - last.received) / (now - last.at)) * 1000
          speed = speed === null ? instant : speed * 0.7 + instant * 0.3 // suavizada: la velocidad a saltos no sirve para estimar
          last = { at: now, received: server.received }
        }
      } else if (ticks % HEALTH_EVERY === 0) {
        const running = await health()
        if (running === target) {
          window.clearInterval(timer.current)
          setProgress(progressOf(server, speed, null, true))
          return void window.setTimeout(() => window.location.reload(), READY_MS)
        }
        const failed = running !== undefined && running === installed && Date.now() - swapAt > 8000
        const out = Date.now() - swapAt > GIVE_UP_MS
        if (failed || out) {
          const result = failed ? await api<UpdateStatus>('/update').then((s) => s.last_result).catch(() => null) : null
          if (failed && !(result && !result.ok && result.detail.startsWith(`${target} `))) return // aún es la versión de antes del cambio
          return fail(result?.detail.slice(target.length + 1) || t.update.timeout)
        }
      }
      setProgress(progressOf(server, speed, swapAt === null ? null : (Date.now() - swapAt) / 1000, false))
    }, TICK_MS)

    try {
      await api('/update/install', 'POST')
      swapAt = Date.now()
    } catch (e) {
      fail((e as Error).message)
    }
  }
  const overlay = phase === 'idle' ? null : (
    <UpdateScreen target={target} installed={installed} progress={progress} error={phase === 'failed' ? error : null} onClose={() => setPhase('idle')} />
  )
  return { phase, start, overlay }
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
          <Markdown text={check.notes} />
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
