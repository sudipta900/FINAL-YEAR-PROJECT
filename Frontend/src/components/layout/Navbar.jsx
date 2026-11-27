import { useEffect, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { ChevronDown, Menu, Search, X } from 'lucide-react'
import { AnimatePresence, motion } from 'framer-motion'
import Button from '../ui/Button.jsx'
import Logo from './Logo.jsx'
import SearchPanel from './SearchPanel.jsx'
import { NAV } from './nav.js'

function DesktopDropdown({ group, open, onToggle, onClose }) {
  const ref = useRef(null)
  const id = `menu-${group.label.toLowerCase()}`

  useEffect(() => {
    if (!open) return
    const onDown = (e) => {
      if (ref.current && !ref.current.contains(e.target)) onClose()
    }
    const onKey = (e) => e.key === 'Escape' && onClose()
    document.addEventListener('mousedown', onDown)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onDown)
      document.removeEventListener('keydown', onKey)
    }
  }, [open, onClose])

  return (
    <div ref={ref} className="relative">
      <button
        type="button"
        aria-expanded={open}
        aria-controls={id}
        onClick={onToggle}
        className="flex items-center gap-1 rounded-full px-3 py-2 text-[15px] text-plum transition-colors hover:text-maroon"
      >
        {group.label}
        <ChevronDown className={`size-4 transition-transform ${open ? 'rotate-180' : ''}`} aria-hidden="true" />
      </button>
      <AnimatePresence>
        {open && (
          <motion.div
            id={id}
            initial={{ opacity: 0, y: -6 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -6 }}
            transition={{ duration: 0.15 }}
            className="absolute left-0 top-full z-50 mt-2 w-80 rounded-2xl border border-lavender-light bg-white p-2 shadow-xl shadow-plum/10"
          >
            <ul>
              {group.items.map((item) => (
                <li key={item.label}>
                  <Link
                    to={item.to}
                    onClick={onClose}
                    className="block rounded-xl px-4 py-3 transition-colors hover:bg-mist"
                  >
                    <span className="block text-[15px] font-medium text-plum">{item.label}</span>
                    <span className="mt-0.5 block text-sm text-muted">{item.desc}</span>
                  </Link>
                </li>
              ))}
            </ul>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}

export default function Navbar() {
  const [openMenu, setOpenMenu] = useState(null)
  const [mobileOpen, setMobileOpen] = useState(false)
  const [searchOpen, setSearchOpen] = useState(false)
  const location = useLocation()

  useEffect(() => {
    setOpenMenu(null)
    setMobileOpen(false)
    setSearchOpen(false)
  }, [location.pathname, location.hash])

  return (
    <header className="sticky top-0 z-40 border-b border-lavender-light bg-white/95 backdrop-blur">
      <nav aria-label="Primary" className="container-site flex h-[72px] items-center justify-between gap-6">
        <Logo />

        <div className="hidden items-center gap-1 lg:flex">
          {NAV.map((group) => (
            <DesktopDropdown
              key={group.label}
              group={group}
              open={openMenu === group.label}
              onToggle={() => setOpenMenu((m) => (m === group.label ? null : group.label))}
              onClose={() => setOpenMenu(null)}
            />
          ))}
        </div>

        <div className="flex items-center gap-2">
          <button
            type="button"
            aria-label="Search"
            aria-expanded={searchOpen}
            onClick={() => setSearchOpen((s) => !s)}
            className="rounded-full p-2.5 text-plum transition-colors hover:bg-lavender-light"
          >
            <Search className="size-5" aria-hidden="true" />
          </button>
          <Button to="/login" variant="outline" size="sm" className="hidden sm:inline-flex">
            Log in
          </Button>
          <Button to="/analyze" size="sm" className="hidden sm:inline-flex">
            Get started
          </Button>
          <button
            type="button"
            aria-label={mobileOpen ? 'Close menu' : 'Open menu'}
            aria-expanded={mobileOpen}
            aria-controls="mobile-menu"
            onClick={() => setMobileOpen((o) => !o)}
            className="rounded-full p-2.5 text-plum transition-colors hover:bg-lavender-light lg:hidden"
          >
            {mobileOpen ? <X className="size-5" aria-hidden="true" /> : <Menu className="size-5" aria-hidden="true" />}
          </button>
        </div>
      </nav>

      <AnimatePresence>{searchOpen && <SearchPanel onClose={() => setSearchOpen(false)} />}</AnimatePresence>

      <AnimatePresence>
        {mobileOpen && (
          <motion.div
            id="mobile-menu"
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: 'auto', opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            className="overflow-hidden border-t border-lavender-light bg-white lg:hidden"
          >
            <div className="container-site flex flex-col gap-6 py-6">
              {NAV.map((group) => (
                <div key={group.label}>
                  <p className="eyebrow">{group.label}</p>
                  <ul className="mt-2">
                    {group.items.map((item) => (
                      <li key={item.label}>
                        <Link to={item.to} className="block py-2 text-base text-plum hover:text-maroon">
                          {item.label}
                        </Link>
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
              <div className="flex gap-3 sm:hidden">
                <Button to="/login" variant="outline" size="sm" className="flex-1">
                  Log in
                </Button>
                <Button to="/analyze" size="sm" className="flex-1">
                  Get started
                </Button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </header>
  )
}
