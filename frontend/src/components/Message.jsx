import { useState } from 'react'
import CitedText from './CitedText'
import Icon from './Icon'
import SourceList from './SourceList'

export default function Message({ t, message, documents }) {
  const [citation, setCitation] = useState(null)

  // A new object lets the same citation be clicked more than once.
  const showCitation = (number) => setCitation({ number })

  if (message.role === 'user') {
    return (
      <div className="ml-auto w-fit max-w-[85%] animate-appear rounded-2xl rounded-tr-md bg-[#2c50ea] px-5 py-3 text-[1.05rem] leading-relaxed whitespace-pre-wrap text-white shadow-card">
        {message.content}
      </div>
    )
  }

  const isOfflineMatch = message.provider === 'offline' && !message.insufficient
  const notes = message.notes || []

  return (
    <div className="flex animate-appear items-start gap-3">
      <img src="/favicon.svg" alt="" className="mt-1 hidden size-10 @xl:block" />
      <article
        className={`min-w-0 flex-1 overflow-hidden rounded-2xl rounded-tl-md border border-line border-t-[3px] bg-panel shadow-card ${
          message.insufficient ? 'border-t-danger' : 'border-t-accent'
        }`}
      >
        <div className="px-5 py-4">
          {message.insufficient && (
            <p className="mb-2 flex items-center gap-2 font-bold text-danger">
              <Icon name="info" /> {t.insufficient}
            </p>
          )}
          <div className="text-[1.05rem]">
            <CitedText t={t} onCitationClick={showCitation}>
              {message.content}
            </CitedText>
          </div>

          {(isOfflineMatch || notes.length > 0) && (
            <ul className="mt-4 space-y-1.5 text-sm text-muted">
              {isOfflineMatch && (
                <li className="flex gap-2">
                  <Icon name="info" className="mt-0.5 size-4 text-danger" />
                  {t.offlineWarning}
                </li>
              )}
              {notes.map((note) => (
                <li key={note} className="flex gap-2">
                  <Icon name="info" className="mt-0.5 size-4 text-danger" />
                  {t.notes[note]}
                </li>
              ))}
            </ul>
          )}
        </div>

        {message.sources.length > 0 && (
          <div className="border-t border-line bg-page px-5 py-4">
            <SourceList
              t={t}
              sources={message.sources}
              documents={documents}
              citation={citation}
              onClearCitation={() => setCitation(null)}
            />
          </div>
        )}
      </article>
    </div>
  )
}
