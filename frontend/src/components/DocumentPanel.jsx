import Icon from './Icon'
import UploadArea from './UploadArea'

// A small page. The red bookmark appears when the overview is ready.
function PageThumbnail({ hasOverview }) {
  return (
    <span className="relative block h-11 w-8 shrink-0 space-y-1 rounded-md bg-white px-1.5 pt-4 shadow-md">
      <span className="block h-0.5 rounded bg-indigo-300" />
      <span className="block h-0.5 rounded bg-indigo-200" />
      <span className="block h-0.5 w-2/3 rounded bg-indigo-200" />
      {hasOverview && (
        <span className="absolute top-0 right-1.5 h-3.5 w-2 bg-rose-500 [clip-path:polygon(0_0,100%_0,100%_100%,50%_70%,0_100%)]" />
      )}
    </span>
  )
}

function DocumentItem({
  t,
  document,
  selected,
  active,
  busy,
  onToggle,
  onOpen,
  onReindex,
  onDelete,
}) {
  return (
    <li
      className={`group rounded-2xl border p-2.5 transition duration-200 ${
        active
          ? 'border-accent bg-soft'
          : 'border-line/70 bg-panel/70 hover:border-muted/70 hover:bg-panel'
      }`}
    >
      <div className="flex items-center gap-2.5">
        <input
          type="checkbox"
          className="size-4 shrink-0 accent-primary"
          checked={selected}
          disabled={document.needs_reindex}
          onChange={() => onToggle(document.id)}
          aria-label={document.filename}
        />
        <button
          className="flex min-w-0 flex-1 items-center gap-2.5 rounded-lg text-left"
          onClick={() => onOpen(document.id)}
          aria-label={`${t.showOverview}: ${document.filename}`}
        >
          <PageThumbnail hasOverview={Boolean(document.overview)} />
          <span className="min-w-0">
            <span
              className="line-clamp-2 text-sm leading-snug font-semibold break-words"
              title={document.filename}
            >
              {document.filename}
            </span>
            <span className="block text-xs text-muted">
              {document.page_count} {t.pages}
            </span>
            {document.overview && (
              <span className="block text-xs text-success">{t.overviewReady}</span>
            )}
          </span>
        </button>
        <button
          className="rounded-lg p-1 text-muted transition hover:text-danger focus-visible:opacity-100 disabled:opacity-40 lg:opacity-0 lg:group-hover:opacity-100"
          disabled={busy}
          onClick={() => onDelete(document.id)}
          aria-label={`${t.deleteDocument}: ${document.filename}`}
          title={t.deleteDocument}
        >
          <Icon name="trash" className="size-4" />
        </button>
      </div>

      {document.removed_count > 0 && (
        <p className="mt-2 flex gap-1.5 text-xs text-danger">
          <Icon name="info" className="size-4" />
          <span>
            {document.removed_count} {t.removed}
          </span>
        </p>
      )}
      {document.needs_reindex && (
        <div className="mt-2 text-xs">
          <p className="text-danger">{t.needsReindex}</p>
          <button
            className="mt-1 flex items-center gap-1 font-semibold text-primary hover:underline disabled:opacity-50"
            disabled={busy}
            onClick={() => onReindex(document.id)}
          >
            <Icon name="refresh" className="size-3.5" /> {t.reindex}
          </button>
        </div>
      )}
    </li>
  )
}

export default function DocumentPanel({
  t,
  documents,
  uploads,
  showGeminiNotice,
  selectedIds,
  activeId,
  busy,
  onSelectionChange,
  onUpload,
  onDismissUpload,
  onOpen,
  onReindex,
  onDelete,
}) {
  const availableIds = documents.filter((doc) => !doc.needs_reindex).map((doc) => doc.id)
  const allSelected = availableIds.length > 0 && selectedIds.length === availableIds.length

  function toggleDocument(id) {
    onSelectionChange(
      selectedIds.includes(id)
        ? selectedIds.filter((selectedId) => selectedId !== id)
        : [...selectedIds, id],
    )
  }

  return (
    <section aria-labelledby="documents-title">
      <h2 id="documents-title" className="mb-3 text-lg font-bold">
        {t.documents}
      </h2>
      <UploadArea
        t={t}
        uploads={uploads}
        disabled={busy}
        onUpload={onUpload}
        onDismiss={onDismissUpload}
      />
      {showGeminiNotice && (
        <p className="mt-3 flex gap-2 text-xs leading-relaxed text-muted">
          <Icon name="info" className="size-4 text-danger" />
          <span>{t.geminiNotice}</span>
        </p>
      )}

      {documents.length > 0 && (
        <>
          <div className="mt-4 mb-2 flex items-center justify-between px-2.5 text-xs text-muted">
            <label className="flex cursor-pointer items-center gap-2.5">
              <input
                type="checkbox"
                className="size-4 accent-primary"
                checked={allSelected}
                onChange={() => onSelectionChange(allSelected ? [] : availableIds)}
              />
              {t.selectAll}
            </label>
            <span>
              {selectedIds.length} {t.selected}
            </span>
          </div>
          <ul className="space-y-2">
            {documents.map((document) => (
              <DocumentItem
                key={document.id}
                t={t}
                document={document}
                selected={selectedIds.includes(document.id)}
                active={document.id === activeId}
                busy={busy}
                onToggle={toggleDocument}
                onOpen={onOpen}
                onReindex={onReindex}
                onDelete={onDelete}
              />
            ))}
          </ul>
        </>
      )}
    </section>
  )
}
