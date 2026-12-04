import { useSyncExternalStore } from 'react'
import en from './locales/en'
import es, { type Dictionary } from './locales/es'

/** Para añadir un idioma: crea locales/xx.tsx con el tipo Dictionary y regístralo aquí. */
const DICTIONARIES = { es, en }
export type Language = keyof typeof DICTIONARIES
export const LANGUAGES = Object.entries(DICTIONARIES).map(([code, d]) => [code as Language, d.languageName] as const)

const STORAGE = 'cuadra.language'
const known = (value: unknown): value is Language => typeof value === 'string' && value in DICTIONARIES

function initial(): Language {
  try {
    const saved = localStorage.getItem(STORAGE)
    if (known(saved)) return saved
  } catch {
    // sin almacenamiento: se usa el idioma del navegador
  }
  return navigator.language.toLowerCase().startsWith('es') ? 'es' : 'en'
}

export let language: Language = initial()
/** Textos del idioma activo. Se lee al pintar, nunca en constantes de módulo. */
export let t: Dictionary = DICTIONARIES[language]
document.documentElement.lang = language

const listeners = new Set<() => void>()

export function setLanguage(next: string | undefined) {
  if (!known(next) || next === language) return
  language = next
  t = DICTIONARIES[next]
  document.documentElement.lang = next
  try {
    localStorage.setItem(STORAGE, next)
  } catch {
    // preferencia no persistida en este navegador
  }
  listeners.forEach((notify) => notify())
}

export const useLanguage = () =>
  useSyncExternalStore((notify) => {
    listeners.add(notify)
    return () => void listeners.delete(notify)
  }, () => language)
