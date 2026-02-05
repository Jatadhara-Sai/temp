export default function Results({ data, onRestart }) {
  const scores = data?.scores || []
  const recs = data?.recommendations || []
  return (
    <div className="space-y-6">
      <div className="bg-slate-800/50 border border-white/10 rounded-2xl p-6">
        <h3 className="text-2xl font-semibold text-white mb-2">Your Results</h3>
        <div className="grid md:grid-cols-2 gap-2 text-blue-200/80">
          <p>Overall Level: <span className="font-semibold text-white">{data?.overall_level}</span></p>
          {data?.ml_level && (
            <p>ML Predicted Level: <span className="font-semibold text-white">{data.ml_level}</span></p>
          )}
        </div>
      </div>

      <div className="grid md:grid-cols-3 gap-4">
        {scores.map((s) => (
          <div key={s.subject} className="bg-slate-900/60 border border-white/10 rounded-xl p-4">
            <p className="text-blue-300 uppercase tracking-wide text-xs mb-2">{s.subject}</p>
            <p className="text-4xl font-bold text-white mb-1">{s.score}%</p>
            <p className="text-blue-200/70 text-sm">{s.correct} / {s.total} correct</p>
          </div>
        ))}
      </div>

      {data?.ai_summary && (
        <div className="bg-slate-800/50 border border-white/10 rounded-2xl p-6">
          <h4 className="text-xl font-semibold text-white mb-2">AI Insights</h4>
          <p className="text-blue-100 whitespace-pre-line leading-relaxed">{data.ai_summary}</p>
        </div>
      )}

      {recs.length > 0 && (
        <div className="bg-slate-800/50 border border-white/10 rounded-2xl p-6">
          <h4 className="text-xl font-semibold text-white mb-3">Recommendations</h4>
          <ul className="list-disc pl-6 space-y-1 text-blue-100">
            {recs.map((r, idx) => <li key={idx}>{r}</li>)}
          </ul>
        </div>
      )}

      <div className="flex justify-end">
        <button onClick={onRestart} className="px-5 py-2.5 rounded-lg bg-slate-700 text-white hover:bg-slate-600 transition">Start New Assessment</button>
      </div>
    </div>
  )}
