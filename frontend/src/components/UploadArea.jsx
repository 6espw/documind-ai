import { useState } from 'react'
import Icon from './Icon'
import Spinner from './Spinner'

export default function UploadArea({ t, uploads, disabled, onUpload, onDismiss }) {
  const [dragging, setDragging] = useState(false)

  function uploadFiles(fileList) {
    const files = [...fileList]
    if (files.length && !disabled) onUpload(files)
  }

  function handleDrop(event) {
    event.preventDefault()
    setDragging(false)
    uploadFiles(event.dataTransfer.files)
  }

  return (
    <div>
      <label
        className={`group flex items-center gap-3 rounded-2xl border border-dashed p-3 transition duration-200 focus-within:border-accent ${
          dragging ? 'scale-[1.02] border-accent bg-soft' : 'border-muted/60 bg-panel/60'
        } ${disabled ? 'opacity-60' : 'cursor-pointer hover:border-accent hover:bg-panel'}`}
        onDragOver={(event) => {
          event.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={handleDrop}
      >
        <span className="grid size-11 shrink-0 place-items-center rounded-xl bg-soft text-accent transition-transform group-hover:-translate-y-0.5">
          <Icon name="upload" />
        </span>
        <span>
          <span className="block font-bold">{t.upload}</span>
          <span className="block text-xs text-muted">{t.uploadHint}</span>
        </span>
        <input
          type="file"
          accept="application/pdf,.pdf"
          multiple
          className="sr-only"
          disabled={disabled}
          onChange={(event) => {
            uploadFiles(event.target.files)
            event.target.value = ''
          }}
        />
      </label>

      <ul aria-live="polite">
        {uploads.map((upload) => (
          <li
            key={upload.id}
            className="mt-2 flex animate-appear items-center gap-3 rounded-xl border border-line bg-panel px-3 py-2"
          >
            {upload.stage === 'failed' ? (
              <span className="text-danger">
                <Icon name="info" />
              </span>
            ) : (
              <Spinner />
            )}
            <div className="min-w-0 flex-1 text-xs">
              <p className="truncate font-semibold">{upload.name}</p>
              <p className={upload.stage === 'failed' ? 'text-danger' : 'text-muted'}>
                {upload.error || t.stages[upload.stage]}
              </p>
            </div>
            {upload.stage === 'failed' && (
              <button onClick={() => onDismiss(upload.id)} aria-label={t.dismiss}>
                <Icon name="close" className="size-4" />
              </button>
            )}
          </li>
        ))}
      </ul>
    </div>
  )
}
