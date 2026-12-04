import { useState } from 'react'
import { FileImage, UploadCloud, X } from 'lucide-react'
import { ACCEPTED_TYPES, MAX_FILE_SIZE, MIN_IMAGE_HEIGHT, MIN_IMAGE_WIDTH } from '../../lib/constants.js'
import { formatBytes, isDicom } from '../../lib/image.js'
import HeatmapImage from '../ui/HeatmapImage.jsx'

const ACCEPT = Object.entries(ACCEPTED_TYPES)
  .flatMap(([mime, exts]) => [mime, ...exts])
  .join(',')

const UNSUPPORTED_FORMAT = { code: 'UNSUPPORTED_FILE_FORMAT', message: 'Upload a static JPEG, PNG or WebP image.' }

export async function validateFile(file) {
  if (file.size > MAX_FILE_SIZE) {
    return { code: 'FILE_TOO_LARGE', message: `Image exceeds the ${formatBytes(MAX_FILE_SIZE)} upload limit.` }
  }
  try {
    const bytes = new Uint8Array(await file.slice(0, 32).arrayBuffer())
    const isPng = bytes.length >= 8 && [137, 80, 78, 71, 13, 10, 26, 10].every((value, i) => bytes[i] === value)
    const isJpeg = bytes.length >= 3 && bytes[0] === 255 && bytes[1] === 216 && bytes[2] === 255
    const isWebp = bytes.length >= 12 && String.fromCharCode(...bytes.slice(0, 4)) === 'RIFF' && String.fromCharCode(...bytes.slice(8, 12)) === 'WEBP'
    if (!isPng && !isJpeg && !isWebp) return UNSUPPORTED_FORMAT
    if (isWebp) {
      const buffer = await file.arrayBuffer()
      const bytesAll = new Uint8Array(buffer)
      const chunks = new DataView(buffer)
      let offset = 12
      while (offset + 8 <= bytesAll.length) {
        const chunk = String.fromCharCode(...bytesAll.slice(offset, offset + 4))
        const size = chunks.getUint32(offset + 4, true)
        if (chunk === 'ANIM' || chunk === 'ANMF' || (chunk === 'VP8X' && (bytesAll[offset + 8] & 2))) return UNSUPPORTED_FORMAT
        offset += 8 + size + (size % 2)
      }
    }
    const bitmap = await createImageBitmap(file)
    const dimensionsValid = bitmap.width >= MIN_IMAGE_WIDTH && bitmap.height >= MIN_IMAGE_HEIGHT
    bitmap.close()
    if (!dimensionsValid) {
      return { code: 'IMAGE_TOO_SMALL', message: `Image dimensions must be at least ${MIN_IMAGE_WIDTH} × ${MIN_IMAGE_HEIGHT} pixels.` }
    }
    return null
  } catch {
    return { code: 'CORRUPTED_IMAGE', message: 'The uploaded image could not be read. Please upload a new copy.' }
  }
}

export default function Dropzone({ file, previewUrl, onSelect, onClear, error, disabled, inputRef, scanType = 'pneumonia' }) {
  const [dragging, setDragging] = useState(false)

  const handleFiles = (files) => {
    const f = files?.[0]
    if (f) onSelect(f)
  }

  const fileInput = (
    <input
      ref={inputRef}
      id="file-upload"
      type="file"
      accept={ACCEPT}
      className={file ? 'hidden' : 'sr-only'}
      disabled={disabled}
      aria-describedby={error ? 'file-error' : undefined}
      onChange={(e) => {
        handleFiles(e.target.files)
        e.target.value = ''
      }}
    />
  )

  if (file) {
    return (
      <div className="card p-4">
        {fileInput}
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
        <span className="text-xs text-muted">JPG, JPEG, PNG or WebP · up to {formatBytes(MAX_FILE_SIZE)}</span>
        <span className="text-xs text-muted">{scanType === 'mri' ? 'Upload a supported brain MRI scan in JPG, JPEG, PNG or WebP format.' : 'Upload a supported chest X-ray image in JPG, JPEG, PNG or WebP format.'}</span>
        {fileInput}
      </label>
      {error && (
        <p id="file-error" role="alert" className="mt-2 text-sm text-maroon">
          {error}
        </p>
      )}
    </div>
  )
}
