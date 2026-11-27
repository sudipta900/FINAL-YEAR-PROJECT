import { useMemo, useState } from 'react'
import HeatmapImage from '../ui/HeatmapImage.jsx'
import PixelMosaic from '../ui/PixelMosaic.jsx'
import { XAI_METHODS } from '../../lib/constants.js'
import { generateHeatmap, hashString } from '../../lib/image.js'

const DESCRIPTIONS = {
  'Grad-CAM': 'Uses gradients flowing into the final convolutional layer to produce a coarse localisation map of important regions.',
  'Grad-CAM++': 'Refines Grad-CAM with higher-order gradient weighting, better capturing multiple or small findings.',
  LIME: 'Perturbs superpixels and fits a local linear surrogate model to estimate each region’s contribution.',
  SHAP: 'Assigns Shapley values to image regions, giving a game-theoretic measure of each region’s influence.',
}

export default function ExplainabilitySection() {
  const [method, setMethod] = useState('Grad-CAM')
  const heatmap = useMemo(() => generateHeatmap(hashString(`home-${method}`)), [method])

  return (
    <section id="explainability" className="scroll-mt-28 py-20 lg:py-28">
      <div className="container-site grid items-center gap-16 lg:grid-cols-2 lg:gap-20">
        <div className="relative order-2 mx-auto w-full max-w-md lg:order-1">
          <HeatmapImage
            src="/images/sample-chest-xray.png"
            heatmap={heatmap}
            alt={`Sample chest X-ray with ${method} heatmap overlay`}
            className="aspect-square w-full"
          />
          <PixelMosaic
            className="absolute -right-4 -top-8 sm:-right-10 sm:-top-10"
            tile="size-7 sm:size-10"
            pattern={[
              ['', 'p', 'l'],
              ['l', 'm', ''],
              ['', 'w', 'p'],
            ]}
          />
        </div>
        <div className="order-1 lg:order-2">
          <p className="eyebrow">Explainability</p>
          <h2 className="mt-4 text-balance text-4xl font-light leading-tight text-plum md:text-5xl">
            Four lenses on every decision.
          </h2>
          <div role="tablist" aria-label="Explainability methods" className="mt-8 flex flex-wrap gap-2">
            {XAI_METHODS.map((m) => (
              <button
                key={m.value}
                role="tab"
                type="button"
                aria-selected={method === m.value}
                aria-controls="xai-panel"
                onClick={() => setMethod(m.value)}
                className={`rounded-full border-2 px-4 py-1.5 text-sm font-medium transition-colors ${
                  method === m.value ? 'border-pink bg-maroon text-white' : 'border-lavender text-plum hover:border-maroon'
                }`}
              >
                {m.label}
              </button>
            ))}
          </div>
          <div id="xai-panel" role="tabpanel" className="mt-6 border-l-2 border-pink pl-5">
            <p className="text-lg font-medium text-plum">{method}</p>
            <p className="mt-2 text-pretty leading-relaxed text-muted">{DESCRIPTIONS[method]}</p>
          </div>
        </div>
      </div>
    </section>
  )
}
