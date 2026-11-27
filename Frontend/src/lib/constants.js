export const DISCLAIMER = 'For research and educational use only. Not a medical diagnosis.'

export const MODELS = [
  { value: 'DenseNet121', label: 'DenseNet121', id: 'densenet121' },
  { value: 'ResNet50', label: 'ResNet50', id: 'resnet50' },
  { value: 'EfficientNet', label: 'EfficientNet', id: 'efficientnet' },
]

export const XAI_METHODS = [
  { value: 'Grad-CAM', label: 'Grad-CAM', hint: 'Class activation from final conv layer gradients' },
  { value: 'Grad-CAM++', label: 'Grad-CAM++', hint: 'Weighted gradients for multiple regions' },
  { value: 'LIME', label: 'LIME', hint: 'Local surrogate over superpixels' },
  { value: 'SHAP', label: 'SHAP', hint: 'Shapley attribution per region' },
]

export const CLASSES = ['Normal', 'Pneumonia', 'COVID-19', 'Tuberculosis']

export const ACCEPTED_TYPES = {
  'image/png': ['.png'],
  'image/jpeg': ['.jpg', '.jpeg'],
  'application/dicom': ['.dcm', '.dicom'],
}

export const MAX_FILE_SIZE = 25 * 1024 * 1024
