import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import API from '../api/axios'
import Sidebar from '../components/Sidebar'
import EventCard from '../components/EventCard'

export default function SavedEvents() {
  const [events, setEvents] = useState([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('all')

  useEffect(() => {
    API.get('/user/saved-events').then(r => setEvents(r.data.saved_events || [])).catch(()=>{}).finally(()=>setLoading(false))
  }, [])

  const displayed = filter === 'active' ? events.filter(e => !e.deadline_passed) : filter === 'passed' ? events.filter(e => e.deadline_passed) : events

  const handleUnsave = (id) => setEvents(prev => prev.filter(e => e._id !== id))

  return (
    <div className="flex">
      <Sidebar />
      <div className="main-content">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-white mb-1">Saved Events</h1>
            <p className="text-slate-500 text-sm">{events.length} bookmarked events</p>
          </div>
          <div className="flex gap-2">
            {['all','active','passed'].map(f => (
              <button key={f} onClick={()=>setFilter(f)} className={`text-xs px-3 py-1.5 rounded-lg capitalize font-medium transition-all ${filter===f?'btn-primary':'btn-ghost'}`}>{f}</button>
            ))}
          </div>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><div className="spinner" /></div>
        ) : displayed.length === 0 ? (
          <div className="glass rounded-2xl p-12 text-center" style={{ borderColor:'rgba(255,255,255,0.06)' }}>
            <div className="text-4xl mb-4">♡</div>
            <p className="text-slate-400 font-medium">No saved events</p>
            <Link to="/discover" className="btn-primary inline-block mt-4" style={{ textDecoration:'none' }}>Discover Events</Link>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {displayed.map(e => (
              <EventCard key={e._id} event={e} isSaved={true} onSaveChange={(id, saved) => { if(!saved) handleUnsave(id) }} />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
