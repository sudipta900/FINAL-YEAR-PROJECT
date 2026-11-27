import { CLASSES } from '../lib/constants.js'

export const MODEL_METRICS = [
  { id: 'densenet121', model: 'DenseNet121', accuracy: 0.927, precision: 0.918, recall: 0.931, f1: 0.924, auc: 0.962, params: '8.0M', color: '#7B2A5C' },
  { id: 'resnet50', model: 'ResNet50', accuracy: 0.904, precision: 0.897, recall: 0.902, f1: 0.899, auc: 0.938, params: '25.6M', color: '#E5237F' },
  { id: 'efficientnet', model: 'EfficientNet', accuracy: 0.918, precision: 0.912, recall: 0.915, f1: 0.913, auc: 0.951, params: '5.3M', color: '#9B7FC7' },
]

/** ROC points for y = x^a, where a is derived so the curve's area equals the model's AUC. */
export function buildRocData() {
  const steps = 40
  return Array.from({ length: steps + 1 }, (_, i) => {
    const fpr = i / steps
    const row = { fpr: Number(fpr.toFixed(3)), chance: fpr }
    MODEL_METRICS.forEach((m) => {
      const a = 1 / m.auc - 1
      row[m.id] = fpr === 0 ? 0 : Number(Math.pow(fpr, a).toFixed(4))
    })
    return row
  })
}

export const CONFUSION = {
  densenet121: [
    [412, 14, 6, 3],
    [11, 386, 17, 8],
    [5, 15, 298, 4],
    [2, 9, 3, 207],
  ],
  resnet50: [
    [401, 19, 10, 5],
    [16, 372, 23, 11],
    [8, 21, 287, 6],
    [4, 12, 5, 200],
  ],
  efficientnet: [
    [408, 16, 7, 4],
    [13, 380, 20, 9],
    [6, 17, 294, 5],
    [3, 10, 4, 204],
  ],
}

export { CLASSES }
