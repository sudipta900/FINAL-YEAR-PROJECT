import { MODEL_METRICS } from '../../data/performance.js'

const COLS = [
  ['accuracy', 'Accuracy'],
  ['precision', 'Precision'],
  ['recall', 'Recall'],
  ['f1', 'F1-score'],
  ['auc', 'AUC'],
]

export default function MetricsTable() {
  const best = Object.fromEntries(COLS.map(([k]) => [k, Math.max(...MODEL_METRICS.map((m) => m[k]))]))

  return (
    <section aria-labelledby="metrics-heading" className="card">
      <h2 id="metrics-heading" className="text-lg font-medium text-plum">
        Model comparison
      </h2>
      <p className="mt-1 text-sm text-muted">Best value per metric is highlighted.</p>
      <div className="mt-6 overflow-x-auto">
        <table className="w-full min-w-[600px] text-left text-sm">
          <thead>
            <tr className="border-b border-lavender-light text-xs uppercase tracking-wider text-muted">
              <th scope="col" className="py-3 pr-4 font-medium">
                Model
              </th>
              {COLS.map(([k, l]) => (
                <th key={k} scope="col" className="px-4 py-3 text-right font-medium">
                  {l}
                </th>
              ))}
              <th scope="col" className="py-3 pl-4 text-right font-medium">
                Params
              </th>
            </tr>
          </thead>
          <tbody>
            {MODEL_METRICS.map((m) => (
              <tr key={m.id} id={m.id} className="scroll-mt-32 border-b border-lavender-light last:border-0 target:bg-mist">
                <th scope="row" className="py-4 pr-4 font-medium text-plum">
                  <span className="flex items-center gap-2.5">
                    <span className="size-2.5" style={{ backgroundColor: m.color }} aria-hidden="true" />
                    {m.model}
                  </span>
                </th>
                {COLS.map(([k]) => (
                  <td
                    key={k}
                    className={`px-4 py-4 text-right tabular-nums ${m[k] === best[k] ? 'font-medium text-maroon' : 'text-plum'}`}
                  >
                    {(m[k] * (k === 'auc' ? 1 : 100)).toFixed(k === 'auc' ? 3 : 1)}
                    {k !== 'auc' && '%'}
                  </td>
                ))}
                <td className="py-4 pl-4 text-right tabular-nums text-muted">{m.params}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}
