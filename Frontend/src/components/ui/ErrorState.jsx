import { AlertTriangle, RotateCcw } from 'lucide-react'
import Button from './Button.jsx'

export default function ErrorState({ title = 'Something went wrong', message, onRetry, actionLabel = 'Try again', warning = false, actions }) {
  const colors = warning ? 'border-amber-300 bg-amber-50' : 'border-pink/40 bg-pink/5'
  const headingColor = warning ? 'text-amber-900' : 'text-maroon'
  return (
    <div className={`rounded-2xl border p-5 ${colors}`}>
      <div role="alert" className="flex flex-col gap-3">
        <div className={`flex items-center gap-2 ${headingColor}`}>
          <AlertTriangle className="size-5 shrink-0" aria-hidden="true" />
          <p className="font-medium">{title}</p>
        </div>
        {message && <p className="text-sm text-muted">{message}</p>}
      </div>
      {(actions || onRetry) && (
        <div className="mt-3 flex flex-wrap gap-2">
          {actions || (
            <Button size="sm" variant="outline" onClick={onRetry}>
              <RotateCcw className="size-4" aria-hidden="true" />
              {actionLabel}
            </Button>
          )}
        </div>
      )}
    </div>
  )
}
