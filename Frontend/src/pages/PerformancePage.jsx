import PageHeader from '../components/ui/PageHeader.jsx'
import RocChart from '../components/performance/RocChart.jsx'
import ConfusionMatrix from '../components/performance/ConfusionMatrix.jsx'
import MetricsTable from '../components/performance/MetricsTable.jsx'

export default function PerformancePage() {
  return (
    <div className="container-site">
      <PageHeader
        eyebrow="Model performance"
        title="How the models compare"
        description="Evaluation on a held-out chest X-ray test set across four classes: Normal, Pneumonia, COVID-19 and Tuberculosis."
      />
      <div className="flex flex-col gap-6">
        <MetricsTable />
        <div className="grid gap-6 xl:grid-cols-2">
          <RocChart />
          <ConfusionMatrix />
        </div>
      </div>
    </div>
  )
}
