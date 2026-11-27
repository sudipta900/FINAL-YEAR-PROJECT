import { Link, useLocation } from 'react-router-dom'
import { ChevronRight } from 'lucide-react'
import { PAGE_TITLES } from './nav.js'

export default function Breadcrumbs() {
  const { pathname } = useLocation()
  const current = PAGE_TITLES[pathname] ?? 'Not found'
  const isHome = pathname === '/'

  return (
    <nav aria-label="Breadcrumb" className="container-site pt-5">
      <ol className="flex items-center gap-1.5 text-sm text-muted">
        <li>
          {isHome ? (
            <span>Home</span>
          ) : (
            <Link to="/" className="transition-colors hover:text-maroon">
              Home
            </Link>
          )}
        </li>
        <li aria-hidden="true">
          <ChevronRight className="size-3.5" />
        </li>
        <li aria-current="page" className="font-medium text-plum">
          {current}
        </li>
      </ol>
    </nav>
  )
}
