import { useEffect, useRef, useState } from 'react'
import { api, type UpdateCheck, type UpdateStatus } from './api'
import { t } from './i18n'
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

/** La versión nueva con sus novedades. Las notas vienen de GitHub y son texto sin confianza: solo se muestran. */
export function Offer({ check }: { check: UpdateCheck }) {
  return (
    <>
      <p>{t.update.available(check.version ?? '', check.installed ?? '')}</p>
      {check.notes && (
        <>
          <h3>{t.update.notes}</h3>
          <pre className="notes">{check.notes}</pre>
        </>
      )}
    </>
  )
}

/** Al abrir la aplicación: si hay una versión nueva y el usuario no la descartó, pregunta qué hacer. */
export default function UpdateDialog() {
  const [offer, setOffer] = useState<UpdateCheck | null>(null)
  const installer = useInstaller(offer?.version ?? null, offer?.installed ?? null)
  useEffect(() => {
    if (sessionStorage.getItem(LATER_KEY)) return
    api<UpdateCheck>('/update/check', 'POST', { manual: false }).then((c) => c.state === 'available' && setOffer(c)).catch(() => undefined)
  }, [])
  const later = () => { sessionStorage.setItem(LATER_KEY, '1'); setOffer(null) }
  const never = () => { if (offer?.version) void api('/update/dismiss', 'POST', { version: offer.version }).catch(() => undefined); setOffer(null) }
  useEscape(later)
  if (!offer) return null
  if (installer.phase !== 'idle') return installer.overlay
  return (
    <div className="overlay center" role="presentation">
      <div className="card stack dialog wide" role="dialog" aria-modal="true" aria-labelledby="update-title">
        <h2 id="update-title">{t.update.title}</h2>
        <Offer check={offer} />
        <div className="row between">
          <div className="row">
            <button type="button" onClick={later}>{t.update.later}</button>
            <button type="button" onClick={never}>{t.update.never}</button>
          </div>
          <button type="button" className="primary" autoFocus onClick={() => void installer.start()}>{t.update.install}</button>
        </div>
      </div>
    </div>
  )
}
