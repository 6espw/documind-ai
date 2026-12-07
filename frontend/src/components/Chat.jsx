import { useEffect, useRef, useState } from 'react'
import Icon from './Icon'
import Message from './Message'
import Welcome from './Welcome'

// A small page with a line moving down it while the answer is prepared.
function ReadingIndicator({ label }) {
  return (
    <div className="flex animate-appear items-center gap-3 font-medium text-muted" role="status">
      <span className="relative h-10 w-8 overflow-hidden rounded-md border border-line bg-panel shadow-card">
        <span className="absolute inset-x-1.5 top-1.5 h-0.5 animate-reading rounded bg-accent" />
      </span>
      {label}
    </div>
  )
}

export default function Chat({
  t,
  messages,
  documents,
  suggestions,
  isOffline,
  canAsk,
  hasSelection,
  pendingQuestion,
  onAsk,
}) {
  const [question, setQuestion] = useState('')
  const endRef = useRef(null)
  const isWaiting = pendingQuestion !== null
  const canSend = question.trim() && canAsk

  useEffect(() => {
    if (messages.length || pendingQuestion !== null) {
      endRef.current?.scrollIntoView({ block: 'end' })
    }
  }, [messages, pendingQuestion])

  async function submit(event) {
    event.preventDefault()
    if (!canSend) return
    const text = question.trim()
    setQuestion('')
    const succeeded = await onAsk(text)
    // Keep the question after an error so the user can try again.
    if (!succeeded) setQuestion(text)
  }

  function handleKeyDown(event) {
    if (event.key === 'Enter' && !event.shiftKey && !event.nativeEvent.isComposing) {
      submit(event)
    }
  }

  return (
    <main className="flex min-h-0 flex-1 flex-col">
      <div className="flex-1 overflow-y-auto px-4 py-5 lg:px-8" aria-live="polite">
        <div className="@container mx-auto max-w-[54rem] space-y-6">
          {messages.length === 0 && !isWaiting && (
            <Welcome
              t={t}
              isOffline={isOffline}
              hasDocuments={documents.length > 0}
              suggestions={suggestions}
              disabled={!canAsk}
              onAsk={onAsk}
            />
          )}
          {messages.map((message) => (
            <Message key={message.id} t={t} message={message} documents={documents} />
          ))}
          {isWaiting && (
            <>
              <Message t={t} message={{ role: 'user', content: pendingQuestion }} />
              <ReadingIndicator label={t.thinking} />
            </>
          )}
          <div ref={endRef} />
        </div>
      </div>

      <form onSubmit={submit} className="px-4 pb-3 lg:px-8">
        <div className="mx-auto max-w-[54rem]">
          <div className="flex items-end gap-2 rounded-2xl border-2 border-line bg-panel p-2 shadow-float transition-colors duration-200 focus-within:border-accent">
            <textarea
              className="field-sizing-content max-h-40 min-h-12 flex-1 resize-none bg-transparent px-3 py-2.5 text-[1.05rem] leading-relaxed outline-none placeholder:text-muted"
              rows={1}
              maxLength={2000}
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              onKeyDown={handleKeyDown}
              placeholder={t.questionPlaceholder}
              aria-label={t.question}
            />
            <button
              className={`grid size-12 shrink-0 place-items-center rounded-xl transition duration-200 ${
                canSend
                  ? 'brand-gradient text-white hover:scale-105 active:scale-95'
                  : 'bg-soft text-muted'
              }`}
              disabled={!canSend}
              aria-label={t.send}
            >
              <Icon name="send" />
            </button>
          </div>
          <p className="mt-2 text-center text-xs text-muted">
            {hasSelection ? t.checkAnswers : t.selectDocument}
          </p>
        </div>
      </form>
    </main>
  )
}
