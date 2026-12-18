import type { ReactNode } from 'react'

/** Markdown de las novedades de una versión. El texto viene de GitHub y no es de confianza: solo se admite un subconjunto
 *  (títulos, listas, bloques de código, `código`, **negrita** y enlaces http/https) y todo se pinta como elementos de React,
 *  nunca como HTML, así que una etiqueta escrita en las notas se ve como texto y no se ejecuta. */

const INLINE = /(`[^`\n]+`)|\*\*([^*\n]+)\*\*|\[([^\]\n]+)\]\((https?:\/\/[^\s)]+)\)|(https?:\/\/[^\s<>`]+)/g

function link(href: string, label: ReactNode, key: number) {
  return <a key={key} href={href} target="_blank" rel="noopener noreferrer">{label}</a>
}

function inline(text: string): ReactNode[] {
  const out: ReactNode[] = []
  let last = 0
  for (const m of text.matchAll(INLINE)) {
    const at = m.index ?? 0
    if (at > last) out.push(text.slice(last, at))
    if (m[1]) out.push(<code key={at}>{m[1].slice(1, -1)}</code>)
    else if (m[2]) out.push(<strong key={at}>{inline(m[2])}</strong>)
    else if (m[3]) out.push(link(m[4], m[3], at))
    else {
      const url = m[5].replace(/[.,;:!?]+$/, '') // el punto que cierra la frase no es parte del enlace
      out.push(link(url, url, at))
      if (url.length < m[5].length) out.push(m[5].slice(url.length))
    }
    last = at + m[0].length
  }
  if (last < text.length) out.push(text.slice(last))
  return out
}

export default function Markdown({ text }: { text: string }) {
  const blocks: ReactNode[] = []
  const lines = text.replace(/\r\n/g, '\n').split('\n')
  let list: { ordered: boolean; items: string[] } | null = null
  const flush = () => {
    if (!list) return
    const items = list.items.map((item, i) => <li key={i}>{inline(item)}</li>)
    blocks.push(list.ordered ? <ol key={`l${blocks.length}`}>{items}</ol> : <ul key={`l${blocks.length}`}>{items}</ul>)
    list = null
  }
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i].trim()
    if (line.startsWith('```')) { // el bloque llega hasta el cierre (o hasta el final si no se cerró)
      flush()
      const code: string[] = []
      for (i += 1; i < lines.length && !lines[i].trim().startsWith('```'); i++) code.push(lines[i])
      blocks.push(<pre key={`c${blocks.length}`}><code>{code.join('\n').replace(/^\n+|\n+$/g, '')}</code></pre>)
      continue
    }
    const bullet = /^[-*]\s+(.*)$/.exec(line)
    const numbered = /^\d+[.)]\s+(.*)$/.exec(line)
    if (bullet || numbered) {
      const ordered = !!numbered
      if (list && list.ordered !== ordered) flush()
      list = list ?? { ordered, items: [] }
      list.items.push((bullet ?? numbered)![1])
      continue
    }
    flush()
    const heading = /^#{1,6}\s+(.*)$/.exec(line)
    if (heading) blocks.push(<h4 key={`h${blocks.length}`}>{inline(heading[1])}</h4>)
    else if (line) blocks.push(<p key={`p${blocks.length}`}>{inline(line)}</p>)
  }
  flush()
  return <>{blocks}</>
}
