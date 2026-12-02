export const NAV = [
  {
    label: 'Solutions',
    items: [
      { label: 'Analyze an image', to: '/analyze', desc: 'Upload a chest X-ray or brain MRI for prediction' },
      { label: 'Results viewer', to: '/results', desc: 'Compare original and heatmap side by side' },
      { label: 'Analysis history', to: '/history', desc: 'Review and re-download past reports' },
    ],
  },
  {
    label: 'Models',
    items: [
      { label: 'Image models', to: '/performance', desc: 'Pneumonia and four-class brain MRI research models' },
      { label: 'Model performance', to: '/performance', desc: 'ROC curves, confusion matrices, metrics' },
    ],
  },
  {
    label: 'Resources',
    items: [
      { label: 'How it works', to: '/#how-it-works', desc: 'From upload to explanation in three steps' },
      { label: 'Explainability methods', to: '/#explainability', desc: 'Class-specific Grad-CAM overlays for both models' },
    ],
  },
  {
    label: 'About',
    items: [
      { label: 'The platform', to: '/#platform', desc: 'Why explainability matters in imaging' },
      { label: 'Disclaimer', to: '/#disclaimer', desc: 'Intended use and limitations' },
    ],
  },
]

export const PAGE_TITLES = {
  '/': 'Overview',
  '/analyze': 'Analyze',
  '/results': 'Results',
  '/performance': 'Model Performance',
  '/history': 'History',
  '/login': 'Log in',
}
