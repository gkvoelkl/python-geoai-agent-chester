// Chat answers are Markdown (tables, bold, code). Rendered with marked, then sanitised:
// model output is untrusted text and must not become live HTML. Images are dropped — their
// paths name local files the browser cannot load, and the map beside the chat shows the data.

import DOMPurify from 'dompurify'
import { marked } from 'marked'

marked.use({ gfm: true, breaks: true, renderer: { image: () => '' } })

export function markdown(text: string): string {
  return DOMPurify.sanitize(marked.parse(text, { async: false }) as string)
}
