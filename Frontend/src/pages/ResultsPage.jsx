import { useState } from 'react'
import { Download, Loader2, RotateCcw, ShieldAlert } from 'lucide-react'
import PageHeader from '../components/ui/PageHeader.jsx'
import Button from '../components/ui/Button.jsx'
import ErrorState from '../components/ui/ErrorState.jsx'
import ImageComparison from '../components/results/ImageComparison.jsx'
import PredictionCard from '../components/results/PredictionCard.jsx'
import { useAnalysis } from '../context/AnalysisContext.jsx'
import { downloadReport } from '../lib/report.js'
import { getErrorMessage } from '../api/client.js'
import { DISCLAIMER } from '../lib/constants.js'

export default function ResultsPage() {
  const { current } = useAnalysis()
  const [opacity, setOpacity] = useState(0.55)
  const [downloading, setDownloading] = useState(false)
  const [downloadError, setDownloadError] = useState(null)

  if (!current) {
    return (
      <div className="container-site">
        <PageHeader
          eyebrow="Results"
          title="No analysis yet"
          description="Run an analysis to see the prediction, confidence and explainability heatmap here."
        />
        <div className="flex flex-wrap gap-3">
          <Button to="/analyze">Analyze an image</Button>
          <Button to="/history" variant="outline">
            Open history
          </Button>
        </div>
      </div>
    )
  }

  const handleDownload = async () => {
    setDownloading(true)
    setDownloadError(null)
    try {
      await downloadReport(current, { opacity })
    } catch (err) {
      setDownloadError(getErrorMessage(err))
    } finally {
      setDownloading(false)
    }
  }

  return (
    <div className="container-site">
      <PageHeader
        eyebrow="Results"
        title={current.fileName}
        description={`Analyzed ${new Date(current.createdAt).toLocaleString()}`}
        actions={
          <>
            <Button to="/analyze" variant="outline">
              <RotateCcw className="size-4" aria-hidden="true" />
              New analysis
            </Button>
            <Button onClick={handleDownload} disabled={downloading}>
              {downloading ? (
                <Loader2 className="size-4 animate-spin" aria-hidden="true" />
              ) : (
                <Download className="size-4" aria-hidden="true" />
              )}
              Download full PDF report
            </Button>
          </>
        }
      />

      <div
        role="note"
        className="mb-8 flex items-start gap-3 rounded-2xl border border-pink/40 bg-pink/5 px-5 py-4 text-sm text-maroon"
      >
        <ShieldAlert className="mt-0.5 size-5 shrink-0" aria-hidden="true" />
        <p>
          <span className="font-medium">{DISCLAIMER}</span> Heatmaps show model attention, not confirmed pathology.
        </p>
      </div>

      {downloadError && (
        <div className="mb-6">
          <ErrorState title="Report download failed" message={downloadError} onRetry={handleDownload} />
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-[1.8fr_1fr]">
        <ImageComparison entry={current} opacity={opacity} onOpacityChange={setOpacity} />
        <PredictionCard entry={current} />
      </div>

      <section aria-labelledby="recommendation-heading" className="card mt-6 border-pink/30 bg-pink/5">
        <h2 id="recommendation-heading" className="eyebrow">Recommendation</h2>
        <p className="mt-3 max-w-4xl leading-relaxed text-plum">
          {current.recommendation || 'Share this research result and the original scan with a qualified clinician. Do not use the model output alone to make diagnosis or treatment decisions.'}
        </p>
      </section>

      <section aria-labelledby="explanation-heading" className="card mt-6">
        <h2 id="explanation-heading" className="eyebrow">
          Explanation
        </h2>
        <p className="mt-3 max-w-4xl text-pretty leading-relaxed text-plum">
          {current.explanation || 'No textual explanation was returned for this analysis.'}
        </p>
      </section>
    </div>
  )
}
