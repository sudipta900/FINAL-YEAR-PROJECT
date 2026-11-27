import axios from 'axios'
import * as mock from './mock.js'
import { toDataUrl } from '../lib/image.js'

export const API_URL = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')
export const isDemoMode = !API_URL

const http = axios.create({ baseURL: API_URL, timeout: 120000 })

const normalizeConfidence = (c) => {
  const n = Number(c) || 0
  return n > 1 ? n / 100 : n
}

function normalizeProbabilities(probs = {}) {
  return Object.fromEntries(Object.entries(probs).map(([k, v]) => [k, normalizeConfidence(v)]))
}

export function normalizeEntry(raw = {}) {
  return {
    id: raw.id ?? raw.analysis_id ?? null,
    createdAt: raw.createdAt ?? raw.created_at ?? raw.timestamp ?? new Date().toISOString(),
    fileName: raw.fileName ?? raw.filename ?? raw.file_name ?? 'image',
    model: raw.model ?? '—',
    method: raw.method ?? '—',
    label: raw.label ?? 'Unknown',
    confidence: normalizeConfidence(raw.confidence),
    probabilities: normalizeProbabilities(raw.probabilities),
    heatmap: toDataUrl(raw.heatmap),
    explanation: raw.explanation ?? '',
    thumbnail: toDataUrl(raw.thumbnail ?? raw.thumbnail_url ?? raw.image_url),
    originalUrl: toDataUrl(raw.originalUrl ?? raw.image_url ?? raw.thumbnail),
  }
}

export async function predict({ file, model, method }) {
  if (isDemoMode) return normalizeEntry(await mock.predict({ file, model, method }))
  const form = new FormData()
  form.append('file', file)
  form.append('model', model)
  form.append('method', method)
  const { data } = await http.post('/api/predict', form)
  return normalizeEntry({ ...data, fileName: data.fileName ?? file.name, model, method })
}

export async function getHistory() {
  if (isDemoMode) return (await mock.getHistory()).map(normalizeEntry)
  const { data } = await http.get('/api/history')
  const items = Array.isArray(data) ? data : (data.items ?? data.history ?? [])
  return items.map(normalizeEntry)
}

export async function getReport(id) {
  const { data } = await http.get(`/api/report/${encodeURIComponent(id)}`, { responseType: 'blob' })
  return data
}

export async function getHealth() {
  if (isDemoMode) return { status: 'demo' }
  const { data } = await http.get('/api/health', { timeout: 8000 })
  return data
}

export function getErrorMessage(error) {
  if (axios.isAxiosError(error)) {
    if (error.code === 'ECONNABORTED') return 'The request timed out. The model server may be busy — please try again.'
    if (!error.response) return `Could not reach the API at ${API_URL}. Check that the backend is running.`
    const detail = error.response.data?.detail ?? error.response.data?.message
    return typeof detail === 'string' ? detail : `Request failed with status ${error.response.status}.`
  }
  return error?.message || 'Something went wrong.'
}
