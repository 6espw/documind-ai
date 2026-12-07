import Icon from './Icon'

export default function Sidebar({ t, isOpen, disabled, onClose, onNewConversation, children }) {
  return (
    <>
      {isOpen && (
        <div className="fixed inset-0 z-20 bg-slate-950/60 lg:hidden" onClick={onClose} />
      )}
      <aside
        className={`rail fixed inset-y-0 left-0 z-30 flex w-[min(21rem,90vw)] flex-col bg-frame text-ink transition-[translate,visibility] duration-300 lg:visible lg:static lg:w-[18.500rem] lg:shrink-0 lg:translate-x-0 lg:bg-transparent ${
          isOpen ? 'visible translate-x-0' : 'invisible -translate-x-full'
        }`}
      >
        <div className="flex items-center gap-3 px-4 pt-4 pb-4 lg:px-2 lg:pt-2">
          <img src="/favicon.svg" alt="" className="size-12" />
          <div className="min-w-0 flex-1">
            <h1 className="text-xl leading-tight font-bold">
              DocuMind <span className="text-accent">AI</span>
            </h1>
            <p className="text-xs leading-snug text-muted">{t.subtitle}</p>
          </div>
          <button
            className="rounded-xl p-2 hover:bg-soft lg:hidden"
            onClick={onClose}
            aria-label={t.closeSidebar}
          >
            <Icon name="close" />
          </button>
        </div>

        <div className="px-4 pb-4 lg:px-2">
          <button
            className="brand-gradient flex w-full items-center justify-center gap-2 rounded-xl px-4 py-2.5 font-bold text-white shadow-lg shadow-blue-950/50 transition duration-200 hover:-translate-y-0.5 hover:brightness-110 disabled:opacity-50"
            disabled={disabled}
            onClick={onNewConversation}
          >
            <Icon name="plus" /> {t.newConversation}
          </button>
        </div>

        <div className="flex-1 space-y-6 overflow-y-auto px-4 pb-4 lg:px-2">{children}</div>
      </aside>
    </>
  )
}
