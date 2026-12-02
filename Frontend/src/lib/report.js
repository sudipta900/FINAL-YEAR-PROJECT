import { composeOverlay } from './image.js'
import { DISCLAIMER } from './constants.js'

const PAGE_MARGIN = 44
const FOOTER_HEIGHT = 52

function saveBlob(blob, filename) {
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = filename
  document.body.appendChild(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

function addPageIfNeeded(doc, y, required = 30) {
  const bottom = doc.internal.pageSize.getHeight() - FOOTER_HEIGHT
  if (y + required <= bottom) return y
  doc.addPage()
  return PAGE_MARGIN
}

function addSection(doc, title, y) {
  y = addPageIfNeeded(doc, y, 32)
  doc.setTextColor(74, 16, 80)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(12)
  doc.text(title, PAGE_MARGIN, y)
  return y + 18
}

function addParagraph(doc, text, y, options = {}) {
  const width = doc.internal.pageSize.getWidth() - PAGE_MARGIN * 2
  doc.setFont('helvetica', options.bold ? 'bold' : 'normal')
  doc.setFontSize(options.fontSize || 9.5)
  doc.setTextColor(...(options.color || [69, 53, 72]))
  const lines = doc.splitTextToSize(String(text ?? 'Not provided'), width)
  const lineHeight = options.lineHeight || 13
  for (const line of lines) {
    y = addPageIfNeeded(doc, y, lineHeight)
    doc.text(line, PAGE_MARGIN, y)
    y += lineHeight
  }
  return y + (options.gapAfter ?? 4)
}

function formatMetric(value) {
  if (value == null || !Number.isFinite(Number(value))) return null
  const number = Number(value)
  return `${(number * 100).toFixed(2)}%`
}

function addProbabilityRows(doc, probabilities, y) {
  const width = doc.internal.pageSize.getWidth() - PAGE_MARGIN * 2
  const barWidth = width - 92
  for (const [name, score] of Object.entries(probabilities || {}).sort((a, b) => b[1] - a[1])) {
    y = addPageIfNeeded(doc, y, 32)
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(9)
    doc.setTextColor(69, 53, 72)
    doc.text(String(name), PAGE_MARGIN, y)
    doc.text(`${(Number(score) * 100).toFixed(2)}%`, PAGE_MARGIN + width, y, { align: 'right' })
    doc.setFillColor(239, 230, 244)
    doc.roundedRect(PAGE_MARGIN, y + 5, barWidth, 5, 2, 2, 'F')
    doc.setFillColor(190, 37, 126)
    doc.roundedRect(PAGE_MARGIN, y + 5, Math.max(1, barWidth * Math.max(0, Math.min(1, Number(score)))), 5, 2, 2, 'F')
    y += 22
  }
  return y + 4
}

function addPerformance(doc, metrics, y) {
  y = addSection(doc, 'Model evaluation context', y)
  if (!metrics?.available) {
    return addParagraph(doc, 'Evaluation metrics were not available when this report was generated.', y)
  }
  const isMri = metrics.disease_type === 'mri' || metrics.source === 'saved deployment evaluation config'
  const accuracy = metrics.accuracy ?? metrics.benchmark_accuracy ?? metrics.validation_accuracy
  const accuracyLabel = isMri || metrics.test_images != null ? 'Benchmark/test accuracy' : 'Validation accuracy'
  const rows = [
    [accuracyLabel, formatMetric(accuracy)],
    ['Training accuracy (reported)', formatMetric(metrics.training_accuracy)],
    ['Validation accuracy', formatMetric(metrics.validation_accuracy)],
    ['Precision (macro)', formatMetric(metrics.precision)],
    ['Recall (macro)', formatMetric(metrics.recall)],
    ['F1 score (macro)', formatMetric(metrics.f1)],
    ['ROC-AUC (macro)', formatMetric(metrics.roc_auc)],
    ['Sensitivity', formatMetric(metrics.sensitivity)],
    ['Specificity', formatMetric(metrics.specificity)],
    ['MCC', metrics.mcc == null ? null : Number(metrics.mcc).toFixed(4)],
    ["Cohen's kappa", metrics.cohen_kappa == null ? null : Number(metrics.cohen_kappa).toFixed(4)],
    ['Correct predictions', metrics.correct_predictions == null ? null : String(metrics.correct_predictions)],
    ['Incorrect predictions', metrics.incorrect_predictions == null ? null : String(metrics.incorrect_predictions)],
    ['Evaluation images', metrics.test_images == null ? null : String(metrics.test_images)],
    ['Best epoch', metrics.best_epoch == null ? null : String(metrics.best_epoch)],
    ['Missed tumour images (reported)', metrics.missed_tumours == null ? null : String(metrics.missed_tumours)],
    ['False tumour alerts (reported)', metrics.false_tumour_alerts == null ? null : String(metrics.false_tumour_alerts)],
  ].filter(([, value]) => value != null)

  if (!rows.length) return addParagraph(doc, 'The saved configuration did not contain numeric evaluation metrics.', y)
  for (const [label, value] of rows) {
    y = addPageIfNeeded(doc, y, 17)
    doc.setFontSize(9)
    doc.setTextColor(69, 53, 72)
    doc.setFont('helvetica', 'normal')
    doc.text(label, PAGE_MARGIN, y)
    doc.setFont('helvetica', 'bold')
    doc.text(String(value), PAGE_MARGIN + doc.internal.pageSize.getWidth() - PAGE_MARGIN * 2, y, { align: 'right' })
    y += 15
  }
  if (metrics.external_generalization_verified != null) {
    y = addParagraph(doc, `External generalization verified: ${metrics.external_generalization_verified ? 'Yes' : 'No'}.`, y, { fontSize: 8.5 })
  }
  if (metrics.confusion_matrix) {
    y += 6
    y = addParagraph(doc, `Confusion matrix: ${JSON.stringify(metrics.confusion_matrix)}`, y)
  }
  if (metrics.class_wise_recall) {
    y += 4
    y = addParagraph(doc, `Class-wise recall: ${Object.entries(metrics.class_wise_recall).map(([name, value]) => `${name} ${formatMetric(value)}`).join('; ')}`, y)
  }
  if (metrics.training_history) {
    const history = metrics.training_history
    const last = (key) => Array.isArray(history[key]) && history[key].length ? history[key][history[key].length - 1] : null
    const historySummary = [
      `epochs recorded: ${Math.max(0, ...Object.values(history).filter(Array.isArray).map((series) => series.length))}`,
      last('accuracy') == null ? null : `final training accuracy ${formatMetric(last('accuracy'))}`,
      last('val_accuracy') == null ? null : `final validation accuracy ${formatMetric(last('val_accuracy'))}`,
      last('loss') == null ? null : `final training loss ${Number(last('loss')).toFixed(4)}`,
      last('val_loss') == null ? null : `final validation loss ${Number(last('val_loss')).toFixed(4)}`,
    ].filter(Boolean)
    y += 4
    y = addParagraph(doc, `Training history: ${historySummary.join('; ')}.`, y)
  }
  y += 3
  return addParagraph(doc, `Source: ${metrics.source || 'backend model metrics'}. These metrics describe the saved evaluation and are not a guarantee for this image or for external data.`, y, { fontSize: 8.5, color: [100, 83, 103] })
}

async function buildFullReport(entry, opacity) {
  const { jsPDF } = await import('jspdf')
  const doc = new jsPDF({ unit: 'pt', format: 'a4' })
  const pageWidth = doc.internal.pageSize.getWidth()
  const plum = [74, 16, 80]
  const disease = entry.diseaseType === 'mri' ? 'Brain MRI' : 'Pneumonia chest X-ray'

  doc.setFillColor(...plum)
  doc.rect(0, 0, pageWidth, 78, 'F')
  doc.setTextColor(255, 255, 255)
  doc.setFont('helvetica', 'bold')
  doc.setFontSize(18)
  doc.text('Lumina XAI - Analysis Report', PAGE_MARGIN, 35)
  doc.setFont('helvetica', 'normal')
  doc.setFontSize(10)
  doc.text(disease, PAGE_MARGIN, 57)

  let y = 102
  y = addSection(doc, 'Analysis summary', y)
  const summary = [
    ['Image file', entry.fileName || 'image'],
    ['Analysis date', new Date(entry.createdAt || Date.now()).toLocaleString()],
    ['Disease type', disease],
    ['Model', entry.model || 'Not provided'],
    ['Predicted class', entry.label || 'Not provided'],
    ['Model score', formatMetric(entry.confidence) || 'Not provided'],
    ['Processing time', entry.processingTime == null ? 'Not provided' : `${Number(entry.processingTime).toFixed(1)} ms`],
    ['Explanation method', entry.gradcamAvailable ? (entry.explanationMethod || 'Grad-CAM') : 'Unavailable'],
    ['Clinical validation', entry.clinicalValidation ? 'Validated' : 'Not clinically validated'],
    ['Professional review required', entry.reviewRequired === false ? 'No' : 'Yes'],
  ]
  for (const [label, value] of summary) {
    y = addPageIfNeeded(doc, y, 17)
    doc.setFontSize(9)
    doc.setTextColor(69, 53, 72)
    doc.setFont('helvetica', 'bold')
    doc.text(`${label}:`, PAGE_MARGIN, y)
    doc.setFont('helvetica', 'normal')
    const lines = doc.splitTextToSize(String(value), pageWidth - PAGE_MARGIN * 2 - 125)
    doc.text(lines, PAGE_MARGIN + 125, y)
    y += Math.max(15, lines.length * 12)
  }

  y += 5
  y = addSection(doc, 'Image and explainability', y)
  const imageSize = 220
  if (entry.originalUrl) {
    y = addPageIfNeeded(doc, y, imageSize + 32)
    try {
      const original = await composeOverlay(entry.originalUrl, null, 0, 400)
      doc.addImage(original, 'JPEG', PAGE_MARGIN, y, imageSize, imageSize)
      doc.setFontSize(8)
      doc.text('Processed input image', PAGE_MARGIN, y + imageSize + 13)
      if (entry.gradcamAvailable && entry.heatmap) {
        const overlay = await composeOverlay(entry.originalUrl, entry.heatmap, opacity, 400)
        doc.addImage(overlay, 'JPEG', PAGE_MARGIN + imageSize + 24, y, imageSize, imageSize)
        doc.text(`Grad-CAM overlay (${Math.round(opacity * 100)}% opacity)`, PAGE_MARGIN + imageSize + 24, y + imageSize + 13)
      } else {
        doc.setFont('helvetica', 'italic')
        doc.text('Grad-CAM was unavailable for this result.', PAGE_MARGIN + imageSize + 24, y + 18)
      }
      y += imageSize + 30
    } catch {
      y = addParagraph(doc, 'Image previews could not be embedded in this PDF.', y)
    }
  } else {
    y = addParagraph(doc, 'The processed input image was not available to embed.', y)
  }
  y = addParagraph(doc, 'Grad-CAM highlights model activation. It is not a validated tumour segmentation, pneumonia localization, or confirmed pathology.', y, { fontSize: 8.5 })

  y = addSection(doc, 'Class scores', y)
  y = addParagraph(doc, 'Scores are model outputs and are not calibrated clinical probabilities.', y, { fontSize: 8.5 })
  y = addProbabilityRows(doc, entry.probabilities, y)

  y = addSection(doc, 'Explanation', y)
  y = addParagraph(doc, entry.explanation || 'No textual explanation was returned.', y)

  y = addSection(doc, 'Recommendation', y)
  y = addParagraph(doc, entry.recommendation || 'Share this research result and the original scan with a qualified clinician. Do not use the model output alone to make diagnosis or treatment decisions.', y, { bold: true })

  y = addPerformance(doc, entry.modelMetrics, y)

  y = addSection(doc, 'Limitations and research disclaimer', y)
  y = addParagraph(doc, entry.disclaimer || DISCLAIMER, y)
  y = addParagraph(doc, 'This is an academic research prototype, not a clinically validated diagnostic system. A high model score does not guarantee a correct prediction. Do not use this report alone for diagnosis or treatment decisions.', y, { fontSize: 8.5 })

  const pages = doc.getNumberOfPages()
  for (let page = 1; page <= pages; page += 1) {
    doc.setPage(page)
    const height = doc.internal.pageSize.getHeight()
    doc.setDrawColor(220, 207, 226)
    doc.line(PAGE_MARGIN, height - 40, pageWidth - PAGE_MARGIN, height - 40)
    doc.setTextColor(100, 83, 103)
    doc.setFont('helvetica', 'normal')
    doc.setFontSize(7.5)
    doc.text('Research use only - not a clinical diagnosis', PAGE_MARGIN, height - 26)
    doc.text(`Page ${page} of ${pages}`, pageWidth - PAGE_MARGIN, height - 26, { align: 'right' })
  }
  return doc.output('blob')
}

export async function downloadReport(entry, { opacity = 0.55 } = {}) {
  const cleanName = String(entry.fileName || entry.diseaseType || 'analysis').replace(/[^a-z0-9._-]+/gi, '_').slice(0, 60)
  saveBlob(await buildFullReport(entry, opacity), `lumina-${cleanName}-full-report.pdf`)
}
