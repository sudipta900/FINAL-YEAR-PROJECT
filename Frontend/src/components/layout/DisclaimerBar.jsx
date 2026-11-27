import { ShieldAlert } from 'lucide-react'
import { DISCLAIMER } from '../../lib/constants.js'
import { isDemoMode } from '../../api/client.js'

export default function DisclaimerBar() {
  return (
    <div className="bg-plum text-white">
      <div className="container-site flex items-center justify-center gap-2 py-2 text-center text-xs sm:text-sm">
        <ShieldAlert className="size-4 shrink-0 text-pink" aria-hidden="true" />
        <p>
          <span className="font-medium">{DISCLAIMER}</span>
          {isDemoMode && <span className="text-lavender"> Running in demo mode with simulated predictions.</span>}
        </p>
      </div>
    </div>
  )
}
