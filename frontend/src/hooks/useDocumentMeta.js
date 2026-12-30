import { useEffect } from 'react'

const DEFAULT_DESCRIPTION =
  'VoltNexus is an EV battery lifecycle intelligence and circular energy platform built for strict cycle-data validation, per-user asset isolation, and transparent second-life screening.'

export function useDocumentMeta(title, description = DEFAULT_DESCRIPTION) {
  useEffect(() => {
    document.title = title ? `${title} · VoltNexus` : 'VoltNexus · EV Battery Lifecycle Intelligence'
    const metaTag = document.querySelector('meta[name="description"]')
    if (metaTag && description) {
      metaTag.setAttribute('content', description)
    }
  }, [title, description])
}
