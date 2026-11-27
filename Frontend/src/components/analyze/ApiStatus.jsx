import useSWR from 'swr'
import { getHealth, isDemoMode } from '../../api/client.js'

export default function ApiStatus() {
  const { data, error, isLoading } = useSWR(isDemoMode ? null : 'health', getHealth, {
    refreshInterval: 30000,
    shouldRetryOnError: false,
  })

  let tone = 'bg-lavender'
  let text = 'Demo mode'
  if (!isDemoMode) {
    if (isLoading) {
      text = 'Checking API…'
    } else if (error) {
      tone = 'bg-pink'
      text = 'API unreachable'
    } else {
      tone = 'bg-emerald-500'
      text = data?.status ? `API ${data.status}` : 'API online'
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
