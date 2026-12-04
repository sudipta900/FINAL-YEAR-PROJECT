import axios from 'axios'
import { toDataUrl } from '../lib/image.js'

export const API_URL = import.meta.env.VITE_API_BASE_URL || 'https://final-year-project2-ozo8.onrender.com';
export const isDemoMode = false
const http = axios.create({ baseURL: API_URL, timeout: 120000 })
const norm = (n) => { const value = Number(n) || 0; return value > 1 ? value / 100 : value }

export function normalizeEntry(raw = {}) {
  const probs = Object.fromEntries(Object.entries(raw.probabilities || {}).map(([key, value]) => [key, norm(value)]))
  return {
    id: raw.id ?? raw.analysis_id ?? null,
    createdAt: raw.createdAt ?? raw.created_at ?? new Date().toISOString(),
    fileName: raw.fileName ?? raw.filename ?? 'image', model: raw.model ?? 'MobileNetV2', method: raw.explanation_method || (raw.heatmap ? 'Grad-CAM' : 'No Grad-CAM'),
    label: raw.prediction ?? raw.label ?? 'Unknown', confidence: norm(raw.confidence), probabilities: probs,
    heatmap: toDataUrl(raw.heatmap, 'image/jpeg'), overlay: toDataUrl(raw.overlay, 'image/jpeg'), explanation: raw.explanation ?? '',
    diseaseType: raw.disease_type ?? 'pneumonia', gradcamAvailable: raw.gradcam_available ?? Boolean(raw.heatmap),
    explanationMethod: raw.explanation_method ?? (raw.heatmap ? 'Grad-CAM' : null), reviewRequired: raw.review_required ?? true,
    processedImage: toDataUrl(raw.processed_image, 'image/jpeg'),
    recommendation: raw.recommendation ?? 'Share this research result and the original scan with a qualified clinician. Do not use the model output alone to make diagnosis or treatment decisions.',
    modelMetrics: raw.model_metrics ?? null, clinicalValidation: raw.clinical_validation ?? false,
    processingTime: raw.processing_time_ms ?? null,
    thumbnail: toDataUrl(raw.thumbnail), originalUrl: raw.originalUrl ?? null,
  }
}

export async function predict({ file, model, diseaseType = 'pneumonia', includeGradcam = true }) {
  const form = new FormData(); form.append('file', file); if (model) form.append('model', model)
  form.append('disease_type', diseaseType); form.append('include_gradcam', String(includeGradcam))
  const { data } = await http.post('/predict', form)
  let modelMetrics = null
  try { modelMetrics = await getMetrics(diseaseType) } catch { /* Prediction remains usable if evaluation metadata is offline. */ }
  return normalizeEntry({ ...data, model_metrics: modelMetrics, fileName: file.name, originalUrl: data.processed_image ? toDataUrl(data.processed_image, 'image/jpeg') : URL.createObjectURL(file) })
}
export async function getMetrics(diseaseType = 'pneumonia') {
  const { data } = await http.get('/metrics', { params: { disease_type: diseaseType }, timeout: 10000 }); return data
}
export async function getModelInfo() {
  const { data } = await http.get('/api/model-info', { timeout: 10000 }); return data
}
export async function getHealth() {
  // Render's free instance sleeps while idle; allow the cold-start to finish.
  const { data } = await http.get('/health', { timeout: 90000 }); return data
}
export async function getHistory() { return [] }
export async function getReport() { throw new Error('Report export is unavailable for this backend.') }
export function getErrorMessage(error) {
  if (axios.isAxiosError(error)) {
    if (error.code === 'ECONNABORTED') return 'The request timed out. The model server may be busy — please try again.'
    if (!error.response) return `Could not reach the API at ${API_URL || '(not configured)'}. Check the backend URL and service status.`
    const detail = error.response.data?.detail ?? error.response.data?.message
    return typeof detail === 'string' ? detail : `Request failed with status ${error.response.status}.`
  }
  return error?.message || 'Something went wrong.'
}

export function getApiError(error) {
  if (axios.isAxiosError(error)) {
    const body = error.response?.data?.detail ?? error.response?.data
    if (!error.response) return { code: 'API_UNREACHABLE', message: getErrorMessage(error) }
    const { status } = error.response
    if (typeof body?.code === 'string' && (status < 500 || body.code === 'VALIDATION_SERVICE_UNAVAILABLE')) {
      return {
        code: body.code,
        message: typeof body.message === 'string' ? body.message : undefined,
        ...(body.code === 'MODALITY_MISMATCH' && {
          detectedModality: body.detected_modality,
          suggestedTest: body.suggested_test,
        }),
      }
    }
    if (status === 503) return { code: 'SERVICE_UNAVAILABLE', message: 'Analysis is temporarily unavailable. Please try again shortly.' }
    if ((status === 400 || status === 413) && typeof body === 'string') {
      return { code: 'INVALID_FILE', message: body }
    }
  }
  return { code: 'API_ERROR', message: 'The request could not be completed. Please try again.' }
}
