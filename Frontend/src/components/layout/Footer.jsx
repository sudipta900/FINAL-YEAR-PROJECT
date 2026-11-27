import { Link } from 'react-router-dom'
import Logo from './Logo.jsx'
import { NAV } from './nav.js'
import { DISCLAIMER } from '../../lib/constants.js'

export default function Footer() {
  return (
    <footer className="mt-24 bg-plum-900 text-white">
      <div className="container-site grid gap-12 py-16 md:grid-cols-[1.4fr_repeat(4,1fr)]">
        <div className="max-w-xs">
          <Logo inverted />
          <p className="mt-4 text-sm leading-relaxed text-lavender">
            Explainable deep learning for automated disease detection in medical imaging.
          </p>
        </div>
        {NAV.map((group) => (
          <div key={group.label}>
            <p className="text-sm font-medium text-pink">{group.label}</p>
            <ul className="mt-4 flex flex-col gap-2.5">
              {group.items.map((item) => (
                <li key={item.label}>
                  <Link to={item.to} className="text-sm text-lavender-light transition-colors hover:text-white">
                    {item.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        ))}
      </div>
      <div className="border-t border-white/10">
        <div className="container-site flex flex-col gap-2 py-6 text-xs text-lavender sm:flex-row sm:items-center sm:justify-between">
          <p>© {new Date().getFullYear()} Lumina XAI. Research prototype.</p>
          <p className="font-medium text-white">{DISCLAIMER}</p>
        </div>
      </div>
    </footer>
  )
}
