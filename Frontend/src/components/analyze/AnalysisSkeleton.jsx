import Skeleton from '../ui/Skeleton.jsx'

export default function AnalysisSkeleton({ model, method }) {
  return (
    <div className="card" aria-busy="true">
      <p role="status" className="text-sm font-medium text-maroon">
        Running {model} and generating {method} heatmap…
      </p>
      <div className="mt-5 grid grid-cols-2 gap-4">
        <Skeleton className="aspect-square" />
        <Skeleton className="aspect-square" />
      </div>
      <Skeleton className="mt-5 h-5 w-1/2" />
      <div className="mt-4 flex flex-col gap-3">
        {[80, 55, 35, 20].map((w) => (
          <Skeleton key={w} className="h-3" style={{ width: `${w}%` }} />
        ))}
      </div>
    </div>
  )
}
