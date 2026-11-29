import PixelMosaic from '../ui/PixelMosaic.jsx'

export default function ExplainabilitySection() {
  return (
    <section id="explainability" className="scroll-mt-28 py-20 lg:py-28">
      <div className="container-site grid items-center gap-16 lg:grid-cols-2 lg:gap-20">
        <div className="relative order-2 mx-auto w-full max-w-md lg:order-1">
          <img src="/images/sample-chest-xray.png" alt="Example chest X-ray; this illustration is not a model-generated explanation" className="aspect-square w-full object-cover" />
          <p className="absolute bottom-3 left-3 rounded-full bg-white/90 px-3 py-1 text-xs text-plum">Example image · no inference shown</p>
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
            See the regions that influenced the model.
          </h2>
          <div className="mt-8 border-l-2 border-pink pl-5">
            <p className="text-lg font-medium text-plum">Grad-CAM</p>
            <p className="mt-2 text-pretty leading-relaxed text-muted">Grad-CAM uses gradients from the model’s final convolutional features to visualize regions that influenced its chest X-ray classification. The highlight is model attention, not a confirmed disease location or medical diagnosis.</p>
          </div>
        </div>
      </div>
    </section>
  )
}
