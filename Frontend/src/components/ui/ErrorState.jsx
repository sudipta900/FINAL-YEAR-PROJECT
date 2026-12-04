import { AlertTriangle, RotateCcw } from 'lucide-react'
import Button from './Button.jsx'

export default function ErrorState({ title = 'Something went wrong', message, onRetry, actionLabel = 'Try again' }) {
  return (
    <div role="alert" className="flex flex-col items-start gap-3 rounded-2xl border border-pink/40 bg-pink/5 p-5">
      <div className="flex items-center gap-2 text-maroon">
        <AlertTriangle className="size-5" aria-hidden="true" />
        <p className="font-medium">{title}</p>
      </div>
      {message && <p className="text-sm text-muted">{message}</p>}
      {onRetry && (
        <Button size="sm" variant="outline" onClick={onRetry}>
          <RotateCcw className="size-4" aria-hidden="true" />
          {actionLabel}
        </Button>
      )}
    </div>
  )
}
