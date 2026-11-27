import { useState } from 'react'
import { CLASSES, CONFUSION, MODEL_METRICS } from '../../data/performance.js'

export default function ConfusionMatrix() {
  const [modelId, setModelId] = useState(MODEL_METRICS[0].id)
  const matrix = CONFUSION[modelId]
  const max = Math.max(...matrix.flat())

  return (
    <section aria-labelledby="cm-heading" className="card">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h2 id="cm-heading" className="text-lg font-medium text-plum">
            Confusion matrix
          </h2>
          <p className="mt-1 text-sm text-muted">Rows: true label · Columns: predicted label</p>
        </div>
        <div role="tablist" aria-label="Select model" className="flex flex-wrap gap-1.5">
          {MODEL_METRICS.map((m) => (
            <button
              key={m.id}
              type="button"
              role="tab"
              aria-selected={modelId === m.id}
              onClick={() => setModelId(m.id)}
              className={`rounded-full border-2 px-3 py-1 text-xs font-medium transition-colors ${
                modelId === m.id ? 'border-pink bg-maroon text-white' : 'border-lavender text-plum hover:border-maroon'
              }`}
            >
              {m.model}
            </button>
          ))}
        </div>
      </div>

      <div className="mt-6 overflow-x-auto">
        <table className="w-full min-w-[420px] border-separate border-spacing-1 text-sm">
          <caption className="sr-only">
            Confusion matrix for {MODEL_METRICS.find((m) => m.id === modelId).model}
          </caption>
          <thead>
            <tr>
              <th scope="col" className="sr-only">
                True label
              </th>
              {CLASSES.map((c) => (
                <th key={c} scope="col" className="px-2 pb-2 text-xs font-medium text-muted">
                  {c}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {matrix.map((row, i) => (
              <tr key={CLASSES[i]}>
                <th scope="row" className="pr-3 text-right text-xs font-medium text-muted">
                  {CLASSES[i]}
                </th>
                {row.map((v, j) => {
                  const t = v / max
                  const diag = i === j
                  return (
                    <td
                      key={j}
                      className={`h-14 text-center tabular-nums ${t > 0.45 ? 'text-white' : 'text-plum'} ${diag ? 'font-medium' : ''}`}
                      style={{ backgroundColor: diag ? `rgba(123,42,92,${0.25 + t * 0.75})` : `rgba(229,35,127,${0.06 + t * 2.5})` }}
                    >
                      {v}
                    </td>
                  )
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
