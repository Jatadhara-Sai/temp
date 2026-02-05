import { useState } from 'react'
import Hero from './components/Hero'
import Assessment from './components/Assessment'
import Results from './components/Results'

function App() {
  const [stage, setStage] = useState('hero') // hero | assess | results
  const [result, setResult] = useState(null)

  const start = () => setStage('assess')
  const onComplete = (data) => {
    setResult(data)
    setStage('results')
  }
  const restart = () => {
    setResult(null)
    setStage('hero')
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-950 via-slate-900 to-slate-950 text-white">
      <div className="max-w-6xl mx-auto px-6 py-10">
        {/* Header */}
        <header className="flex items-center justify-between mb-8">
          <div className="flex items-center gap-3">
            <img src="/flame-icon.svg" className="w-9 h-9" alt="Logo" />
            <div>
              <p className="font-semibold">Flames • Student Analyzer</p>
              <p className="text-xs text-blue-300/70">Agentic AI + LLM Insights</p>
            </div>
          </div>
          <a href="/test" className="text-sm text-blue-300 hover:text-white transition">System Test</a>
        </header>

        {stage === 'hero' && <Hero onStart={start} />}
        {stage === 'assess' && <Assessment onComplete={onComplete} />}
        {stage === 'results' && <Results data={result} onRestart={restart} />}

        {/* Footer */}
        <footer className="mt-12 text-center text-blue-300/60 text-sm">
          Built with FastAPI, React & Tailwind • AI-enhanced summaries when an API key is configured
        </footer>
      </div>
    </div>
  )
}

export default App
