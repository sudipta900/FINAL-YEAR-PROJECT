import { motion, useReducedMotion } from 'framer-motion'
import { ArrowRight } from 'lucide-react'
import Button from '../ui/Button.jsx'
import PixelMosaic from '../ui/PixelMosaic.jsx'

export default function Hero() {
  const reduce = useReducedMotion()
  const fade = (delay) => (reduce ? {} : { initial: { opacity: 0, y: 16 }, animate: { opacity: 1, y: 0 }, transition: { duration: 0.6, delay } })

  return (
    <section className="container-site grid items-center gap-16 pb-20 pt-10 lg:grid-cols-2 lg:gap-12 lg:pb-28 lg:pt-16">
      <div>
        <motion.p className="eyebrow" {...fade(0)}>
          Explainable AI · Medical Imaging
        </motion.p>
        <motion.h1
          className="mt-5 text-balance text-5xl font-light leading-[1.05] tracking-tight text-plum md:text-6xl"
          {...fade(0.08)}
        >
          See what the model sees.
        </motion.h1>
        <motion.p className="mt-6 max-w-xl text-pretty text-lg leading-relaxed text-muted" {...fade(0.16)}>
          A research prototype for chest X-ray NORMAL/PNEUMONIA classification, paired with Grad-CAM maps that visualize
          model attention. Other scan types and disease categories are not supported.
        </motion.p>
        <motion.div className="mt-9 flex flex-wrap gap-3" {...fade(0.24)}>
          <Button to="/analyze" size="lg">
            Analyze an image
            <ArrowRight className="size-4" aria-hidden="true" />
          </Button>
          <Button to="/performance" variant="outline" size="lg">
            View model performance
          </Button>
        </motion.div>
        <motion.dl className="mt-12 grid max-w-md grid-cols-3 gap-6 border-t border-lavender-light pt-6" {...fade(0.32)}>
          {[
            ['2', 'X-ray classes'],
            ['1', 'CNN backbone'],
            ['1', 'XAI method'],
          ].map(([v, k]) => (
            <div key={k}>
              <dt className="text-xs text-muted">{k}</dt>
              <dd className="mt-1 text-2xl font-light text-maroon">{v}</dd>
            </div>
          ))}
        </motion.dl>
      </div>

      <div className="relative mx-auto w-full max-w-xl lg:ml-auto">
        <motion.img
          src="/images/hero-radiology.png"
          alt="Radiologist reviewing a chest X-ray with an AI heatmap overlay on a monitor"
          className="aspect-[4/5] w-full object-cover"
          {...(reduce ? {} : { initial: { opacity: 0, scale: 1.02 }, animate: { opacity: 1, scale: 1 }, transition: { duration: 0.8 } })}
        />
        <PixelMosaic className="absolute -bottom-8 -left-4 sm:-bottom-11 sm:-left-11" />
      </div>
    </section>
  )
}
