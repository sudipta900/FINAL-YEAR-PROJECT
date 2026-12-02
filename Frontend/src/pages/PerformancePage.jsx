import PageHeader from '../components/ui/PageHeader.jsx'
import useSWR from 'swr'
import { getMetrics, getModelInfo } from '../api/client.js'
import { useMemo, useState } from 'react'

export default function PerformancePage() {
  const [disease, setDisease] = useState('pneumonia')
  const { data, error, isLoading } = useSWR(['metrics', disease], ([, selected]) => getMetrics(selected), { shouldRetryOnError: false })
  const { data: modelInfo } = useSWR('model-info', getModelInfo, { shouldRetryOnError: false })
  const metrics = data?.available ? data : null
  const cards = useMemo(() => metrics ? [
    ['Accuracy', metrics.accuracy], ['Precision', metrics.precision], ['Recall', metrics.recall], ['F1-score', metrics.f1],
    ['ROC-AUC', metrics.roc_auc], ['Sensitivity', metrics.sensitivity], ['Specificity', metrics.specificity],
  ].filter(([, value]) => value != null).map(([label, value]) => ({ label, value: `${(Number(value) * 100).toFixed(2)}%` })) : [], [metrics])
  return (
    <div className="container-site">
      <PageHeader
        eyebrow="Model performance"
        title="Model performance"
        description="Evaluation results from the saved model configuration. Benchmark results do not establish clinical performance."
      />
      <div className="flex flex-col gap-6">
        <label className="card flex max-w-sm flex-col gap-2 text-sm text-muted" htmlFor="performance-disease">Model
          <select id="performance-disease" className="rounded-lg border border-lavender-light bg-white px-3 py-2 text-plum" value={disease} onChange={(event) => setDisease(event.target.value)}>
            <option value="pneumonia">Pneumonia</option><option value="mri">Brain MRI</option>
          </select>
        </label>
        {isLoading ? <div className="card">Loading evaluation results…</div> : !metrics ? <div role="status" className="card"><h2 className="text-lg font-medium">Evaluation metrics unavailable</h2><p className="mt-2 text-sm text-muted">{error ? 'Connect to the backend to view its evaluation.' : data?.message || 'Train and evaluate the model before metrics can be displayed. No sample metrics are shown.'}</p></div> : <>
          <div className="card"><p className="text-sm text-muted">{disease === 'mri' ? 'VGG16-224' : modelInfo?.architecture || 'MobileNetV2'} · {metrics.test_images != null ? `${metrics.test_images} test images` : 'validation metrics from model config'}</p><div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{cards.map(({label,value}) => <div key={label}><p className="text-sm text-muted">{label}</p><p className="mt-1 text-2xl text-plum">{value}</p></div>)}</div></div>
          {metrics.confusion_matrix && <section className="card"><h2 className="text-lg font-medium">Confusion matrix · rows actual, columns predicted</h2><div className="mt-4 grid max-w-sm grid-cols-3 gap-2 text-center"> <span />{['NORMAL','PNEUMONIA'].map(x=><span key={x} className="text-xs">{x}</span>)}{metrics.confusion_matrix.map((row,i)=><FragmentRow key={i} row={row} label={['NORMAL','PNEUMONIA'][i]} />)}</div></section>}
          {metrics.training_history && <div className="grid gap-6 md:grid-cols-2"><HistoryChart history={metrics.training_history} name="accuracy" /><HistoryChart history={metrics.training_history} name="loss" /></div>}
        </>}
      </div>
    </div>
  )
}

function FragmentRow({row,label}) { return <><span className="self-center text-xs">{label}</span>{row.map((value,i)=><span key={i} className="rounded-lg bg-lavender-light p-5 text-xl">{value}</span>)}</> }

function HistoryChart({history,name}) {
  const train=history[name] || []; const validation=history[`val_${name}`] || []
  if (!train.length) return null
  const values=[...train,...validation]; const min=Math.min(...values); const max=Math.max(...values); const span=max-min || 1
  const points=(series)=>series.map((value,i)=>`${series.length===1?10:10+i*280/(series.length-1)},${90-(value-min)/span*75}`).join(' ')
  return <section className="card"><h2 className="text-lg font-medium capitalize">Training {name}</h2><svg viewBox="0 0 300 110" role="img" aria-label={`${name} training and validation history`} className="mt-4 h-40 w-full"><polyline fill="none" stroke="#7B2A5C" strokeWidth="3" points={points(train)} />{validation.length>0 && <polyline fill="none" stroke="#E5237F" strokeWidth="3" points={points(validation)} />}</svg><p className="text-xs text-muted">{validation.length ? 'Training (plum) · Validation (pink)' : 'Training history'}</p></section>
}
