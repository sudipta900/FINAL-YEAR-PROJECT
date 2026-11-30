import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useSWRConfig } from 'swr'
import { Loader2, Sparkles } from 'lucide-react'
import PageHeader from '../components/ui/PageHeader.jsx'
import Select from '../components/ui/Select.jsx'
import Button from '../components/ui/Button.jsx'
import ErrorState from '../components/ui/ErrorState.jsx'
import Dropzone, { validateFile } from '../components/analyze/Dropzone.jsx'
import ApiStatus from '../components/analyze/ApiStatus.jsx'
import AnalysisSkeleton from '../components/analyze/AnalysisSkeleton.jsx'
import { MODELS, SCAN_TYPES, XAI_METHODS } from '../lib/constants.js'
import { getErrorMessage, predict } from '../api/client.js'
import { useAnalysis } from '../context/AnalysisContext.jsx'

export default function AnalyzePage() {
  const [file, setFile] = useState(null)
  const [previewUrl, setPreviewUrl] = useState(null)
  const [fileError, setFileError] = useState(null)
  const [scanType, setScanType] = useState('pneumonia')
  const [model, setModel] = useState(MODELS[0].value)
  const [method, setMethod] = useState(XAI_METHODS[0].value)
  const [status, setStatus] = useState('idle')
  const [error, setError] = useState(null)
  const { setCurrent } = useAnalysis()
  const { mutate } = useSWRConfig()
  const navigate = useNavigate()

  useEffect(() => {
    if (!file) {
      setPreviewUrl(null)
      return
    }
    const url = URL.createObjectURL(file)
    setPreviewUrl(url)
    return () => URL.revokeObjectURL(url)
  }, [file])

  const selectFile = (f) => {
    const err = validateFile(f)
    setFileError(err)
    setError(null)
    setFile(err ? null : f)
  }

  const loadSample = async () => {
    const res = await fetch('/images/sample-chest-xray.png')
    const blob = await res.blob()
    selectFile(new File([blob], 'sample-chest-xray.png', { type: 'image/png' }))
  }

  const run = async () => {
    if (scanType !== 'pneumonia') {
      setError(`${SCAN_TYPES.find((type) => type.value === scanType)?.label} analysis is not available yet. Choose Pneumonia test to continue.`)
      setStatus('error')
      return
    }
    if (!file) {
      setFileError('Please choose an image to analyze.')
      return
    }
    setStatus('loading')
    setError(null)
    try {
      const result = await predict({ file, model, method })
      setCurrent(result)
      mutate('history')
      navigate('/results')
    } catch (err) {
      setError(getErrorMessage(err))
      setStatus('error')
    }
  }

  const loading = status === 'loading'
  const methodHint = XAI_METHODS.find((m) => m.value === method)?.hint

  return (
    <div className="container-site">
      <PageHeader
        eyebrow="Analyze"
        title="Upload a medical image"
        description="Choose an imaging test. Pneumonia testing currently analyzes chest X-rays with the available classification model."
        actions={<ApiStatus />}
      />

      <div className="grid gap-8 lg:grid-cols-[1.3fr_1fr]">
        <div>
          {scanType !== 'pneumonia' ? (
            <div role="status" className="card flex min-h-64 flex-col justify-center">
              <h2 className="text-lg font-medium text-plum">{SCAN_TYPES.find((type) => type.value === scanType)?.label} analysis is not available yet</h2>
              <p className="mt-2 text-sm leading-relaxed text-muted">The connected backend currently supports chest X-ray pneumonia testing only. Choose Pneumonia test to upload an image.</p>
            </div>
          ) : loading ? (
            <AnalysisSkeleton model={model} method={method} />
          ) : (
            <Dropzone
              file={file}
              previewUrl={previewUrl}
              onSelect={selectFile}
              onClear={() => setFile(null)}
              error={fileError}
              disabled={loading}
            />
          )}
          {scanType === 'pneumonia' && !file && !loading && (
            <p className="mt-4 text-sm text-muted">
              No scan handy?{' '}
              <button type="button" onClick={loadSample} className="font-medium text-maroon underline underline-offset-4 hover:text-pink">
                Use a sample chest X-ray
              </button>
            </p>
          )}
        </div>

        <aside aria-labelledby="settings-heading" className="flex flex-col gap-6">
          <div className="card flex flex-col gap-5">
            <h2 id="settings-heading" className="text-lg font-medium text-plum">
              Analysis settings
            </h2>
            <Select
              id="scan-type"
              label="Test type"
              value={scanType}
              onChange={(value) => {
                setScanType(value)
                setFile(null)
                setFileError(null)
                setError(null)
                setStatus('idle')
              }}
              options={SCAN_TYPES}
              disabled={loading}
            />
            {scanType === 'pneumonia' && <Select id="model" label="Pneumonia model" value={model} onChange={setModel} options={MODELS} disabled={loading} />}
            {scanType === 'pneumonia' && <Select
              id="method"
              label="Explainability method"
              value={method}
              onChange={setMethod}
              options={XAI_METHODS}
              hint={methodHint}
              disabled
            />}
            <Button size="lg" onClick={run} disabled={loading || scanType !== 'pneumonia'} className="mt-2 w-full">
              {loading ? (
                <>
                  <Loader2 className="size-4 animate-spin" aria-hidden="true" />
                  Analyzing…
                </>
              ) : (
                <>
                  <Sparkles className="size-4" aria-hidden="true" />
                  Run analysis
                </>
              )}
            </Button>
          </div>
          {status === 'error' && <ErrorState title="Analysis failed" message={error} onRetry={run} />}
        </aside>
      </div>
    </div>
  )
}
