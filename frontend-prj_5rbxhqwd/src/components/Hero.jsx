import { useEffect, useState } from 'react'

export default function Hero({ onStart }) {
  const [webglSupported, setWebglSupported] = useState(true)

  useEffect(() => {
    // Detect WebGL support
    try {
      const canvas = document.createElement('canvas')
      const gl = canvas.getContext('webgl2') || canvas.getContext('webgl')
      if (!gl) setWebglSupported(false)
    } catch {
      setWebglSupported(false)
    }

    // Inject Spline viewer script only if WebGL is supported
    if (webglSupported) {
      const id = 'spline-viewer-script'
      if (!document.getElementById(id)) {
        const script = document.createElement('script')
        script.id = id
        script.type = 'module'
        script.src = 'https://unpkg.com/@splinetool/viewer@1.9.26/build/spline-viewer.js'
        document.body.appendChild(script)
      }
    }
  }, [webglSupported])

  return (
    <section className="relative min-h-[70vh] flex items-center justify-center overflow-hidden">
      <div className="absolute inset-0 pointer-events-none bg-[radial-gradient(circle_at_50%_50%,rgba(147,51,234,0.25),transparent_50%)]" />
      <div className="relative z-10 text-center px-6">
        <h1 className="text-4xl md:text-6xl font-bold text-white tracking-tight mb-4">AI-Powered Student Level Analysis</h1>
        <p className="text-blue-200 max-w-2xl mx-auto text-lg md:text-xl mb-8">
          Assess aptitude, reasoning, English and more — then get personalized insights powered by agentic AI.
        </p>
        <button onClick={onStart} className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-gradient-to-r from-purple-500 to-blue-500 text-white font-semibold shadow-lg hover:opacity-90 transition">
          Start Assessment
        </button>
      </div>

      <div className="relative z-0 w-full max-w-4xl mx-auto aspect-[16/9] mt-10">
        {webglSupported ? (
          <spline-viewer url="https://prod.spline.design/4cHQr84zOGAHOehh/scene.splinecode" class="w-full h-full rounded-2xl border border-white/10 shadow-2xl"></spline-viewer>
        ) : (
          <div className="w-full h-full rounded-2xl border border-white/10 shadow-2xl bg-gradient-to-br from-purple-600 via-blue-500 to-orange-400 animate-pulse flex items-center justify-center">
            <div className="text-center px-6">
              <p className="text-white/90 font-semibold mb-1">Interactive animation unavailable</p>
              <p className="text-white/70 text-sm">Your browser environment does not support WebGL. Showing a fallback aura.</p>
            </div>
          </div>
        )}
      </div>
    </section>
  )
}
