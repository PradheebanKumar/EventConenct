import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import API from '../api/axios'
import Sidebar from '../components/Sidebar'
import EventCard from '../components/EventCard'

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const load = async () => {
      try {
        const [d, s] = await Promise.all([API.get('/user/dashboard'), API.get('/events/stats')])
        setData(d.data); setStats(s.data)
      } catch {} setLoading(false)
    }; load()
  }, [])

  if (loading) return (
    <div className="flex"><div className="sidebar" /></div>
  )

  const statCards = [
    { label: 'Events Saved', value: data?.saved_count || 0, icon: '♥', color: '#f87171' },
    { label: 'My Projects', value: data?.projects_count || 0, icon: '◎', color: '#818cf8' },
    { label: 'Notifications', value: data?.unread_notifications || 0, icon: '◉', color: '#fbbf24' },
    { label: 'Total Events', value: stats?.total_events || 0, icon: '◈', color: '#34d399' },
  ]

  return (
    <div className="flex">
      <Sidebar />
      <div className="main-content">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-2xl font-bold text-white mb-1">
            Welcome back, <span className="gradient-text">{data?.name?.split(' ')[0]}</span> 👋
          </h1>
          <p className="text-slate-500 text-sm">{data?.email}</p>
        </div>

        {/* Stats */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
          {statCards.map(s => (
            <div key={s.label} className="glass rounded-2xl p-5 hover:border-white/10 transition-all" style={{ borderColor:'rgba(255,255,255,0.06)' }}>
              <div className="flex items-center justify-between mb-3">
                <span className="text-2xl" style={{ color: s.color }}>{s.icon}</span>
                <span className="text-3xl font-bold text-white">{s.value}</span>
              </div>
              <p className="text-xs text-slate-500 font-medium">{s.label}</p>
            </div>
          ))}
        </div>

        {/* Sources breakdown */}
        {stats?.sources?.length > 0 && (
          <div className="glass rounded-2xl p-6 mb-8" style={{ borderColor:'rgba(255,255,255,0.06)' }}>
            <h2 className="font-semibold text-white mb-4 text-sm">Events by Source</h2>
            <div className="flex flex-wrap gap-3">
              {stats.sources.map(s => (
                <div key={s.source} className="flex items-center gap-2 rounded-xl px-3 py-2" style={{ background:'rgba(255,255,255,0.04)',border:'1px solid rgba(255,255,255,0.07)' }}>
                  <span className="text-xs font-medium text-slate-300">{s.source || 'Unknown'}</span>
                  <span className="text-xs text-indigo-400 font-bold">{s.count}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Quick actions */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
          <Link to="/discover" className="glass rounded-2xl p-5 hover:border-indigo-500/30 transition-all group" style={{ borderColor:'rgba(255,255,255,0.06)',textDecoration:'none' }}>
            <div className="text-2xl mb-3">✦</div>
            <h3 className="font-semibold text-white text-sm mb-1">Discover Events</h3>
            <p className="text-xs text-slate-500">AI-powered recommendations for your projects</p>
            <div className="mt-3 text-indigo-400 text-xs font-medium group-hover:translate-x-1 transition-transform inline-block">Explore →</div>
          </Link>
          <Link to="/events" className="glass rounded-2xl p-5 hover:border-purple-500/30 transition-all group" style={{ borderColor:'rgba(255,255,255,0.06)',textDecoration:'none' }}>
            <div className="text-2xl mb-3">◈</div>
            <h3 className="font-semibold text-white text-sm mb-1">Browse All Events</h3>
            <p className="text-xs text-slate-500">Search & filter {stats?.total_events || '300+'} real events</p>
            <div className="mt-3 text-purple-400 text-xs font-medium group-hover:translate-x-1 transition-transform inline-block">Browse →</div>
          </Link>
          <Link to="/profile" className="glass rounded-2xl p-5 hover:border-cyan-500/30 transition-all group" style={{ borderColor:'rgba(255,255,255,0.06)',textDecoration:'none' }}>
            <div className="text-2xl mb-3">◉</div>
            <h3 className="font-semibold text-white text-sm mb-1">Manage Projects</h3>
            <p className="text-xs text-slate-500">Add projects to get personalized matches</p>
            <div className="mt-3 text-cyan-400 text-xs font-medium group-hover:translate-x-1 transition-transform inline-block">Manage →</div>
          </Link>
        </div>

        {/* Upcoming deadlines from saved events */}
        {data?.upcoming_deadlines?.length > 0 && (
          <div className="mb-8">
            <h2 className="font-semibold text-white mb-4 text-sm flex items-center gap-2">
              <span className="text-yellow-400">⏳</span> Upcoming Deadlines
            </h2>
            <div className="flex flex-col gap-2">
              {data.upcoming_deadlines.map(e => (
                <div key={e._id} className="glass rounded-xl px-4 py-3 flex items-center justify-between" style={{ borderColor:'rgba(255,255,255,0.06)' }}>
                  <div>
                    <p className="text-sm font-medium text-slate-200">{e.title}</p>
                    <p className="text-xs text-slate-500 mt-0.5">{e.source}</p>
                  </div>
                  <div className="text-right">
                    <span className="text-xs text-yellow-400 font-semibold">{e.registration_deadline}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Top recommendations */}
        {data?.top_recommendations?.length > 0 ? (
          <div>
            <div className="flex items-center justify-between mb-4">
              <h2 className="font-semibold text-white text-sm flex items-center gap-2">
                <span className="text-indigo-400">✦</span> AI Picks for You
              </h2>
              <Link to="/discover" className="text-xs text-indigo-400 hover:text-indigo-300">See all →</Link>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {data.top_recommendations.map(e => (
                <EventCard key={e._id} event={e} projectTitle={data?.projects?.[0]?.title} />
              ))}
            </div>
          </div>
        ) : (
          <div className="glass rounded-2xl p-8 text-center" style={{ borderColor:'rgba(255,255,255,0.06)' }}>
            <div className="text-4xl mb-4">✦</div>
            <h3 className="font-semibold text-white mb-2">No projects yet</h3>
            <p className="text-slate-500 text-sm mb-4">Add a project to get AI-powered event recommendations</p>
            <Link to="/profile" className="btn-primary inline-block" style={{ textDecoration:'none' }}>Add Project</Link>
          </div>
        )}
      </div>
    </div>
  )
}
