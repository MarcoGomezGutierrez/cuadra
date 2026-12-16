import { t } from './i18n'

/** Cómo descargar el PDF de Sesame. Un único texto y una única imagen: lo usan el tutorial y el modal de Fichajes. */
export default function SesameGuide() {
  const g = t.attendance.guide
  return (
    <div className="stack">
      <p>{g.intro}</p>
      <img className="guide-image" src="/tutorial/sesame-download.png" alt={g.imageAlt} />
      <ol>{g.steps.map((step, i) => <li key={i}>{step}</li>)}</ol>
      {g.after}
    </div>
  )
}
