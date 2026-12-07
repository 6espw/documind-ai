import Markdown from 'react-markdown'

const allowedElements = ['p', 'strong', 'em', 'ul', 'ol', 'li', 'code', 'blockquote', 'a']

// Show answers as Markdown and turn [1] into a button that opens source 1.
export default function CitedText({ t, children, onCitationClick }) {
  const text = children.replace(/\[(\d+)\]/g, '[$1](#source-$1)')

  function renderLink({ href, children: label }) {
    const number = href?.match(/^#source-(\d+)$/)?.[1]
    // Links copied from a document stay as plain text, so they cannot be clicked.
    if (!number) return <span>{label}</span>
    return (
      <button
        type="button"
        className="mx-0.5 inline-grid h-6 min-w-6 place-items-center rounded-md rounded-bl-none bg-soft px-1.5 align-text-top text-xs font-bold text-accent transition duration-200 hover:-translate-y-0.5 hover:bg-accent hover:text-panel"
        onClick={() => onCitationClick(Number(number))}
        aria-label={`${t.showSource} ${number}`}
      >
        {number}
      </button>
    )
  }

  return (
    <div className="markdown leading-relaxed">
      <Markdown
        allowedElements={allowedElements}
        unwrapDisallowed
        components={{ a: renderLink }}
      >
        {text}
      </Markdown>
    </div>
  )
}
