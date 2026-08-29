import { useState, useEffect } from 'react'
import API from '../api/axios'
import Sidebar from '../components/Sidebar'

const ICONS = { new_match:'✦', deadline_1:'🚨', deadline_3:'⚠', deadline_7:'⏳', weekly_digest:'📅', default:'◎' }
const COLORS = { new_match:'rgba(99,102,241,0.1)', deadline_1:'rgba(239,68,68,0.1)', deadline_3:'rgba(245,158,11,0.1)', deadline_7:'rgba(59,130,246,0.1)', weekly_digest:'rgba(16,185,129,0.1)', default:'rgba(255,255,255,0.04)' }
const BORDERS = { new_match:'rgba(99,102,241,0.2)', deadline_1:'rgba(239,68,68,0.2)', deadline_3:'rgba(245,158,11,0.2)', deadline_7:'rgba(59,130,246,0.2)', weekly_digest:'rgba(16,185,129,0.2)', default:'rgba(255,255,255,0.07)' }

export default function Notifications() {
  const [notifs, setNotifs] = useState([])
  const [unread, setUnread] = useState(0)
  const [loading, setLoading] = useState(true)

  const load = async () => {
    try { const r = await API.get('/notifications'); setNotifs(r.data.notifications||[]); setUnread(r.data.unread_count||0) } catch {}
    setLoading(false)
  }
  useEffect(() => { load() }, [])

  const markRead = async (id) => {
    await API.put(`/notifications/${id}/read`).catch(()=>{})
    setNotifs(prev => prev.map(n => n._id===id ? {...n,read:true}:n))
    setUnread(prev => Math.max(0, prev-1))
  }
  const markAllRead = async () => {
    await API.put('/notifications/read-all').catch(()=>{})
    setNotifs(prev => prev.map(n => ({...n,read:true}))); setUnread(0)
  }
  const del = async (id) => {
    await API.delete(`/notifications/${id}`).catch(()=>{})
    setNotifs(prev => prev.filter(n => n._id!==id))
  }
  const clearAll = async () => {
    await API.delete('/notifications').catch(()=>{})
    setNotifs([]); setUnread(0)
  }

  return (
    <div className="flex">
      <Sidebar />
      <div className="main-content">
        <div className="flex items-center justify-between mb-6">
          <div>
            <h1 className="text-2xl font-bold text-white mb-1">Notifications</h1>
            <p className="text-slate-500 text-sm">{unread} unread</p>
          </div>
          <div className="flex gap-2">
            {unread > 0 && <button onClick={markAllRead} className="btn-ghost text-xs">Mark all read</button>}
            {notifs.length > 0 && <button onClick={clearAll} className="text-xs text-red-400 bg-red-500/10 hover:bg-red-500/20 border border-red-500/15 px-3 py-2 rounded-lg transition-colors">Clear all</button>}
          </div>
        </div>

        {loading ? (
          <div className="flex justify-center py-20"><div className="spinner" /></div>
        ) : notifs.length === 0 ? (
          <div className="glass rounded-2xl p-12 text-center" style={{ borderColor:'rgba(255,255,255,0.06)' }}>
            <div className="text-4xl mb-4">◎</div>
            <p className="text-slate-400 font-medium">All caught up!</p>
            <p className="text-slate-600 text-sm mt-1">Notifications appear when new events match your projects</p>
          </div>
        ) : (
          <div className="flex flex-col gap-2">
            {notifs.map(n => {
              const type = n.type || 'default'
              const icon = ICONS[type] || ICONS.default
              const bg = COLORS[type] || COLORS.default
              const border = BORDERS[type] || BORDERS.default
              return (
                <div key={n._id} className={`rounded-xl px-4 py-3.5 flex items-start gap-3 transition-all ${!n.read?'':'opacity-60'}`}
                  style={{ background: bg, border: `1px solid ${border}` }}>
                  <span className="text-lg shrink-0 mt-0.5">{icon}</span>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm text-slate-200 leading-relaxed">{n.message}</p>
                    <p className="text-[10px] text-slate-600 mt-1">{new Date(n.created_at).toLocaleString()}</p>
                  </div>
                  <div className="flex items-center gap-1 shrink-0">
                    {!n.read && <button onClick={()=>markRead(n._id)} className="text-[10px] text-indigo-400 hover:text-indigo-300 px-2 py-1 rounded-lg hover:bg-indigo-500/10 transition-colors">Read</button>}
                    <button onClick={()=>del(n._id)} className="text-[10px] text-slate-600 hover:text-red-400 px-2 py-1 rounded-lg hover:bg-red-500/10 transition-colors">✕</button>
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}
