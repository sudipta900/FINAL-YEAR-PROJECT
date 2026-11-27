export default function Skeleton({ className = '', style }) {
  return <div aria-hidden="true" style={style} className={`animate-pulse rounded-xl bg-lavender-light ${className}`} />
}
