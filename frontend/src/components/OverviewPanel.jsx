import { useState } from 'react'
import CitedText from './CitedText'
import Icon from './Icon'
import SourceList from './SourceList'
import Spinner from './Spinner'

function SectionTitle({ icon, children }) {
  return (
    <h3 className="mb-3 flex items-center gap-2 text-lg font-bold">
      <Icon name={icon} className="size-5 text-accent" /> {children}
    </h3>
  )
}

function Notice({ children }) {
  return (
    <p className="flex gap-2 text-sm text-muted">
      <Icon name="info" className="mt-0.5 size-4 text-danger" /> {children}
    </p>
  )
}

function OverviewContent({ t, overview, documents, canAsk, onAsk }) {
  const [citation, setCitation] = useState(null)

  // A new object lets the same citation be clicked more than once.
  const showCitation = (number) => setCitation({ number })

  return (
    <div className="animate-appear space-y-6">
      {overview.is_partial && <Notice>{t.partialOverview}</Notice>}
      {overview.removed_count > 0 && <Notice>{t.notes.unverified_removed}</Notice>}

      {overview.summary && (
        <section className="rounded-2xl border border-line bg-panel p-4 shadow-card">
          <SectionTitle icon="file">{t.summary}</SectionTitle>
          <CitedText t={t} onCitationClick={showCitation}>
            {overview.summary}
          </CitedText>
        </section>
      )}

      {overview.key_points.length > 0 && (
        <section>
          <SectionTitle icon="spark">{t.keyPoints}</SectionTitle>
          <ul className="ml-1.5 space-y-4 border-l-2 border-line">
            {overview.key_points.map((point) => (
              <li key={point} className="relative pl-5">
                <span className="absolute top-2 -left-[7px] size-3 rounded-full border-2 border-page bg-accent" />
                <CitedText t={t} onCitationClick={showCitation}>
                  {point}
                </CitedText>
              </li>
            ))}
          </ul>
        </section>
      )}

      {overview.suggested_questions.length > 0 && (
        <section>
          <SectionTitle icon="chat">{t.suggestedQuestions}</SectionTitle>
          <div className="divide-y divide-line overflow-hidden rounded-2xl border border-line bg-panel">
            {overview.suggested_questions.map((question) => (
              <button
                key={question}
                className="group flex w-full items-center gap-3 px-4 py-3 text-left text-sm font-medium transition-colors hover:bg-soft disabled:opacity-50"
                disabled={!canAsk}
                onClick={() => onAsk(question)}
              >
                <span className="flex-1">{question}</span>
                <Icon
                  name="chevron"
                  className="size-4 text-accent transition-transform group-hover:translate-x-0.5"
                />
              </button>
            ))}
          </div>
        </section>
      )}

      <SourceList
        t={t}
        sources={overview.sources}
        documents={documents}
        citation={citation}
        onClearCitation={() => setCitation(null)}
      />
    </div>
  )
}

export default function OverviewPanel({
  t,
  document,
  documents,
  language,
  hasLlm,
  isCreating,
  busy,
  canAsk,
  onCreate,
  onAsk,
  onClose,
}) {
  const { overview } = document
  const languageChanged = overview && overview.language !== language

  return (
    <aside
      className="fixed inset-y-0 right-0 z-30 flex w-full max-w-md animate-appear flex-col overflow-hidden bg-page shadow-2xl xl:static xl:w-[22rem] xl:shrink-0 xl:rounded-3xl"
      aria-label={t.overview}
    >
      <div className="relative bg-[#2340bd] p-5 pr-16 text-white">
        {/* The red bookmark matches the one in the logo. */}
        <span className="absolute top-0 left-5 h-9 w-5 bg-[#f0314f] [clip-path:polygon(0_0,100%_0,100%_100%,50%_75%,0_100%)]" />
        <p className="ml-9 text-sm font-medium text-blue-100">{t.overview}</p>
        <h2 className="mt-3 text-xl leading-snug font-bold break-words">
          {document.filename}
        </h2>
        <p className="mt-1 text-sm text-blue-100">
          {document.page_count} {t.pages}
        </p>
        <button
          className="absolute top-4 right-4 rounded-xl p-2 transition-colors hover:bg-white/15 focus-visible:outline-white"
          onClick={onClose}
          aria-label={t.closeOverview}
        >
          <Icon name="close" />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-5">
        {overview && (
          <OverviewContent
            key={document.id}
            t={t}
            overview={overview}
            documents={documents}
            canAsk={canAsk}
            onAsk={onAsk}
          />
        )}

        {!hasLlm && !overview && (
          <p className="leading-relaxed text-muted">{t.overviewNeedsAi}</p>
        )}
        {hasLlm && !overview && !isCreating && (
          <p className="leading-relaxed text-muted">{t.noOverview}</p>
        )}
        {isCreating && (
          <p className="my-4 flex items-center gap-3 text-sm text-muted" role="status">
            <Spinner /> {t.stages.overview}
          </p>
        )}
        {hasLlm && !isCreating && (!overview || languageChanged) && (
          <button
            className="brand-gradient mt-5 flex w-full items-center justify-center gap-2 rounded-xl px-4 py-3 font-bold text-white transition duration-200 hover:brightness-110 disabled:opacity-50"
            disabled={busy || document.needs_reindex}
            onClick={() => onCreate(document.id)}
          >
            <Icon name="spark" />
            {overview ? t.translateOverview : t.createOverview}
          </button>
        )}
      </div>
    </aside>
  )
}
