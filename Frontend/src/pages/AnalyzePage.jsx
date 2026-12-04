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

const MODALITY_WARNINGS = {
  brain_mri: {
    test: 'mri',
    label: 'Switch to MRI',
    title: 'Brain MRI detected',
    message: 'The uploaded image appears to be a brain MRI scan. Pneumonia analysis requires a chest X-ray. Please switch to the MRI test to continue.',
  },
  chest_xray: {
    test: 'pneumonia',
    label: 'Switch to Pneumonia',
    title: 'Chest X-ray detected',
    message: 'The uploaded image appears to be a chest X-ray. Brain tumor analysis requires a brain MRI scan. Please switch to the Pneumonia test to continue.',
  },
}

const IMAGE_ERRORS = {
  UNSUPPORTED_IMAGE: {
    title: 'Unsupported image',
    message: 'This image could not be identified as a supported brain MRI or chest X-ray. Please upload a supported medical scan to continue.',
  },
  UNCERTAIN_MODALITY: {
    title: 'Unable to validate image',
    message: 'The system could not confidently validate this scan for analysis. Please upload a clear, supported medical image.',
    warning: true,
  },
  VALIDATION_SERVICE_UNAVAILABLE: {
    title: 'Validation service unavailable',
    message: 'The medical image validation service is temporarily unavailable. Please try again shortly.',
  },
  SERVICE_UNAVAILABLE: { title: 'Analysis service unavailable' },
  UNSUPPORTED_FILE_FORMAT: { title: 'Unsupported file format' },
  CORRUPTED_IMAGE: { title: 'Corrupted image' },
  IMAGE_TOO_SMALL: { title: 'Image dimensions too small' },
  FILE_TOO_LARGE: { title: 'File size too large' },
  BLANK_IMAGE: { title: 'Blank or near-blank image' },
  IMAGE_TOO_LARGE: { title: 'Image dimensions too large' },
  INVALID_FILE: { title: 'Invalid image file' },
}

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
  const fileInput = useRef(null)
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

  const resetAnalysis = () => {
    requestId.current += 1
    selectionId.current += 1
    setCurrent(null)
    setFileError(null)
    setError(null)
    setStatus('idle')
  }

  const clearFile = () => {
    resetAnalysis()
    setFile(null)
  }

  const changeTest = (value) => {
    resetAnalysis()
    setScanType(value)
  }

  const selectFile = async (f) => {
    clearFile()
    const currentSelection = selectionId.current
    const err = await validateFile(f)
    if (currentSelection !== selectionId.current) return
    if (err) {
      setError(err)
      setStatus('error')
      return
    }
    setFileError(null)
    setFile(f)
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
    setCurrent(null)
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
  const modalityWarning = error?.code === 'MODALITY_MISMATCH' ? MODALITY_WARNINGS[error.detectedModality] : null
  const canSwitch = modalityWarning?.test === error?.suggestedTest && Boolean(modalityWarning?.test) && modalityWarning.test !== scanType
  const errorContent = canSwitch ? modalityWarning : IMAGE_ERRORS[error?.code]
  const canRetry = file && ['VALIDATION_SERVICE_UNAVAILABLE', 'SERVICE_UNAVAILABLE', 'API_UNREACHABLE', 'API_ERROR'].includes(error?.code)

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
              onClear={clearFile}
              inputRef={fileInput}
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
              onChange={changeTest}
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
              title={errorContent?.title || 'Analysis failed'}
              message={errorContent?.message || error?.message}
              warning={canSwitch || errorContent?.warning}
              actionLabel="Retry analysis"
              onRetry={canRetry ? run : undefined}
              actions={!canRetry && (
                <>
                  {canSwitch && (
                    <Button size="sm" onClick={() => changeTest(modalityWarning.test)}>
                      {modalityWarning.label}
                    </Button>
                  )}
                  <Button size="sm" variant="outline" onClick={() => fileInput.current?.click()}>
                    Upload another image
                  </Button>
                </>
              )}
            />
          )}
        </aside>
      </div>
    </div>
  )
}
