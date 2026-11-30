import axios from 'axios'
import { toDataUrl } from '../lib/image.js'

export const API_URL = 'https://final-year-project-y05a.onrender.com'
export const isDemoMode = false
const http = axios.create({ baseURL: API_URL, timeout: 120000 })
const norm = (n) => { const value = Number(n) || 0; return value > 1 ? value / 100 : value }

export function normalizeEntry(raw = {}) {
  const probs = Object.fromEntries(Object.entries(raw.probabilities || {}).map(([key, value]) => [key, norm(value)]))
  return {
    id: raw.id ?? raw.analysis_id ?? null,
    createdAt: raw.createdAt ?? raw.created_at ?? new Date().toISOString(),
    fileName: raw.fileName ?? raw.filename ?? 'image', model: raw.model ?? 'MobileNetV2', method: 'Grad-CAM',
    label: raw.prediction ?? raw.label ?? 'Unknown', confidence: norm(raw.confidence), probabilities: probs,
    heatmap: toDataUrl(raw.heatmap, 'image/jpeg'), overlay: toDataUrl(raw.overlay, 'image/jpeg'), explanation: raw.explanation ?? '',
    processingTime: raw.processing_time_ms ?? null,
    thumbnail: toDataUrl(raw.thumbnail), originalUrl: raw.originalUrl ?? null,
  }
}

export async function predict({ file, model }) {
  const form = new FormData(); form.append('file', file); if (model) form.append('model', model)
  const { data } = await http.post('/api/predict', form)
  return normalizeEntry({ ...data, fileName: file.name, originalUrl: URL.createObjectURL(file) })
}
export async function getMetrics() {
  const { data } = await http.get('/api/metrics', { timeout: 10000 }); return data
}
export async function getModelInfo() {
  const { data } = await http.get('/api/model-info', { timeout: 10000 }); return data
}
export async function getHealth() {
  const { data } = await http.get('/health', { timeout: 8000 }); return data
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
