import { CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { MODEL_METRICS, buildRocData } from '../../data/performance.js'

const data = buildRocData()

export default function RocChart() {
  return (
    <section aria-labelledby="roc-heading" className="card">
      <h2 id="roc-heading" className="text-lg font-medium text-plum">
        ROC curves
      </h2>
      <p className="mt-1 text-sm text-muted">True positive rate vs. false positive rate (macro-averaged, held-out test set).</p>
      <div className="mt-6 h-80" role="img" aria-label={`ROC curves: ${MODEL_METRICS.map((m) => `${m.model} AUC ${m.auc}`).join(', ')}`}>
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={data} margin={{ top: 5, right: 10, bottom: 20, left: 0 }}>
            <CartesianGrid stroke="#EDE6F6" />
            <XAxis
              dataKey="fpr"
              type="number"
              domain={[0, 1]}
              tickCount={6}
              stroke="#6B5470"
              fontSize={12}
              label={{ value: 'False positive rate', position: 'insideBottom', offset: -10, fill: '#6B5470', fontSize: 12 }}
            />
            <YAxis
              domain={[0, 1]}
              tickCount={6}
              stroke="#6B5470"
              fontSize={12}
              label={{ value: 'True positive rate', angle: -90, position: 'insideLeft', offset: 15, fill: '#6B5470', fontSize: 12 }}
            />
            <Tooltip
              formatter={(v) => Number(v).toFixed(3)}
              labelFormatter={(l) => `FPR ${l}`}
              contentStyle={{ borderRadius: 12, borderColor: '#C9B6E4', fontFamily: 'Outfit' }}
            />
            <Legend verticalAlign="top" height={32} iconType="plainline" wrapperStyle={{ fontSize: 13 }} />
            {MODEL_METRICS.map((m) => (
              <Line key={m.id} dataKey={m.id} name={`${m.model} (AUC ${m.auc})`} stroke={m.color} strokeWidth={2.5} dot={false} />
            ))}
            <Line dataKey="chance" name="Chance" stroke="#C9B6E4" strokeDasharray="5 5" dot={false} strokeWidth={1.5} />
          </LineChart>
        </ResponsiveContainer>
      </div>
    </section>
  )
}
