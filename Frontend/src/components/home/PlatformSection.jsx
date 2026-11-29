import { Activity, Brain, FileText, Layers } from 'lucide-react'

const FEATURES = [
  { icon: Layers, title: 'Chest X-ray input', body: 'Analyze PNG or JPEG chest X-rays up to 10 MB.' },
  { icon: Brain, title: 'MobileNetV2 classifier', body: 'Transfer-learned binary classifier for NORMAL and PNEUMONIA.' },
  { icon: Activity, title: 'Model scores', body: 'See per-class scores and model confidence; these are not clinically validated probabilities.' },
  { icon: FileText, title: 'Research reports', body: 'Export a local PDF with the prediction, heatmap and explanation.' },
]

export default function PlatformSection() {
  return (
    <section id="platform" className="scroll-mt-28 bg-mist py-20 lg:py-28">
      <div className="container-site grid gap-14 lg:grid-cols-[1fr_1.2fr] lg:gap-20">
        <div>
          <p className="eyebrow">The platform</p>
          <h2 className="mt-4 text-balance text-4xl font-light leading-tight text-plum md:text-5xl">
            Predictions you can question.
          </h2>
          <p className="mt-6 text-pretty text-lg leading-relaxed text-muted">
            Black-box accuracy is not enough in clinical research. Every result is delivered with a visual explanation,
            so reviewers can check whether the model focused on anatomically plausible regions — or on artefacts.
          </p>
        </div>
        <ul className="grid gap-px overflow-hidden rounded-2xl border border-lavender-light bg-lavender-light sm:grid-cols-2">
          {FEATURES.map(({ icon: Icon, title, body }) => (
            <li key={title} className="bg-white p-7">
              <span className="inline-flex size-11 items-center justify-center bg-maroon text-white">
                <Icon className="size-5" aria-hidden="true" />
              </span>
              <h3 className="mt-5 text-lg font-medium text-plum">{title}</h3>
              <p className="mt-2 text-[15px] leading-relaxed text-muted">{body}</p>
            </li>
          ))}
        </ul>
      </div>
    </section>
  )
}
