import { createContext, type ReactNode, useContext, useEffect, useState } from 'react'
import { api, type UpdateCheck } from './api'

const OPENED_KEY = 'cuadra-update-opened' // marca de esta ventana: se pierde al cerrarla, así que «abrir la aplicación» vuelve a preguntar de verdad

/** `offer`: la versión nueva que hay, para el indicador del menú (la actualiza cualquier comprobación).
 *  `prompt`: la que debe abrir la ventana de aviso al arrancar: solo sale de la comprobación automática y si el usuario no la descartó. */
type Update = { offer: UpdateCheck | null; setOffer: (offer: UpdateCheck | null) => void; prompt: UpdateCheck | null }
const UpdateContext = createContext<Update | null>(null)

export function useUpdate(): Update {
  const value = useContext(UpdateContext)
  if (!value) throw new Error('useUpdate outside UpdateProvider')
  return value
}

/** La versión nueva que hay, si la hay. Se busca al abrir y se queda mientras no se instale: el indicador del menú la lee de aquí. */
export function UpdateProvider({ children }: { children: ReactNode }) {
  const [offer, setOffer] = useState<UpdateCheck | null>(null)
  const [prompt, setPrompt] = useState<UpdateCheck | null>(null)
  useEffect(() => {
    // La primera comprobación de cada ventana renueva la respuesta guardada en el servidor; recargar la pantalla después la reutiliza.
    const refresh = sessionStorage.getItem(OPENED_KEY) === null
    sessionStorage.setItem(OPENED_KEY, '1')
    api<UpdateCheck>('/update/check', 'POST', { manual: false, refresh })
      .then((found) => {
        if (found.state === 'available') {
          setOffer(found)
          if (!found.muted) setPrompt(found)
        }
      })
      .catch(() => undefined)
  }, [])
  return <UpdateContext.Provider value={{ offer, setOffer, prompt }}>{children}</UpdateContext.Provider>
}
