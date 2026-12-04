import { useEffect, useRef, useState } from 'react'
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
import { getApiError, predict } from '../api/client.js'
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
  const requestId = useRef(0)
  const selectionId = useRef(0)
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

  const selectFile = async (f) => {
    const currentSelection = ++selectionId.current
    requestId.current += 1
    setFile(null)
    setCurrent(null)
    setFileError(null)
    setError(null)
    setStatus('idle')
    const err = await validateFile(f, scanType)
    if (currentSelection !== selectionId.current) return
    setFileError(err)
    setError(null)
    setStatus('idle')
    setCurrent(null)
    setFile(err ? null : f)
  }

  const loadSample = async () => {
    const res = await fetch('/images/sample-chest-xray.png')
    const blob = await res.blob()
    selectFile(new File([blob], 'sample-chest-xray.png', { type: 'image/png' }))
  }

  const run = async () => {
    if (!file) {
      setFileError('Please choose an image to analyze.')
      return
    }
    setStatus('loading')
    setError(null)
    const activeRequest = ++requestId.current
    try {
      const result = await predict({ file, model, method, diseaseType: scanType, includeGradcam: true })
      if (activeRequest !== requestId.current) return
      setCurrent(result)
      mutate('history')
      navigate('/results')
    } catch (err) {
      if (activeRequest !== requestId.current) return
      setError(getApiError(err))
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
        description="Choose a research model for a chest X-ray or brain MRI. Results are not clinical diagnoses."
        actions={<ApiStatus />}
      />

      <div className="grid gap-8 lg:grid-cols-[1.3fr_1fr]">
        <div>
          {loading ? (
            <AnalysisSkeleton model={model} method={method} />
          ) : (
            <Dropzone
              file={file}
              previewUrl={previewUrl}
              onSelect={selectFile}
              onClear={() => { requestId.current += 1; selectionId.current += 1; setFile(null); setCurrent(null); setFileError(null); setError(null); setStatus('idle') }}
              error={fileError}
              scanType={scanType}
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
                requestId.current += 1
                selectionId.current += 1
                setScanType(value)
                setFile(null)
                setFileError(null)
                setError(null)
                setStatus('idle')
                setCurrent(null)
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
            <Button size="lg" onClick={run} disabled={loading} className="mt-2 w-full">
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
          {status === 'error' && (
            <ErrorState
              title={error?.code === 'UNSUPPORTED_IMAGE' ? 'Image not analyzable' : error?.code === 'MODALITY_MISMATCH' ? 'Incorrect image type' : error?.code === 'UNCERTAIN_MODALITY' ? 'Image could not be verified' : error?.code === 'SERVICE_UNAVAILABLE' || error?.code === 'VALIDATION_SERVICE_UNAVAILABLE' ? 'Validation service unavailable' : error?.code === 'INVALID_FILE' ? 'Invalid image file' : 'Analysis failed'}
              message={error?.message}
              actionLabel="Upload another image"
              onRetry={() => { requestId.current += 1; selectionId.current += 1; setFile(null); setFileError(null); setCurrent(null); setStatus('idle'); setError(null) }}
            />
          )}
          {status === 'error' && error?.suggestedTest && (
            <Button size="sm" variant="outline" onClick={() => { setScanType(error.suggestedTest); setFile(null); setFileError(null); setError(null); setStatus('idle'); setCurrent(null); requestId.current += 1; selectionId.current += 1 }}>
              Switch to {error.suggestedTest === 'mri' ? 'MRI' : 'Pneumonia test'}
            </Button>
          )}
        </aside>
      </div>
    </div>
  )
}
