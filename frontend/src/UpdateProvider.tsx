import { createContext, type ReactNode, useContext, useEffect, useState } from 'react'
import { api, type UpdateCheck } from './api'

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
    api<UpdateCheck>('/update/check', 'POST', { manual: false })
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
