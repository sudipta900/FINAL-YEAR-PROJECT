import { useRef, useState } from 'react'
import { FileImage, UploadCloud, X } from 'lucide-react'
import { ACCEPTED_TYPES, MAX_FILE_SIZE } from '../../lib/constants.js'
import { formatBytes, isDicom } from '../../lib/image.js'
import HeatmapImage from '../ui/HeatmapImage.jsx'

const ACCEPT = Object.entries(ACCEPTED_TYPES)
  .flatMap(([mime, exts]) => [mime, ...exts])
  .join(',')
const EXTENSIONS = Object.values(ACCEPTED_TYPES).flat()

export function validateFile(file) {
  const ext = `.${file.name.split('.').pop()?.toLowerCase()}`
  if (!EXTENSIONS.includes(ext) && !Object.keys(ACCEPTED_TYPES).includes(file.type)) {
    return 'Unsupported file type. Please upload a PNG, JPEG or DICOM (.dcm) file.'
  }
  if (file.size > MAX_FILE_SIZE) return `File is too large. Maximum size is ${formatBytes(MAX_FILE_SIZE)}.`
  return null
}

export default function Dropzone({ file, previewUrl, onSelect, onClear, error, disabled }) {
  const inputRef = useRef(null)
  const [dragging, setDragging] = useState(false)

  const handleFiles = (files) => {
    const f = files?.[0]
    if (f) onSelect(f)
  }

  if (file) {
    return (
      <div className="card p-4">
        <HeatmapImage
          src={previewUrl}
          alt={`Preview of ${file.name}`}
          className="aspect-square w-full rounded-xl"
        />
        <div className="mt-4 flex items-center justify-between gap-3">
          <div className="flex min-w-0 items-center gap-3">
            <span className="inline-flex size-10 shrink-0 items-center justify-center rounded-lg bg-lavender-light text-maroon">
              <FileImage className="size-5" aria-hidden="true" />
            </span>
            <div className="min-w-0">
              <p className="truncate text-sm font-medium text-plum">{file.name}</p>
              <p className="text-xs text-muted">
                {formatBytes(file.size)} · {isDicom(file) ? 'DICOM' : file.type.replace('image/', '').toUpperCase()}
              </p>
            </div>
          </div>
          <button
            type="button"
            onClick={onClear}
            disabled={disabled}
            aria-label="Remove file"
            className="rounded-full p-2 text-muted transition-colors hover:bg-lavender-light hover:text-plum disabled:opacity-50"
          >
            <X className="size-4" aria-hidden="true" />
          </button>
        </div>
      </div>
    )
  }

  return (
    <div>
      <label
        htmlFor="file-upload"
        onDragOver={(e) => {
          e.preventDefault()
          setDragging(true)
        }}
        onDragLeave={() => setDragging(false)}
        onDrop={(e) => {
          e.preventDefault()
          setDragging(false)
          handleFiles(e.dataTransfer.files)
        }}
        className={`flex aspect-[4/3] cursor-pointer flex-col items-center justify-center gap-4 rounded-2xl border-2 border-dashed p-8 text-center transition-colors ${
          dragging ? 'border-pink bg-pink/5' : error ? 'border-pink/60 bg-white' : 'border-lavender bg-mist hover:border-maroon'
        }`}
      >
        <span className="inline-flex size-14 items-center justify-center bg-maroon text-white">
          <UploadCloud className="size-6" aria-hidden="true" />
        </span>
        <span>
          <span className="block text-lg font-medium text-plum">Drag & drop your scan</span>
          <span className="mt-1 block text-sm text-muted">
            or <span className="font-medium text-maroon underline underline-offset-4">browse files</span>
          </span>
        </span>
        <span className="text-xs text-muted">PNG, JPEG or DICOM · up to {formatBytes(MAX_FILE_SIZE)}</span>
        <input
          ref={inputRef}
          id="file-upload"
          type="file"
          accept={ACCEPT}
          className="sr-only"
          disabled={disabled}
          aria-describedby={error ? 'file-error' : undefined}
          onChange={(e) => {
            handleFiles(e.target.files)
            e.target.value = ''
          }}
        />
      </label>
      {error && (
        <p id="file-error" role="alert" className="mt-2 text-sm text-maroon">
          {error}
        </p>
      )}
    </div>
  )
}
