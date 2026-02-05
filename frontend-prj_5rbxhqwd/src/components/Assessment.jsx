import { useEffect, useMemo, useState } from 'react'

export default function Assessment({ onComplete }) {
  const baseUrl = useMemo(() => import.meta.env.VITE_BACKEND_URL || 'http://localhost:8000', [])
  const [loading, setLoading] = useState(true)
  const [subjects, setSubjects] = useState([])
  const [questions, setQuestions] = useState({})

  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [grade, setGrade] = useState('')
  const [answers, setAnswers] = useState({}) // {subject: {qid: option}}

  useEffect(() => {
    const load = async () => {
      try {
        const subsRes = await fetch(`${baseUrl}/api/subjects`)
        const subs = await subsRes.json()
        setSubjects(subs.subjects || [])

        const qsRes = await fetch(`${baseUrl}/api/questions`)
        const qs = await qsRes.json()
        setQuestions(qs)
      } catch (e) {
        console.error(e)
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [baseUrl])

  const handleSelect = (subject, qid, option) => {
    setAnswers(prev => ({
      ...prev,
      [subject]: {
        ...(prev[subject] || {}),
        [qid]: option
      }
    }))
  }

  const submit = async () => {
    if (!name || !email) return alert('Please provide your name and email')
    try {
      const res = await fetch(`${baseUrl}/api/submit`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name, email, grade_level: grade, answers })
      })
      const data = await res.json()
      onComplete(data)
    } catch (e) {
      console.error(e)
      alert('Submission failed')
    }
  }

  if (loading) {
    return (
      <div className="py-16 text-center text-blue-200">Loading assessment...</div>
    )
  }

  return (
    <div className="relative bg-slate-800/40 border border-white/10 rounded-2xl p-6 md:p-8">
      <div className="grid md:grid-cols-3 gap-4 mb-8">
        <input className="bg-slate-900/60 border border-white/10 rounded-lg px-4 py-3 text-white placeholder:text-slate-400"
               placeholder="Full name" value={name} onChange={e=>setName(e.target.value)} />
        <input className="bg-slate-900/60 border border-white/10 rounded-lg px-4 py-3 text-white placeholder:text-slate-400"
               placeholder="Email" value={email} onChange={e=>setEmail(e.target.value)} />
        <input className="bg-slate-900/60 border border-white/10 rounded-lg px-4 py-3 text-white placeholder:text-slate-400"
               placeholder="Grade / Year (optional)" value={grade} onChange={e=>setGrade(e.target.value)} />
      </div>

      {subjects.map((s) => (
        <div key={s} className="mb-8">
          <h3 className="text-xl font-semibold text-white mb-3 capitalize">{s}</h3>
          <div className="space-y-3">
            {(questions[s] || []).map(q => (
              <div key={q.id} className="bg-slate-900/50 border border-white/10 rounded-lg p-4">
                <p className="text-blue-100 mb-2">{q.prompt}</p>
                <div className="grid grid-cols-2 gap-2">
                  {Object.entries(q.options).map(([key, label]) => (
                    <label key={key} className={`cursor-pointer rounded-md px-3 py-2 border text-sm ${answers[s]?.[q.id]===key ? 'bg-blue-600/30 border-blue-500/50 text-white' : 'bg-slate-800/60 border-white/10 text-blue-200'}`}>
                      <input type="radio" name={`${s}-${q.id}`} value={key} className="mr-2"
                             checked={answers[s]?.[q.id]===key}
                             onChange={()=>handleSelect(s, q.id, key)} />
                      <span className="align-middle">{key}. {label}</span>
                    </label>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      ))}

      <div className="flex justify-end">
        <button onClick={submit} className="px-6 py-3 rounded-xl bg-gradient-to-r from-emerald-500 to-cyan-500 text-white font-semibold shadow-lg hover:opacity-90 transition">
          Submit & Analyze
        </button>
      </div>
    </div>
  )
}
