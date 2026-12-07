import Icon from './Icon'

export default function ConversationList({
  t,
  conversations,
  activeId,
  disabled,
  onSelect,
  onDelete,
}) {
  return (
    <section aria-labelledby="conversations-title">
      <h2 id="conversations-title" className="mb-2 text-lg font-bold">
        {t.conversations}
      </h2>
      {conversations.length === 0 && (
        <p className="text-sm text-muted">{t.noConversations}</p>
      )}

      <ul className="space-y-0.5">
        {conversations.map((conversation) => {
          const isActive = conversation.id === activeId
          return (
            <li
              key={conversation.id}
              className={`group flex items-center rounded-xl transition-colors ${
                isActive ? 'bg-soft font-semibold' : 'text-muted hover:bg-panel hover:text-ink'
              }`}
            >
              <button
                className="flex min-w-0 flex-1 items-center gap-2.5 rounded-xl px-2.5 py-2 text-left text-sm disabled:opacity-60"
                disabled={disabled}
                onClick={() => onSelect(conversation.id)}
                aria-current={isActive ? 'true' : undefined}
                title={conversation.title}
              >
                <Icon name="chat" className={`size-4 ${isActive ? 'text-accent' : ''}`} />
                <span className="truncate">{conversation.title}</span>
              </button>
              <button
                className="mr-1 rounded-lg p-1.5 text-muted transition hover:text-danger focus-visible:opacity-100 disabled:opacity-40 lg:opacity-0 lg:group-hover:opacity-100"
                disabled={disabled}
                onClick={() => onDelete(conversation.id)}
                aria-label={`${t.deleteConversation}: ${conversation.title}`}
                title={t.deleteConversation}
              >
                <Icon name="trash" className="size-4" />
              </button>
            </li>
          )
        })}
      </ul>
    </section>
  )
}
