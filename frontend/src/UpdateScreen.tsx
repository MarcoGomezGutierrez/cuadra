import { language, t } from './i18n'

/** Los pasos que ve el usuario. Los tres primeros los informa el servidor; los tres últimos los hace el actualizador cuando la app
 *  ya está parada, así que no hay forma de preguntarle: se avanzan por tiempo (una estimación) hasta que la app nueva responde. */
export const STEPS = ['download', 'verify', 'prepare', 'backup', 'replace', 'start'] as const
export type Step = (typeof STEPS)[number]

/** Cuánto de la barra ocupa cada tramo y cuánto se espera que tarden los pasos que no se pueden medir (segundos). */
const SHARE = { download: 0.55, verify: 0.58, prepare: 0.68 }
const SWAP_SECONDS = 25
const AFTER_DOWNLOAD_SECONDS = 2 + 8 + SWAP_SECONDS
const SWAP_STEPS: [Step, number][] = [['backup', 5], ['replace', 13]]

export type Progress = { step: Step; fraction: number; received: number; total: number; speed: number | null; remaining: number | null; done: boolean }

/** Convierte lo que se sabe (fase del servidor, bytes, tiempo desde que acabó el servidor) en lo que se enseña. Pura, sin reloj propio. */
export function progressOf(server: { phase: string; received: number; total: number }, speed: number | null, swapSeconds: number | null, done: boolean): Progress {
  const base = { received: server.received, total: server.total, speed, done }
  if (done) return { ...base, step: 'start', fraction: 1, remaining: 0 }
  if (swapSeconds !== null || server.phase === 'launching') {
    const e = swapSeconds ?? 0
    const step = SWAP_STEPS.find(([, until]) => e < until)?.[0] ?? 'start'
    // Avanza igual que el tiempo que queda; si tarda más de lo esperado se acerca al final sin llegar nunca hasta que la app nueva responde.
    const fraction = e < SWAP_SECONDS ? SHARE.prepare + (0.97 - SHARE.prepare) * (e / SWAP_SECONDS) : 0.97 + 0.02 * (1 - Math.exp(-(e - SWAP_SECONDS) / 20))
    return { ...base, step, fraction, remaining: Math.max(3, SWAP_SECONDS - e) }
  }
  if (server.phase === 'verifying') return { ...base, step: 'verify', fraction: SHARE.download + 0.01, remaining: AFTER_DOWNLOAD_SECONDS - 2 }
  if (server.phase === 'preparing') return { ...base, step: 'prepare', fraction: SHARE.verify + 0.02, remaining: AFTER_DOWNLOAD_SECONDS - 10 }
  const ratio = server.total > 0 ? Math.min(1, server.received / server.total) : 0
  const left = server.total - server.received
  return { ...base, step: 'download', fraction: SHARE.download * ratio, remaining: speed && speed > 0 ? left / speed + AFTER_DOWNLOAD_SECONDS : null }
}

const number = (value: number, digits = 1) => new Intl.NumberFormat(language, { minimumFractionDigits: digits, maximumFractionDigits: digits }).format(value)
const megabytes = (bytes: number) => number(bytes / 1_048_576)

function duration(seconds: number): string {
  if (seconds < 60) return t.update.screen.seconds(Math.max(5, Math.ceil(seconds / 5) * 5))
  return t.update.screen.minutes(Math.ceil(seconds / 60))
}

function detail(p: Progress): string {
  if (p.done) return t.update.screen.ready
  const parts: string[] = []
  if (p.step === 'download' && p.total > 0) {
    parts.push(t.update.screen.downloaded(megabytes(p.received), megabytes(p.total)))
    if (p.speed) parts.push(`${megabytes(p.speed)} MB/s`)
  } else parts.push(t.update.screen.steps[p.step])
  if (p.remaining !== null) parts.push(t.update.screen.remaining(duration(p.remaining)))
  return parts.join(' · ')
}

/** Pantalla completa de la actualización: logo, título, barra con porcentaje, la lista de pasos y el tiempo que queda. */
export default function UpdateScreen({ target, installed, progress, error, onClose }: { target: string | null; installed: string | null; progress: Progress; error: string | null; onClose: () => void }) {
  const failed = error !== null
  const percent = Math.round(progress.fraction * 100)
  const current = STEPS.indexOf(progress.step)
  return (
    <div className={`update-screen${failed ? ' failed' : ''}`} role="alertdialog" aria-modal="true" aria-labelledby="update-screen-title">
      <div className="update-screen-body">
        <img className="update-logo" src="/favicon.svg" alt="" width="72" height="72" />
        <h2 id="update-screen-title">{failed ? t.update.failed : t.update.screen.title}</h2>
        {target && installed && <p className="update-versions"><span>{installed}</span><span aria-hidden="true">→</span><strong>{target}</strong></p>}
        {failed ? (
          <>
            <p className="update-error">{t.update.failedDetail(error)}</p>
            <button type="button" className="primary" autoFocus onClick={onClose}>{t.common.close}</button>
          </>
        ) : (
          <>
            <div className="update-bar" role="progressbar" aria-valuemin={0} aria-valuemax={100} aria-valuenow={percent} aria-label={t.update.screen.title}>
              <div className="update-bar-fill" style={{ width: `${percent}%` }} />
            </div>
            <div className="update-detail" aria-live="polite"><span>{detail(progress)}</span><strong>{percent} %</strong></div>
            <ol className="update-steps">
              {STEPS.map((step, i) => {
                const state = progress.done || i < current ? 'done' : i === current ? 'active' : 'todo'
                return <li key={step} className={state} aria-current={state === 'active' ? 'step' : undefined}><span className="update-dot" aria-hidden="true" />{t.update.screen.steps[step]}</li>
              })}
            </ol>
            <p className="update-note">{t.update.screen.keepOpen}</p>
          </>
        )}
      </div>
    </div>
  )
}
