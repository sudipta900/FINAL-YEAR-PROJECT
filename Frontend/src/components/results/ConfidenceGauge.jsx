export default function ConfidenceGauge({ value }) {
  const pct = Math.round(value * 100)
  const r = 80
  const circumference = Math.PI * r
  const offset = circumference * (1 - value)

  return (
    <div className="relative mx-auto w-full max-w-[220px]">
      <svg viewBox="0 0 200 110" className="w-full" role="img" aria-label={`Confidence ${pct} percent`}>
        <defs>
          <linearGradient id="gauge-gradient" x1="0" x2="1">
            <stop offset="0%" stopColor="#7B2A5C" />
            <stop offset="100%" stopColor="#E5237F" />
          </linearGradient>
        </defs>
        <path d="M20 100 A80 80 0 0 1 180 100" fill="none" stroke="#EDE6F6" strokeWidth="16" strokeLinecap="round" />
        <path
          d="M20 100 A80 80 0 0 1 180 100"
          fill="none"
          stroke="url(#gauge-gradient)"
          strokeWidth="16"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={offset}
          style={{ transition: 'stroke-dashoffset 800ms ease' }}
        />
      </svg>
      <div className="absolute inset-x-0 bottom-0 text-center" aria-hidden="true">
        <span className="text-4xl font-light tabular-nums text-plum">{pct}</span>
        <span className="text-lg text-muted">%</span>
      </div>
    </div>
  )
}
