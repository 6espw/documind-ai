import Icon from './Icon'

const suggestionStyles = [
  { icon: 'file', color: 'text-primary' },
  { icon: 'spark', color: 'text-accent' },
  { icon: 'check', color: 'text-danger' },
  { icon: 'calendar', color: 'text-primary' },
]

// The picture shows the main idea: each answer leads back to a page.
function TraceArt() {
  return (
    <svg viewBox="0 0 320 270" className="w-full" fill="none" aria-hidden="true">
      <rect
        x="92"
        y="14"
        width="158"
        height="206"
        rx="14"
        className="fill-soft stroke-line"
        transform="rotate(7 171 117)"
      />
      <rect
        x="80"
        y="18"
        width="158"
        height="206"
        rx="14"
        className="fill-panel stroke-line"
        strokeWidth="1.5"
      />
      <path d="M204 18h18v42l-9-9-9 9z" fill="#f0314f" />
      <path
        d="M100 50h62M100 72h84M100 160h116M100 182h92M100 204h50"
        className="stroke-line"
        strokeWidth="7"
        strokeLinecap="round"
      />
      <rect x="92" y="90" width="134" height="50" rx="9" className="fill-accent" opacity=".16" />
      <path
        d="M104 106h108M104 124h74"
        className="stroke-accent"
        strokeWidth="7"
        strokeLinecap="round"
      />
      <path
        d="M92 115C30 115 22 160 34 196"
        pathLength="1"
        strokeDasharray="1"
        className="animate-trace stroke-danger"
        strokeWidth="2.500"
      />
      <circle cx="92" cy="115" r="5" className="fill-danger" />
      <rect x="12" y="196" width="172" height="58" rx="18" fill="#2f55f0" />
      <path
        d="M32 217h104M32 235h70"
        stroke="#fff"
        strokeWidth="6"
        strokeLinecap="round"
        opacity=".9"
      />
      <rect x="146" y="223" width="24" height="22" rx="7" fill="#fff" />
      <text x="158" y="239" textAnchor="middle" fontSize="14" fontWeight="700" fill="#6930dc">
        1
      </text>
    </svg>
  )
}

function Steps({ steps }) {
  return (
    <ol className="grid gap-px overflow-hidden rounded-2xl border border-line bg-line @xl:grid-cols-3">
      {steps.map((step, index) => (
        <li key={step.title} className="bg-panel p-4">
          <p className="font-bold">
            <span className="mr-2 text-danger">{index + 1}</span>
            {step.title}
          </p>
          <p className="mt-1 text-sm leading-relaxed text-muted">{step.text}</p>
        </li>
      ))}
    </ol>
  )
}

function Suggestions({ t, suggestions, disabled, onAsk }) {
  return (
    <section>
      <h3 className="mb-3 text-lg font-bold">{t.suggestedQuestions}</h3>
      <div className="grid gap-3 @xl:grid-cols-2">
        {suggestions.map((suggestion, index) => {
          const { icon, color } = suggestionStyles[index % suggestionStyles.length]
          return (
            <button
              key={suggestion}
              className="group flex items-center gap-3 rounded-2xl border border-line bg-panel p-4 text-left leading-snug font-medium shadow-card transition duration-200 hover:-translate-y-0.5 hover:border-accent disabled:opacity-50"
              disabled={disabled}
              onClick={() => onAsk(suggestion)}
            >
              <span className={`grid size-10 shrink-0 place-items-center rounded-xl bg-soft ${color}`}>
                <Icon name={icon} />
              </span>
              <span className="flex-1">{suggestion}</span>
              <Icon
                name="chevron"
                className="size-4 text-muted transition-transform group-hover:translate-x-1"
              />
            </button>
          )
        })}
      </div>
    </section>
  )
}

export default function Welcome({
  t,
  isOffline,
  hasDocuments,
  suggestions,
  disabled,
  onAsk,
}) {
  return (
    <div className="animate-appear space-y-6 py-2 lg:py-5">
      <div className="grid items-center gap-8 @2xl:grid-cols-[1.5fr_1fr]">
        <div>
          <h2 className="text-4xl leading-[1.08] font-bold text-balance @2xl:text-5xl">
            {t.welcomeStart} <span className="block text-accent">{t.welcomeEnd}</span>
          </h2>
          <p className="mt-4 max-w-xl text-lg leading-relaxed text-muted">{t.welcomeText}</p>
          {!hasDocuments && (
            <p className="mt-4 flex items-center gap-2 font-semibold text-primary">
              <Icon name="upload" /> {t.noDocuments}
            </p>
          )}
        </div>
        <div className="hidden @2xl:block">
          <TraceArt />
        </div>
      </div>

      {isOffline && (
        <div className="flex gap-3 rounded-2xl border border-line border-l-danger border-l-4 bg-panel p-4">
          <Icon name="info" className="mt-0.5 size-5 text-danger" />
          <p className="text-sm leading-relaxed">
            <strong>{t.modes.offline}.</strong> {t.offlineExplanation}
          </p>
        </div>
      )}

      {suggestions.length > 0 ? (
        <Suggestions t={t} suggestions={suggestions} disabled={disabled} onAsk={onAsk} />
      ) : (
        <Steps steps={t.steps} />
      )}
    </div>
  )
}
