import { ScanLine } from 'lucide-react'

export default function HeatmapImage({ src, heatmap, opacity = 0.55, alt, className = '', imgStyle }) {
  return (
    <div className={`relative overflow-hidden bg-plum-900 ${className}`}>
      <div className="absolute inset-0" style={imgStyle}>
        {src ? (
          <img src={src} alt={alt} className="size-full object-cover" crossOrigin="anonymous" />
        ) : (
          <div className="flex size-full flex-col items-center justify-center gap-2 text-lavender">
            <ScanLine className="size-8" aria-hidden="true" />
            <span className="text-xs">DICOM preview unavailable</span>
          </div>
        )}
        {heatmap && (
          <img
            src={heatmap}
            alt=""
            aria-hidden="true"
            className="absolute inset-0 size-full object-cover mix-blend-screen"
            style={{ opacity }}
          />
        )}
      </div>
    </div>
  )
}
