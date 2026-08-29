import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useState, useEffect } from 'react'
import API from '../api/axios'

const NAV = [
  { to: '/', icon: '⊞', label: 'Dashboard' },
  { to: '/discover', icon: '✦', label: 'Discover AI' },
  { to: '/ask-ai', icon: '⚡', label: 'Ask AI' },
  { to: '/events', icon: '◈', label: 'All Events' },
  { to: '/saved', icon: '♥', label: 'Saved' },
  { to: '/notifications', icon: '◎', label: 'Notifications', badge: true },
  { to: '/profile', icon: '◉', label: 'Profile' },
]

export default function Sidebar() {
  const { user, logout } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const [unread, setUnread] = useState(0)

  useEffect(() => {
    const load = async () => {
      try { const r = await API.get('/notifications'); setUnread(r.data.unread_count || 0) } catch {}
    }
    if (user) { load(); const t = setInterval(load, 30000); return () => clearInterval(t) }
  }, [user])

  const handleLogout = () => { logout(); navigate('/login') }

  return (
    <div className="sidebar">
      {/* Logo */}
      <Link to="/" className="flex items-center gap-2 px-2 mb-8">
        <div className="w-8 h-8 rounded-lg flex items-center justify-center text-sm"
          style={{ background: 'linear-gradient(135deg,#4f46e5,#7c3aed)' }}>⚡</div>
        <span className="font-bold text-sm">
          <span style={{ color: '#818cf8' }}>Event</span>
          <span style={{ color: '#c084fc' }}>Connect</span>
        </span>
      </Link>

      {/* Nav */}
      <div className="flex-1">
        <p className="text-[10px] font-600 text-slate-600 uppercase tracking-widest px-2 mb-3">Menu</p>
        {NAV.map(item => (
          <Link key={item.to} to={item.to}
            className={`nav-item ${location.pathname === item.to ? 'active' : ''}`}>
            <span className="text-base w-5 text-center">{item.icon}</span>
            <span>{item.label}</span>
            {item.badge && unread > 0 && (
              <span className="ml-auto text-[10px] bg-red-500 text-white rounded-full px-1.5 py-0.5 font-bold min-w-[18px] text-center">
                {unread > 9 ? '9+' : unread}
              </span>
            )}
          </Link>
        ))}
      </div>

      {/* User + Logout */}
      <div className="glass rounded-xl p-3 mt-4">
        <div className="flex items-center gap-2 mb-3">
          <div className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold"
            style={{ background: 'linear-gradient(135deg,#4f46e5,#7c3aed)' }}>
            {user?.name?.charAt(0)?.toUpperCase() || 'U'}
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-xs font-600 text-slate-200 truncate">{user?.name}</p>
            <p className="text-[10px] text-slate-500 truncate">{user?.college}</p>
          </div>
        </div>
        <button onClick={handleLogout}
          className="w-full text-xs text-red-400 bg-red-500/10 hover:bg-red-500/20 rounded-lg py-1.5 transition-colors">
          Sign out
        </button>
      </div>
    </div>
  )
}
