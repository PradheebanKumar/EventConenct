import { useState, useEffect } from 'react'
import API from '../api/axios'
import Sidebar from '../components/Sidebar'
import EventCard from '../components/EventCard'

const INTERESTS = ['AI/ML','Web Dev','Cybersecurity','Data Science','Blockchain','IoT','Mobile','Cloud','Robotics','AR/VR','Fintech','Open Source']

export default function Discover() {
  const [projectTitle, setProjectTitle] = useState('')
  const [selected, setSelected] = useState([])
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  const [searched, setSearched] = useState(false)
  const [projects, setProjects] = useState([])
  const [deadlineSoon, setDeadlineSoon] = useState([])

  useEffect(() => {
    API.get('/user/profile').then(r => setProjects(r.data.projects || [])).catch(() => {})
    API.get('/events/deadline-soon?days=7').then(r => setDeadlineSoon(r.data.events || [])).catch(() => {})
  }, [])

  const toggleTag = t => setSelected(prev => prev.includes(t) ? prev.filter(x=>x!==t) : prev.length<4 ? [...prev,t] : prev)

  const search = async () => {
    if (!projectTitle.trim()) return
    setLoading(true); setSearched(true)
    try {
      const r = await API.post('/events/recommend', { project_title: projectTitle, interests: selected })
      setResults(r.data.recommendations || [])
    } catch {} setLoading(false)
  }

  return (
    <div className="flex">
      <Sidebar />
      <div className="main-content">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-white mb-1">Discover Events</h1>
          <p className="text-slate-500 text-sm">AI-powered recommendations using BERT semantic matching</p>
        </div>

        {/* Search card */}
        <div className="glass rounded-2xl p-6 mb-6" style={{ borderColor:'rgba(99,102,241,0.15)', background:'rgba(99,102,241,0.04)' }}>
          <label className="text-xs text-slate-400 font-medium mb-2 block">Your Project Title</label>
          <div className="flex gap-3 mb-4">
            <input className="input-field flex-1" placeholder="e.g. Smart Traffic Management using AI" value={projectTitle}
              onChange={e=>setProjectTitle(e.target.value)}
              onKeyDown={e=>e.key==='Enter'&&search()} />
            <button className="btn-primary px-6" onClick={search} disabled={loading||!projectTitle.trim()}>
              {loading ? '…' : '✦ Find'}
            </button>
          </div>

          <p className="text-xs text-slate-500 mb-2">Select interests (up to 4)</p>
          <div className="flex flex-wrap gap-2">
            {INTERESTS.map(t => (
              <button key={t} onClick={()=>toggleTag(t)}
                className={`text-xs px-3 py-1.5 rounded-full font-medium transition-all ${selected.includes(t)?'text-indigo-200 border-indigo-500/40':'btn-ghost'}`}
                style={selected.includes(t)?{background:'rgba(99,102,241,0.2)',border:'1px solid rgba(99,102,241,0.35)'}:{}}>
                {t}
              </button>
            ))}
          </div>

          {/* Quick-load saved projects */}
          {projects.length > 0 && (
            <div className="mt-4 pt-4 border-t border-white/5">
              <p className="text-xs text-slate-500 mb-2">Or load a saved project:</p>
              <div className="flex flex-wrap gap-2">
                {projects.map(p => (
                  <button key={p.id} onClick={()=>{setProjectTitle(p.title);setSelected(p.interests||[])}}
                    className="text-xs px-3 py-1.5 btn-ghost rounded-lg">
                    {p.title}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Deadline soon */}
        {!searched && deadlineSoon.length > 0 && (
          <div className="mb-6">
            <h2 className="text-sm font-semibold text-yellow-400 mb-3">⏳ Closing This Week</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {deadlineSoon.slice(0,3).map(e => <EventCard key={e._id} event={e} projectTitle={projectTitle} />)}
            </div>
          </div>
        )}

        {/* Results */}
        {loading ? (
          <div className="flex flex-col items-center gap-4 py-16">
            <div className="spinner" />
            <p className="text-slate-500 text-sm">Finding matches with BERT…</p>
          </div>
        ) : searched && (
          <>
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-semibold text-white text-sm">
                {results.length > 0 ? `${results.length} matches for "${projectTitle}"` : 'No matches found'}
              </h2>
            </div>
            {results.length === 0 ? (
              <div className="glass rounded-2xl p-10 text-center" style={{ borderColor:'rgba(255,255,255,0.06)' }}>
                <p className="text-slate-400 mb-2">No strong matches found</p>
                <p className="text-slate-600 text-sm">Try a more descriptive project title or add more interests</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {results.map(e => <EventCard key={e._id} event={e} projectTitle={projectTitle} />)}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}
