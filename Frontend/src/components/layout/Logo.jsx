import { Link } from 'react-router-dom'

export default function Logo({ inverted = false }) {
  return (
    <Link to="/" className="flex items-center gap-2.5" aria-label="Lumina XAI home">
      <span aria-hidden="true" className="grid grid-cols-2 gap-0.5">
        <span className="size-3 bg-maroon" />
        <span className="size-3 bg-pink" />
        <span className={`size-3 ${inverted ? 'bg-white' : 'bg-lavender'}`} />
        <span className="size-3 bg-transparent" />
      </span>
      <span className={`text-xl font-medium tracking-tight ${inverted ? 'text-white' : 'text-plum'}`}>
        lumina<span className="font-light text-pink">xai</span>
      </span>
    </Link>
  )
}
