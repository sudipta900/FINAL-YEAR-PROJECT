import useSWR from 'swr'
import { getHealth, isDemoMode } from '../../api/client.js'

export default function ApiStatus() {
  const { data, error, isLoading } = useSWR(isDemoMode ? null : 'health', getHealth, {
    refreshInterval: 30000,
    shouldRetryOnError: true,
    errorRetryCount: 2,
    errorRetryInterval: 5000,
  })

  let tone = 'bg-lavender'
  let text = 'Backend URL not configured'
  if (!isDemoMode) {
    if (isLoading) {
      text = 'Checking API…'
    } else if (error) {
      tone = 'bg-pink'
      text = 'API unreachable'
    } else {
      tone = 'bg-emerald-500'
      tone = data?.model_loaded ? 'bg-emerald-500' : 'bg-amber-400'
      text = data?.model_loaded ? 'API online · model ready' : 'API online · model unavailable'
    }
  }

  return (
    <span
      role="status"
      className="inline-flex items-center gap-2 rounded-full border border-lavender-light bg-white px-3 py-1 text-xs font-medium text-plum"
    >
      <span className={`size-2 rounded-full ${tone}`} aria-hidden="true" />
      {text}
    </span>
  )
}
