import Icon from './Icon'

const dotColors = { ai: 'bg-success', mixed: 'bg-amber-500', offline: 'bg-muted' }

function ProviderStatus({ t, status }) {
  if (!status) return null

  const models =
    status.mode === 'offline'
      ? t.offlineDetails
      : [status.llm_model || t.noLlm, status.embedding_model || t.keywordSearch].join(' · ')

  return (
    <div
      className="flex items-center gap-2.5 rounded-xl bg-soft px-3 py-2"
      title={`${models}. ${status.uses_external_ai ? t.externalNotice : t.localNotice}`}
    >
      <span className={`size-2.5 shrink-0 rounded-full ${dotColors[status.mode]}`} />
      <div className="text-xs leading-snug">
        <p className="font-bold">
          {t.modes[status.mode]}
          {status.uses_external_ai && (
            <span className="font-medium text-danger"> · {t.externalLabel}</span>
          )}
        </p>
        <p className="hidden text-muted @3xl:block">{models}</p>
      </div>
    </div>
  )
}

function LanguageButton({ t, language, onChange }) {
  return (
    <button
      className="flex h-11 items-center rounded-xl border border-line p-1 text-sm font-bold transition-colors hover:border-accent"
      onClick={() => onChange(language === 'en' ? 'el' : 'en')}
      aria-label={t.changeLanguage}
      title={t.changeLanguage}
    >
      {['en', 'el'].map((code) => (
        <span
          key={code}
          className={`rounded-lg px-2 py-1 transition-colors ${
            language === code ? 'bg-soft text-primary' : 'text-muted'
          }`}
        >
          {code === 'en' ? 'EN' : 'ΕΛ'}
        </span>
      ))}
    </button>
  )
}

export default function Header({
  t,
  title,
  selectedCount,
  documentCount,
  status,
  theme,
  onThemeChange,
  language,
  onLanguageChange,
  onOpenSidebar,
}) {
  const themeLabel = theme === 'dark' ? t.lightMode : t.darkMode
  const iconButton =
    'grid size-11 shrink-0 place-items-center rounded-xl border border-line transition-colors hover:border-accent hover:text-accent'

  return (
    <header className="@container flex flex-wrap items-center gap-2 border-b border-line bg-panel px-4 py-3 lg:px-6">
      <button
        className={`${iconButton} lg:hidden`}
        onClick={onOpenSidebar}
        aria-label={t.openSidebar}
      >
        <Icon name="menu" />
      </button>

      <div className="mr-auto min-w-0 flex-1 basis-24">
        <p className="truncate font-display text-lg leading-tight font-bold">{title}</p>
        {documentCount > 0 && (
          <p className="truncate text-xs text-muted">
            {t.searchScope(selectedCount, documentCount)}
          </p>
        )}
      </div>

      <div className="order-2 w-full sm:order-none sm:w-auto">
        <ProviderStatus t={t} status={status} />
      </div>
      <LanguageButton t={t} language={language} onChange={onLanguageChange} />
      <button
        className={iconButton}
        onClick={() => onThemeChange(theme === 'dark' ? 'light' : 'dark')}
        aria-label={themeLabel}
        title={themeLabel}
      >
        <Icon name={theme === 'dark' ? 'sun' : 'moon'} />
      </button>
    </header>
  )
}
