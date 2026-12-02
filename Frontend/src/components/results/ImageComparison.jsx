import { useState } from 'react'
import { Maximize2, ZoomIn, ZoomOut } from 'lucide-react'
import HeatmapImage from '../ui/HeatmapImage.jsx'

const MIN = 1
const MAX = 3

export default function ImageComparison({ entry, opacity, onOpacityChange }) {
  const [zoom, setZoom] = useState(1)
  const imgStyle = { transform: `scale(${zoom})`, transition: 'transform 200ms ease' }

  const controlBtn =
    'inline-flex size-9 items-center justify-center rounded-full border border-lavender text-plum transition-colors hover:border-maroon hover:bg-lavender-light disabled:opacity-40'

  return (
    <section aria-labelledby="comparison-heading" className="card">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <h2 id="comparison-heading" className="text-lg font-medium text-plum">
          Original vs. {entry.method} heatmap
        </h2>
        <div className="flex items-center gap-2" role="group" aria-label="Zoom controls">
          <button type="button" className={controlBtn} onClick={() => setZoom((z) => Math.max(MIN, z - 0.5))} disabled={zoom <= MIN} aria-label="Zoom out">
            <ZoomOut className="size-4" aria-hidden="true" />
          </button>
          <span className="w-12 text-center text-sm tabular-nums text-muted" aria-live="polite">
            {zoom.toFixed(1)}×
          </span>
          <button type="button" className={controlBtn} onClick={() => setZoom((z) => Math.min(MAX, z + 0.5))} disabled={zoom >= MAX} aria-label="Zoom in">
            <ZoomIn className="size-4" aria-hidden="true" />
          </button>
          <button type="button" className={controlBtn} onClick={() => setZoom(1)} disabled={zoom === 1} aria-label="Reset zoom">
            <Maximize2 className="size-4" aria-hidden="true" />
          </button>
        </div>
      </div>

      <div className="mt-5 grid gap-4 sm:grid-cols-2">
        <figure>
          <HeatmapImage src={entry.originalUrl} alt={`Original image: ${entry.fileName}`} className="aspect-square rounded-xl" imgStyle={imgStyle} />
          <figcaption className="mt-2 text-sm text-muted">Original</figcaption>
        </figure>
        <figure>
          <HeatmapImage
            src={entry.originalUrl}
            heatmap={entry.gradcamAvailable ? entry.heatmap : null}
            opacity={opacity}
            alt={`${entry.method} heatmap overlay on ${entry.fileName}`}
            className="aspect-square rounded-xl"
            imgStyle={imgStyle}
          />
          <figcaption className="mt-2 flex items-center justify-between text-sm text-muted">
            <span>Heatmap overlay</span>
            <span className="flex items-center gap-1.5" aria-hidden="true">
              <span className="text-xs">Low</span>
              <span className="h-2 w-16 rounded-full bg-gradient-to-r from-blue-600 via-yellow-300 to-red-600" />
              <span className="text-xs">High</span>
            </span>
          </figcaption>
        </figure>
      </div>

      <div className="mt-5">
        <label htmlFor="opacity" className="field-label">
          Heatmap opacity <span className="font-normal text-muted">({Math.round(opacity * 100)}%)</span>
        </label>
        <input
          id="opacity"
          type="range"
          min="0"
          max="1"
          step="0.05"
          value={opacity}
          onChange={(e) => onOpacityChange(Number(e.target.value))}
          className="w-full accent-maroon"
          disabled={!entry.gradcamAvailable}
        />
        {!entry.gradcamAvailable && <p className="mt-2 text-sm text-muted">Grad-CAM was unavailable because no positive activation was found.</p>}
      </div>
    </section>
  )
}
