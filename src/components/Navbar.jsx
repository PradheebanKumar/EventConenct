import { Link, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useState, useEffect } from 'react'
import API from '../api/axios'

export default function Navbar() {
  const { user, logout } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()
  const [unread, setUnread] = useState(0)

  useEffect(() => {
    const fetch = async () => {
      try {
        const res = await API.get('/notifications')
        setUnread(res.data.unread_count || 0)
      } catch {}
    }
    if (user) { fetch(); const t = setInterval(fetch, 30000); return () => clearInterval(t) }
  }, [user])

  const links = [
    { to: '/', label: 'Dashboard' },
    { to: '/discover', label: 'Discover' },
    { to: '/events', label: 'All Events' },
    { to: '/saved', label: 'Saved' },
  ]

  return (
    <nav className="bg-[#1a1a2e] border-b border-indigo-900/30 px-6 py-4 flex items-center justify-between sticky top-0 z-50 backdrop-blur">
      <Link to="/" className="text-xl font-bold">
        <span className="text-indigo-400">Event</span><span className="text-purple-400">Connect</span>
      </Link>

      <div className="flex items-center gap-5">
        {links.map(l => (
          <Link key={l.to} to={l.to}
            className={`text-sm font-medium transition-colors ${location.pathname === l.to ? 'text-indigo-400' : 'text-gray-400 hover:text-white'}`}>
            {l.label}
          </Link>
        ))}

        <Link to="/notifications" className="relative text-sm font-medium text-gray-400 hover:text-white">
          Notifications
          {unread > 0 && (
            <span className="absolute -top-2 -right-3 bg-red-500 text-white text-[10px] rounded-full w-4 h-4 flex items-center justify-center font-bold">
              {unread > 9 ? '9+' : unread}
            </span>
          )}
        </Link>

        <Link to="/profile" className="text-sm font-medium text-gray-400 hover:text-white">
          {user?.name?.split(' ')[0]}
        </Link>

        <button onClick={() => { logout(); navigate('/login') }}
          className="bg-red-500/20 text-red-400 hover:bg-red-500/30 px-3 py-1.5 rounded-lg text-sm transition-colors">
          Logout
        </button>
      </div>
    </nav>
  )
}
