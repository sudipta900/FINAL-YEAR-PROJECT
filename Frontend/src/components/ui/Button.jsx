import { Link } from 'react-router-dom'

const VARIANTS = {
  primary:
    'bg-maroon text-white border-2 border-pink hover:bg-maroon-600 disabled:opacity-60 disabled:hover:bg-maroon',
  outline: 'bg-transparent text-plum border-2 border-plum hover:bg-plum hover:text-white disabled:opacity-60',
  ghost: 'bg-transparent text-plum border-2 border-transparent hover:bg-lavender-light disabled:opacity-60',
  light: 'bg-white text-plum border-2 border-white hover:bg-lavender-light',
}

const SIZES = {
  sm: 'px-4 py-1.5 text-sm',
  md: 'px-6 py-2.5 text-[15px]',
  lg: 'px-8 py-3 text-base',
}

export default function Button({ to, href, variant = 'primary', size = 'md', className = '', children, ...props }) {
  const cls = `inline-flex items-center justify-center gap-2 rounded-full font-medium transition-colors disabled:cursor-not-allowed ${VARIANTS[variant]} ${SIZES[size]} ${className}`
  if (to) {
    return (
      <Link to={to} className={cls} {...props}>
        {children}
      </Link>
    )
  }
  if (href) {
    return (
      <a href={href} className={cls} {...props}>
        {children}
      </a>
    )
  }
  return (
    <button type="button" className={cls} {...props}>
      {children}
    </button>
  )
}
