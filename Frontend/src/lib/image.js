export function toDataUrl(base64OrUrl, mimeType = 'image/png') {
  if (!base64OrUrl) return null
  if (/^(data:|blob:|https?:)/.test(base64OrUrl)) return base64OrUrl
  return `data:${mimeType};base64,${base64OrUrl}`
}

export function loadImage(src) {
  return new Promise((resolve, reject) => {
    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.onload = () => resolve(img)
    img.onerror = () => reject(new Error('Could not load image'))
    img.src = src
  })
}

/** Flattens the original image with the heatmap at the given opacity into a JPEG data URL. */
export async function composeOverlay(originalSrc, heatmapSrc, opacity = 0.55, size = 512) {
  const canvas = document.createElement('canvas')
  canvas.width = size
  canvas.height = size
  const ctx = canvas.getContext('2d')
  ctx.fillStyle = '#000'
  ctx.fillRect(0, 0, size, size)
  if (originalSrc) {
    const original = await loadImage(originalSrc)
    ctx.drawImage(original, 0, 0, size, size)
  }
  if (heatmapSrc) {
    const heat = await loadImage(heatmapSrc)
    ctx.globalAlpha = opacity
    ctx.drawImage(heat, 0, 0, size, size)
    ctx.globalAlpha = 1
  }
  return canvas.toDataURL('image/jpeg', 0.9)
}

export function isDicom(file) {
  if (!file) return false
  return file.type === 'application/dicom' || /\.(dcm|dicom)$/i.test(file.name)
}

export function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}
