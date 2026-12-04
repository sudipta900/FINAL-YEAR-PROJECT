export const DISCLAIMER = 'This application is an academic research prototype. Its predictions are not medical diagnoses and must not replace professional medical advice.'

export const SCAN_TYPES = [
  { value: 'mri', label: 'MRI' },
  { value: 'pneumonia', label: 'Pneumonia test' },
]

export const MODELS = [
  { value: 'mobilenetv2_98', label: 'MobileNetV2 · 97.95% validation accuracy', id: 'mobilenetv2_98' },
]

export const XAI_METHODS = [
  { value: 'Grad-CAM', label: 'Grad-CAM', hint: 'Class activation from final conv layer gradients' },
]

export const CLASSES = ['NORMAL', 'PNEUMONIA']

export const ACCEPTED_TYPES = {
  'image/png': ['.png'],
  'image/jpeg': ['.jpg', '.jpeg'],
  'image/webp': ['.webp'],
}

export const MAX_FILE_SIZE = 10 * 1024 * 1024
const dimension = (value) => {
  const parsed = Number.parseInt(value, 10)
  return Number.isInteger(parsed) && parsed >= 1 && parsed <= 4096 ? parsed : 128
}
export const MIN_IMAGE_WIDTH = dimension(import.meta.env.VITE_MIN_IMAGE_WIDTH)
export const MIN_IMAGE_HEIGHT = dimension(import.meta.env.VITE_MIN_IMAGE_HEIGHT)
