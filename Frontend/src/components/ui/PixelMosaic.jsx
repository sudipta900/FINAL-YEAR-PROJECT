import { motion, useReducedMotion } from 'framer-motion'

const TILE = {
  m: 'bg-maroon',
  p: 'bg-pink',
  w: 'bg-white',
  l: 'bg-gradient-to-br from-lavender to-lavender-light',
  d: 'bg-plum',
}

const DEFAULT_PATTERN = [
  ['', '', '', 'l', ''],
  ['', '', 'w', 'p', ''],
  ['', 'l', 'm', 'w', 'l'],
  ['p', 'm', 'w', 'l', ''],
  ['m', 'l', 'p', '', ''],
]

export default function PixelMosaic({ pattern = DEFAULT_PATTERN, tile = 'size-8 sm:size-11', className = '' }) {
  const reduce = useReducedMotion()
  const cols = pattern[0].length
  return (
    <div
      aria-hidden="true"
      className={`grid ${className}`}
      style={{ gridTemplateColumns: `repeat(${cols}, auto)` }}
    >
      {pattern.flatMap((row, r) =>
        row.map((cell, c) => (
          <motion.span
            key={`${r}-${c}`}
            className={`${tile} ${cell ? TILE[cell] : ''}`}
            initial={reduce || !cell ? false : { opacity: 0, scale: 0.6 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.4, delay: 0.3 + (r + c) * 0.05 }}
          />
        )),
      )}
    </div>
  )
}
