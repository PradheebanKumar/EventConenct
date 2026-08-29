import { useState } from 'react'
import API from '../api/axios'

function getBadgeClass(type) {
  const t = (type || '').toLowerCase()
  if (t.includes('hack')) return 'badge badge-hackathon'
  if (t.includes('comp')) return 'badge badge-competition'
  if (t.includes('work')) return 'badge badge-workshop'
  if (t.includes('conf')) return 'badge badge-conference'
  return 'badge badge-default'
}

function DeadlineLabel({ deadline, passed }) {
  if (!deadline) return <span className="text-xs text-slate-600">No deadline</span>
  if (passed) return <span className="text-xs text-slate-500 line-through">{deadline}</span>
  const days = Math.ceil((new Date(deadline) - new Date()) / 86400000)
  if (days < 0) return <span className="text-xs text-slate-500">Ended</span>
  if (days === 0) return <span className="text-xs text-red-400 font-bold animate-pulse">Last day!</span>
  if (days <= 3) return <span className="text-xs text-red-400 font-semibold">⚠ {days}d left</span>
  if (days <= 7) return <span className="text-xs text-yellow-400 font-semibold">⏳ {days}d left</span>
  return <span className="text-xs text-slate-400">{deadline}</span>
}

export default function EventCard({ event, projectTitle, isSaved: initSaved, onSaveChange }) {
  const [saved, setSaved] = useState(initSaved || false)
  const [saving, setSaving] = useState(false)
  const [explanation, setExplanation] = useState('')
  const [explaining, setExplaining] = useState(false)
  const [showExplan, setShowExplan] = useState(false)
  const score = event.score
  const tags = (event.tags || []).slice(0, 4)

  const handleSave = async (e) => {
    e.preventDefault(); setSaving(true)
    try {
      if (saved) { await API.delete(`/user/save-event/${event._id}`); setSaved(false); onSaveChange?.(event._id, false) }
      else { await API.post(`/user/save-event/${event._id}`); setSaved(true); onSaveChange?.(event._id, true) }
    } catch {} setSaving(false)
  }

  const handleExplain = async (e) => {
    e.preventDefault()
    if (showExplan) { setShowExplan(false); return }
    if (explanation) { setShowExplan(true); return }
    setExplaining(true)
    try {
      const r = await API.post(`/events/${event._id}/explain`, { project_title: projectTitle })
      setExplanation(r.data.explanation); setShowExplan(true)
    } catch { setExplanation('Could not generate explanation.'); setShowExplan(true) }
    setExplaining(false)
  }

  return (
    <div className="event-card glass rounded-2xl p-5 flex flex-col gap-3" style={{ borderColor: 'rgba(255,255,255,0.07)' }}>
      <div className="flex items-start justify-between gap-3">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 flex-wrap mb-2">
            <span className={getBadgeClass(event.type)}>{event.type || 'Event'}</span>
            {event.mode === 'online' && <span className="badge" style={{ background:'rgba(34,211,238,0.1)',color:'#22d3ee',border:'1px solid rgba(34,211,238,0.2)' }}>Online</span>}
            {event.source && <span className="text-[10px] text-slate-600">{event.source}</span>}
          </div>
          <h3 className="font-semibold text-sm text-slate-100 line-clamp-2 leading-snug">{event.title}</h3>
        </div>
        {score !== undefined && (
          <div className={`shrink-0 w-11 h-11 rounded-full flex items-center justify-center border-2 text-xs font-bold ${score>=50?'score-high':score>=30?'score-med':'score-low'}`} style={{ background: score>=50?'rgba(16,185,129,0.1)':score>=30?'rgba(245,158,11,0.1)':'rgba(59,130,246,0.1)', borderColor: score>=50?'#34d399':score>=30?'#fbbf24':'#60a5fa', color: score>=50?'#34d399':score>=30?'#fbbf24':'#60a5fa' }}>
            {Math.round(score)}%
          </div>
        )}
      </div>
      <p className="text-xs text-slate-500 line-clamp-2 leading-relaxed">{event.description || 'No description'}</p>
      {tags.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {tags.map((t, i) => <span key={i} className="text-[10px] px-2 py-0.5 rounded-full" style={{ background:'rgba(99,102,241,0.1)',color:'#a5b4fc',border:'1px solid rgba(99,102,241,0.15)' }}>{t}</span>)}
        </div>
      )}
      <div className="flex items-center justify-between text-xs text-slate-500 pt-2 border-t border-white/5">
        <div className="flex items-center gap-3 flex-wrap">
          {event.city && <span>📍 {event.city.length>18?event.city.slice(0,18)+'…':event.city}</span>}
          <span>🗓 <DeadlineLabel deadline={event.registration_deadline} passed={event.deadline_passed} /></span>
        </div>
        {event.save_count > 0 && <span className="text-slate-600">♥ {event.save_count}</span>}
      </div>
      {showExplan && explanation && (
        <div className="rounded-xl p-3 text-xs text-indigo-200 leading-relaxed fade-in" style={{ background:'rgba(99,102,241,0.08)',border:'1px solid rgba(99,102,241,0.15)' }}>
          <span className="text-indigo-400 font-semibold text-[10px] uppercase tracking-wider block mb-1">✦ AI Insight</span>
          {explanation}
        </div>
      )}
      <div className="flex items-center gap-2 mt-auto">
        <a href={event.registration_link} target="_blank" rel="noreferrer" className="btn-primary flex-1 text-center text-xs py-2 rounded-lg block" style={{ textDecoration:'none' }}>Register →</a>
        <button onClick={handleSave} disabled={saving} className={`px-3 py-2 rounded-lg text-sm transition-all ${saved?'text-red-400 border border-red-500/20':'btn-ghost'}`} style={saved?{background:'rgba(239,68,68,0.1)'}:{}}>{saving?'…':saved?'♥':'♡'}</button>
        {projectTitle && <button onClick={handleExplain} disabled={explaining} className="px-3 py-2 rounded-lg text-xs btn-ghost">{explaining?'…':'✦'}</button>}
      </div>
    </div>
  )
}
