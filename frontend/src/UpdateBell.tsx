import { useEffect, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { t } from './i18n'
import { useUpdate } from './UpdateProvider'
import { useEscape } from './ui'

export const DownloadIcon = () => (
  <svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
    <path d="M12 3v12" /><path d="m7 11 5 5 5-5" /><path d="M5 20h14" />
  </svg>
)

function Panel({ version, installed, onClose }: { version: string; installed: string; onClose: () => void }) {
  const navigate = useNavigate()
  const box = useRef<HTMLDivElement>(null)
  useEscape(onClose)
  useEffect(() => {
    const outside = (e: MouseEvent) => { if (!box.current?.parentElement?.contains(e.target as Node)) onClose() }
    document.addEventListener('mousedown', outside)
    return () => document.removeEventListener('mousedown', outside)
  }, [onClose])
  return (
    <div className="bell-panel" ref={box} role="dialog" aria-label={t.update.bell.panelTitle}>
      <h2>{t.update.bell.panelTitle}</h2>
      <div className="bell-item">
        <span className="bell-circle small"><DownloadIcon /></span>
        <div className="stack">
          <strong>{t.update.bell.label}</strong>
          <span className="muted small">{t.update.bell.text(version, installed)}</span>
        </div>
      </div>
      <button type="button" className="primary" onClick={() => { onClose(); navigate('/configuracion/actualizaciones') }}>{t.update.bell.go}</button>
    </div>
  )
}

/** El indicador del menú: un círculo con la descarga y el número de notificaciones. No desaparece hasta que se instala la
 *  última versión, aunque el usuario haya rechazado la ventana de aviso. Al pulsarlo se abre la notificación y lleva a Actualizaciones. */
export default function UpdateBell() {
  const { offer } = useUpdate()
  const [open, setOpen] = useState(false)
  if (!offer?.version) return null
  const count = 1 // por ahora la única notificación es la actualización
  return (
    <div className="bell">
      {open && <Panel version={offer.version} installed={offer.installed ?? ''} onClose={() => setOpen(false)} />}
      <button type="button" className="bell-button" aria-expanded={open} aria-label={t.update.bell.aria(count)} onClick={() => setOpen(!open)}>
        <span className="bell-circle">
          <DownloadIcon />
          <span className="bell-count">{count}</span>
        </span>
        <span className="bell-text">
          <strong>{t.update.bell.label}</strong>
          <span>{t.update.bell.version(offer.version)}</span>
        </span>
      </button>
    </div>
  )
}
