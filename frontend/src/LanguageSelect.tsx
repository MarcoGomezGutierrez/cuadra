import { LANGUAGES, type Language, language } from './i18n'

/** La etiqueta va en los dos idiomas a propósito: hay que reconocerla aunque no entiendas el idioma activo. */
export default function LanguageSelect({ onSelect }: { onSelect: (code: Language) => void }) {
  return (
    <label className="language">
      🌐 Language / Idioma
      <select value={language} onChange={(e) => onSelect(e.target.value as Language)}>
        {LANGUAGES.map(([code, name]) => <option key={code} value={code} lang={code}>{name}</option>)}
      </select>
    </label>
  )
}
