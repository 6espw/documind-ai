import { useEffect, useRef, useState } from 'react'
import { api } from '../api'
import Icon from './Icon'

function groupByDocument(sources) {
  const groups = new Map()
  for (const source of sources) {
    if (!groups.has(source.document_id)) groups.set(source.document_id, [])
    groups.get(source.document_id).push(source)
  }
  return [...groups.values()]
}

function SourceExcerpt({ t, source, citation, isAvailable }) {
  const excerptRef = useRef(null)
  const isActive = citation?.number === source.number

  // Each click creates a new citation object, so clicking the same number scrolls again.
  useEffect(() => {
    if (isActive) {
      excerptRef.current.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
    }
  }, [citation, isActive])

  return (
    <li
      ref={excerptRef}
      className={`border-l-[3px] px-4 py-3 transition-colors ${
        isActive ? 'border-l-accent bg-soft' : 'border-l-transparent'
      }`}
      aria-current={isActive ? 'true' : undefined}
    >
      <div className="flex items-center gap-2 text-xs">
        <span
          className={`grid h-6 min-w-6 place-items-center rounded-md rounded-bl-none px-1.5 font-bold ${
            isActive ? 'bg-accent text-panel' : 'bg-soft text-accent'
          }`}
        >
          {source.number}
        </span>
        <span className="font-semibold">
          {t.page} {source.page}
        </span>
        {isAvailable && (
          <a
            className="ml-auto inline-flex items-center gap-1 font-semibold text-primary hover:underline"
            href={api.documentUrl(source.document_id, source.page)}
            target="_blank"
            rel="noreferrer"
          >
            {t.openPdf} <Icon name="external" className="size-3.5" />
          </a>
        )}
      </div>

      {(source.quotes || []).map((quote) => (
        <blockquote key={quote} className="mt-2">
          <p className="flex items-center gap-1.5 text-xs font-semibold text-accent">
            <Icon name="quote" className="size-4" /> {t.verifiedQuote}
          </p>
          <p className="mt-0.5 font-medium">“{quote}”</p>
        </blockquote>
      ))}
      <p className="mt-2 text-xs font-semibold text-muted">{t.excerpt}</p>
      <p className="max-h-40 overflow-y-auto text-muted">{source.text}</p>
    </li>
  )
}

function DocumentCard({ t, sources, citation, isAvailable, onClearCitation }) {
  const [isOpen, setIsOpen] = useState(false)
  const pages = [...new Set(sources.map((source) => source.page))].sort((a, b) => a - b)
  const hasCitation = sources.some((source) => source.number === citation?.number)

  useEffect(() => {
    if (hasCitation) setIsOpen(true)
  }, [citation, hasCitation])

  function toggleCard() {
    setIsOpen(!isOpen)
    // Remove the highlight so reopening the card does not scroll to an old citation.
    onClearCitation()
  }

  return (
    <div className="overflow-hidden rounded-xl border border-line bg-panel transition-colors hover:border-accent">
      <button
        className="flex w-full items-center gap-3 px-3 py-2.5 text-left"
        onClick={toggleCard}
        aria-expanded={isOpen}
      >
        <span className="grid size-10 shrink-0 place-items-center rounded-lg bg-soft text-accent">
          <Icon name="file" />
        </span>
        <span className="min-w-0 flex-1">
          <span
            className="block truncate text-sm font-semibold"
            title={sources[0].filename}
          >
            {sources[0].filename}
          </span>
          <span className="block text-xs text-muted">
            {pages.length === 1 ? t.page : t.pages} {pages.join(', ')}
          </span>
        </span>
        <Icon
          name="chevron"
          className={`size-4 text-muted transition-transform ${isOpen ? 'rotate-90' : ''}`}
        />
      </button>

      {isOpen && (
        <div className="animate-appear border-t border-line text-sm leading-relaxed">
          {!isAvailable && <p className="px-4 pt-3 text-danger">{t.documentDeleted}</p>}
          <ul className="divide-y divide-line">
            {sources.map((source) => (
              <SourceExcerpt
                key={source.number}
                t={t}
                source={source}
                citation={citation}
                isAvailable={isAvailable}
              />
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}

export default function SourceList({ t, sources, documents, citation, onClearCitation }) {
  return (
    <div className="space-y-2">
      <h3 className="font-bold">{t.sources}</h3>
      {groupByDocument(sources).map((documentSources) => {
        const documentId = documentSources[0].document_id
        return (
          <DocumentCard
            key={documentId}
            t={t}
            sources={documentSources}
            citation={citation}
            isAvailable={documents.some((doc) => doc.id === documentId)}
            onClearCitation={onClearCitation}
          />
        )
      })}
    </div>
  )
}
