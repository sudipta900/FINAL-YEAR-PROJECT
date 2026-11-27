const clamp01 = (v) => Math.max(0, Math.min(1, v))

export function hashString(str) {
  let h = 2166136261
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i)
    h = Math.imul(h, 16777619)
  }
  return h >>> 0
}

export function seededRandom(seed) {
  let a = seed >>> 0
  return () => {
    a = (a + 0x6d2b79f5) >>> 0
    let t = a
    t = Math.imul(t ^ (t >>> 15), t | 1)
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61)
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

function jet(t) {
  return [
    clamp01(1.5 - Math.abs(4 * t - 3)) * 255,
    clamp01(1.5 - Math.abs(4 * t - 2)) * 255,
    clamp01(1.5 - Math.abs(4 * t - 1)) * 255,
  ]
}

/** Synthesises a Grad-CAM-like heatmap PNG (data URL) used in demo mode. */
export function generateHeatmap(seed, size = 256) {
  const rand = seededRandom(seed)
  const blobs = Array.from({ length: 2 + Math.floor(rand() * 2) }, () => ({
    x: 0.28 + rand() * 0.44,
    y: 0.3 + rand() * 0.4,
    r: 0.09 + rand() * 0.1,
    w: 0.55 + rand() * 0.45,
  }))

  const canvas = document.createElement('canvas')
  canvas.width = size
  canvas.height = size
  const ctx = canvas.getContext('2d')
  const img = ctx.createImageData(size, size)

  for (let py = 0; py < size; py++) {
    for (let px = 0; px < size; px++) {
      const x = px / size
      const y = py / size
      let v = 0
      for (const b of blobs) {
        const d2 = (x - b.x) ** 2 + (y - b.y) ** 2
        v += b.w * Math.exp(-d2 / (2 * b.r * b.r))
      }
      v = clamp01(v)
      const [r, g, bl] = jet(v)
      const i = (py * size + px) * 4
      img.data[i] = r
      img.data[i + 1] = g
      img.data[i + 2] = bl
      img.data[i + 3] = v < 0.06 ? 0 : Math.round(clamp01(v * 1.25) * 230)
    }
  }
  ctx.putImageData(img, 0, 0)
  return canvas.toDataURL('image/png')
}

export function toDataUrl(base64OrUrl) {
  if (!base64OrUrl) return null
  if (/^(data:|blob:|https?:|\/)/.test(base64OrUrl)) return base64OrUrl
  return `data:image/png;base64,${base64OrUrl}`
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
