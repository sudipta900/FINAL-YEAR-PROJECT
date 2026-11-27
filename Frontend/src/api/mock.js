import { CLASSES } from '../lib/constants.js'
import { generateHeatmap, hashString, isDicom, seededRandom } from '../lib/image.js'

const SAMPLE = '/images/sample-chest-xray.png'
const wait = (ms) => new Promise((r) => setTimeout(r, ms))

const REGION_TEXT = {
  Pneumonia: 'consolidation-like opacity in the lower lung fields',
  'COVID-19': 'bilateral, peripheral ground-glass patterns',
  Tuberculosis: 'upper-lobe regions near the apices',
  Normal: 'evenly distributed areas without a dominant focus',
}

function buildExplanation(label, confidence, method) {
  const pct = Math.round(confidence * 100)
  return `The model predicts "${label}" with ${pct}% confidence. The ${method} map highlights ${REGION_TEXT[label]}, which contributed most strongly to this prediction. Warmer colours (red/yellow) show regions with greater influence; cooler or uncoloured areas had little effect. This attribution reflects what the model attended to — not a confirmed clinical finding — and should be reviewed by a qualified radiologist.`
}

function synthesize({ seed, fileName, model, method, createdAt, id, thumbnail }) {
  const rand = seededRandom(seed)
  const raw = CLASSES.map(() => rand() + 0.05)
  raw[Math.floor(rand() * CLASSES.length)] += 2.2
  const total = raw.reduce((a, b) => a + b, 0)
  const probabilities = Object.fromEntries(CLASSES.map((c, i) => [c, raw[i] / total]))
  const [label, confidence] = Object.entries(probabilities).sort((a, b) => b[1] - a[1])[0]
  return {
    id,
    createdAt,
    fileName,
    model,
    method,
    label,
    confidence,
    probabilities,
    heatmap: generateHeatmap(seed),
    explanation: buildExplanation(label, confidence, method),
    thumbnail,
    originalUrl: thumbnail,
  }
}

const SEEDED = [
  { fileName: 'patient-0193-pa.png', model: 'DenseNet121', method: 'Grad-CAM', daysAgo: 1 },
  { fileName: 'case-ct-ward4.jpg', model: 'EfficientNet', method: 'SHAP', daysAgo: 3 },
  { fileName: 'study-7781.dcm', model: 'ResNet50', method: 'Grad-CAM++', daysAgo: 6 },
  { fileName: 'teaching-set-12.png', model: 'DenseNet121', method: 'LIME', daysAgo: 9 },
]

let history = null

function ensureHistory() {
  if (history) return history
  history = SEEDED.map((s, i) =>
    synthesize({
      seed: hashString(s.fileName),
      fileName: s.fileName,
      model: s.model,
      method: s.method,
      id: `demo-${1000 + i}`,
      createdAt: new Date(Date.now() - s.daysAgo * 86400000).toISOString(),
      thumbnail: isDicom({ name: s.fileName }) ? null : SAMPLE,
    }),
  )
  return history
}

export async function predict({ file, model, method }) {
  await wait(1800)
  if (file.size === 0) throw new Error('The uploaded file is empty.')
  const thumbnail = isDicom(file) ? null : URL.createObjectURL(file)
  const entry = synthesize({
    seed: hashString(`${file.name}:${file.size}:${model}:${method}`),
    fileName: file.name,
    model,
    method,
    id: `demo-${Date.now()}`,
    createdAt: new Date().toISOString(),
    thumbnail,
  })
  ensureHistory().unshift(entry)
  return entry
}

export async function getHistory() {
  await wait(500)
  return [...ensureHistory()]
}
