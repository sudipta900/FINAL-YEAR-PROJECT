import { ArrowRight } from 'lucide-react'
import Button from '../ui/Button.jsx'

const STEPS = [
  { n: '01', title: 'Upload', body: 'Drop a PNG, JPEG or DICOM study and choose a model and explainability method.' },
  { n: '02', title: 'Analyze', body: 'The selected CNN classifies the image and returns per-class probabilities.' },
  { n: '03', title: 'Explain', body: 'A heatmap highlights influential regions, with a plain-language summary and PDF report.' },
]

export default function HowItWorks() {
  return (
    <section id="how-it-works" className="scroll-mt-28">
      <div className="container-site">
        <div className="overflow-hidden rounded-3xl bg-plum px-6 py-16 text-white sm:px-12 lg:px-16 lg:py-20">
          <div className="flex flex-col gap-6 md:flex-row md:items-end md:justify-between">
            <div className="max-w-xl">
              <p className="text-sm font-medium uppercase tracking-[0.18em] text-pink">How it works</p>
              <h2 className="mt-4 text-balance text-4xl font-light leading-tight md:text-5xl">
                From upload to explanation.
              </h2>
            </div>
            <Button to="/analyze" variant="light" size="lg">
              Start an analysis
              <ArrowRight className="size-4" aria-hidden="true" />
            </Button>
          </div>
          <ol className="mt-14 grid gap-10 md:grid-cols-3">
            {STEPS.map((s) => (
              <li key={s.n} className="border-t border-white/20 pt-6">
                <span className="text-sm text-pink">{s.n}</span>
                <h3 className="mt-3 text-2xl font-light">{s.title}</h3>
                <p className="mt-3 leading-relaxed text-lavender-light">{s.body}</p>
              </li>
            ))}
          </ol>
        </div>
      </div>
      <div id="disclaimer" className="container-site scroll-mt-28 pt-16">
        <div className="rounded-2xl border border-lavender bg-mist p-6 sm:p-8">
          <p className="eyebrow">Intended use</p>
          <p className="mt-3 max-w-3xl leading-relaxed text-plum">
            This platform is a research and educational tool. It is not a medical device and does not provide a
            diagnosis. Predictions and heatmaps must be interpreted by qualified clinicians and should never be used as
            the sole basis for patient care decisions.
          </p>
        </div>
      </div>
    </section>
  )
}
