import { getReport, isDemoMode } from '../api/client.js'
import { composeOverlay } from './image.js'
import { DISCLAIMER } from './constants.js'

function saveBlob(blob, filename) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

async function buildLocalReport(entry, opacity) {
  const { jsPDF } = await import('jspdf')
  const doc = new jsPDF({ unit: 'pt', format: 'a4' })
  const plum = [74, 16, 80]
  const margin = 48
  let y = margin

  doc.setFillColor(...plum)
  doc.rect(0, 0, 595, 70, 'F')
  doc.setTextColor(255, 255, 255)
  doc.setFontSize(18)
  doc.text('Lumina XAI — Analysis Report', margin, 44)

  y = 100
  doc.setTextColor(...plum)
  doc.setFontSize(10)
  const meta = [
    ['File', entry.fileName],
    ['Date', new Date(entry.createdAt).toLocaleString()],
    ['Model', entry.model],
    ['Explainability method', entry.method],
    ['Prediction', `${entry.label} (${(entry.confidence * 100).toFixed(1)}%)`],
  ]
  meta.forEach(([k, v]) => {
    doc.setFont('helvetica', 'bold')
    doc.text(`${k}:`, margin, y)
    doc.setFont('helvetica', 'normal')
    doc.text(String(v), margin + 130, y)
    y += 16
  })

  y += 10
  try {
    const original = entry.originalUrl ? await composeOverlay(entry.originalUrl, null, 0, 400) : null
    const overlay = await composeOverlay(entry.originalUrl, entry.heatmap, opacity, 400)
    if (original) doc.addImage(original, 'JPEG', margin, y, 240, 240)
    doc.addImage(overlay, 'JPEG', original ? margin + 259 : margin, y, 240, 240)
    y += 260
  } catch {
    y += 10
  }

  doc.setFont('helvetica', 'bold')
  doc.text('Class probabilities', margin, y)
  y += 16
  doc.setFont('helvetica', 'normal')
  Object.entries(entry.probabilities)
    .sort((a, b) => b[1] - a[1])
    .forEach(([k, v]) => {
      doc.text(`${k}`, margin, y)
      doc.text(`${(v * 100).toFixed(1)}%`, margin + 130, y)
      y += 14
    })

  y += 12
  doc.setFont('helvetica', 'bold')
  doc.text('Explanation', margin, y)
  y += 16
  doc.setFont('helvetica', 'normal')
  const lines = doc.splitTextToSize(entry.explanation || '—', 595 - margin * 2)
  doc.text(lines, margin, y)
  y += lines.length * 13 + 20

  doc.setFillColor(253, 232, 242)
  doc.rect(margin, y, 595 - margin * 2, 30, 'F')
  doc.setTextColor(123, 42, 92)
  doc.setFont('helvetica', 'bold')
  doc.text(DISCLAIMER, margin + 10, y + 19)

  return doc.output('blob')
}

export async function downloadReport(entry, { opacity = 0.55 } = {}) {
  const name = `report-${entry.id ?? Date.now()}.pdf`
  if (!isDemoMode && entry.id) {
    saveBlob(await getReport(entry.id), name)
    return
  }
  saveBlob(await buildLocalReport(entry, opacity), name)
}
