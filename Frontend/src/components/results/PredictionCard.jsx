import ConfidenceGauge from './ConfidenceGauge.jsx'

export default function PredictionCard({ entry }) {
  const probs = Object.entries(entry.probabilities).sort((a, b) => b[1] - a[1])

  return (
    <section aria-labelledby="prediction-heading" className="card flex flex-col">
      <h2 id="prediction-heading" className="eyebrow">
        Prediction
      </h2>
      <p className="mt-3 text-3xl font-light text-plum">{entry.label}</p>
      <p className="mt-1 text-sm text-muted">
        {entry.model} · {entry.method}
      </p>

      <div className="mt-6">
        <ConfidenceGauge value={entry.confidence} />
        <p className="mt-2 text-center text-sm text-muted">Model confidence; not a clinically validated disease probability</p>
      </div>
      {entry.processingTime != null && <p className="mt-3 text-center text-xs text-muted">Processing time: {Number(entry.processingTime).toFixed(0)} ms</p>}

      {probs.length > 0 && (
        <div className="mt-8 border-t border-lavender-light pt-6">
          <h3 className="text-sm font-medium text-plum">Class probabilities</h3>
          <ul className="mt-4 flex flex-col gap-3.5">
            {probs.map(([name, p], i) => (
              <li key={name}>
                <div className="flex items-center justify-between text-sm">
                  <span className={i === 0 ? 'font-medium text-plum' : 'text-muted'}>{name}</span>
                  <span className="tabular-nums text-plum">{(p * 100).toFixed(1)}%</span>
                </div>
                <div
                  className="mt-1.5 h-2 overflow-hidden rounded-full bg-lavender-light"
                  role="progressbar"
                  aria-label={`${name} probability`}
                  aria-valuenow={Math.round(p * 100)}
                  aria-valuemin={0}
                  aria-valuemax={100}
                >
                  <div
                    className={`h-full rounded-full ${i === 0 ? 'bg-gradient-to-r from-maroon to-pink' : 'bg-lavender'}`}
                    style={{ width: `${p * 100}%`, transition: 'width 600ms ease' }}
                  />
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  )
}
