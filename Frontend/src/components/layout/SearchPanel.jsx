import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { motion } from 'framer-motion'
import { ArrowRight, Search } from 'lucide-react'
import { NAV } from './nav.js'

const ALL = NAV.flatMap((g) => g.items.map((i) => ({ ...i, group: g.label })))

export default function SearchPanel({ onClose }) {
  const [query, setQuery] = useState('')
  const inputRef = useRef(null)
  const navigate = useNavigate()

  useEffect(() => {
    inputRef.current?.focus()
    const onKey = (e) => e.key === 'Escape' && onClose()
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  }, [onClose])

  const results = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return ALL
    return ALL.filter((i) => `${i.label} ${i.desc} ${i.group}`.toLowerCase().includes(q))
  }, [query])

  return (
    <motion.div
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      exit={{ opacity: 0, y: -8 }}
      className="border-t border-lavender-light bg-white shadow-lg shadow-plum/5"
    >
      <div className="container-site py-5">
        <form
          role="search"
          onSubmit={(e) => {
            e.preventDefault()
            if (results[0]) navigate(results[0].to)
          }}
          className="flex items-center gap-3 rounded-full border border-lavender px-5 py-3 focus-within:border-pink"
        >
          <Search className="size-5 text-maroon" aria-hidden="true" />
          <label htmlFor="site-search" className="sr-only">
            Search the platform
          </label>
          <input
            id="site-search"
            ref={inputRef}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search pages, models, methods…"
            className="flex-1 bg-transparent text-base text-plum placeholder:text-muted focus:outline-none"
          />
        </form>
        <ul className="mt-3 grid gap-1 sm:grid-cols-2 lg:grid-cols-3" aria-live="polite">
          {results.length === 0 && <li className="px-4 py-3 text-sm text-muted">No matches for “{query}”.</li>}
          {results.map((r) => (
            <li key={r.label}>
              <Link
                to={r.to}
                className="group flex items-center justify-between rounded-xl px-4 py-3 transition-colors hover:bg-mist"
              >
                <span>
                  <span className="block text-sm font-medium text-plum">{r.label}</span>
                  <span className="block text-xs text-muted">{r.group}</span>
                </span>
                <ArrowRight className="size-4 text-pink opacity-0 transition-opacity group-hover:opacity-100" aria-hidden="true" />
              </Link>
            </li>
          ))}
        </ul>
      </div>
    </motion.div>
  )
}
