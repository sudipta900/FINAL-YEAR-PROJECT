import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import useSWR from 'swr'
import { Download, Eye, Loader2, ScanLine } from 'lucide-react'
import PageHeader from '../components/ui/PageHeader.jsx'
import Button from '../components/ui/Button.jsx'
import ErrorState from '../components/ui/ErrorState.jsx'
import Skeleton from '../components/ui/Skeleton.jsx'
import { getErrorMessage, getHistory } from '../api/client.js'
import { downloadReport } from '../lib/report.js'
import { useAnalysis } from '../context/AnalysisContext.jsx'

function Thumb({ src, alt }) {
  return (
    <span className="inline-flex size-12 shrink-0 items-center justify-center overflow-hidden rounded-lg bg-plum-900 text-lavender">
      {src ? <img src={src} alt={alt} className="size-full object-cover" /> : <ScanLine className="size-5" aria-hidden="true" />}
    </span>
  )
}

export default function HistoryPage() {
  const { data, error, isLoading, mutate } = useSWR('history', getHistory)
  const [downloadingId, setDownloadingId] = useState(null)
  const [actionError, setActionError] = useState(null)
  const { setCurrent } = useAnalysis()
  const navigate = useNavigate()

  const download = async (entry) => {
    setDownloadingId(entry.id)
    setActionError(null)
    try {
      await downloadReport(entry)
    } catch (err) {
      setActionError(getErrorMessage(err))
    } finally {
      setDownloadingId(null)
    }
  }

  const view = (entry) => {
    setCurrent(entry)
    navigate('/results')
  }

  return (
    <div className="container-site">
      <PageHeader
        eyebrow="History"
        title="Past analyses"
        description="Analysis history is not persisted by this prototype; the list stays empty after a page reload."
        actions={<Button to="/analyze">New analysis</Button>}
      />

      {actionError && (
        <div className="mb-6">
          <ErrorState title="Report download failed" message={actionError} />
        </div>
      )}

      {error ? (
        <ErrorState title="Could not load history" message={getErrorMessage(error)} onRetry={() => mutate()} />
      ) : (
        <div className="card overflow-x-auto p-0">
          <table className="w-full min-w-[760px] text-left text-sm">
            <caption className="sr-only">Analysis history</caption>
            <thead>
              <tr className="border-b border-lavender-light text-xs uppercase tracking-wider text-muted">
                <th scope="col" className="px-6 py-4 font-medium">Image</th>
                <th scope="col" className="px-4 py-4 font-medium">Date</th>
                <th scope="col" className="px-4 py-4 font-medium">Model / Method</th>
                <th scope="col" className="px-4 py-4 font-medium">Prediction</th>
                <th scope="col" className="px-4 py-4 text-right font-medium">Confidence</th>
                <th scope="col" className="px-6 py-4 text-right font-medium">
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody aria-busy={isLoading}>
              {isLoading &&
                Array.from({ length: 4 }, (_, i) => (
                  <tr key={i} className="border-b border-lavender-light last:border-0">
                    <td className="px-6 py-4"><Skeleton className="size-12" /></td>
                    <td className="px-4 py-4"><Skeleton className="h-4 w-24" /></td>
                    <td className="px-4 py-4"><Skeleton className="h-4 w-32" /></td>
                    <td className="px-4 py-4"><Skeleton className="h-4 w-20" /></td>
                    <td className="px-4 py-4"><Skeleton className="ml-auto h-4 w-12" /></td>
                    <td className="px-6 py-4"><Skeleton className="ml-auto h-8 w-40" /></td>
                  </tr>
                ))}
              {data?.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-6 py-12 text-center text-muted">
                    No analyses yet. Run your first one from the Analyze page.
                  </td>
                </tr>
              )}
              {data?.map((entry) => (
                <tr key={entry.id ?? entry.createdAt} className="border-b border-lavender-light transition-colors last:border-0 hover:bg-mist">
                  <td className="px-6 py-4">
                    <span className="flex items-center gap-3">
                      <Thumb src={entry.thumbnail} alt={`Thumbnail of ${entry.fileName}`} />
                      <span className="max-w-[180px] truncate font-medium text-plum">{entry.fileName}</span>
                    </span>
                  </td>
                  <td className="px-4 py-4 text-muted">
                    <time dateTime={entry.createdAt}>{new Date(entry.createdAt).toLocaleDateString()}</time>
                  </td>
                  <td className="px-4 py-4 text-plum">
                    {entry.model}
                    <span className="block text-xs text-muted">{entry.method}</span>
                  </td>
                  <td className="px-4 py-4">
                    <span className="inline-flex rounded-full bg-lavender-light px-2.5 py-1 text-xs font-medium text-maroon">
                      {entry.label}
                    </span>
                  </td>
                  <td className="px-4 py-4 text-right tabular-nums text-plum">{(entry.confidence * 100).toFixed(1)}%</td>
                  <td className="px-6 py-4">
                    <span className="flex justify-end gap-2">
                      {entry.heatmap && (
                        <Button size="sm" variant="ghost" onClick={() => view(entry)}>
                          <Eye className="size-4" aria-hidden="true" />
                          View
                        </Button>
                      )}
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => download(entry)}
                        disabled={downloadingId === entry.id}
                        aria-label={`Download report for ${entry.fileName}`}
                      >
                        {downloadingId === entry.id ? (
                          <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                        ) : (
                          <Download className="size-4" aria-hidden="true" />
                        )}
                        Report
                      </Button>
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
