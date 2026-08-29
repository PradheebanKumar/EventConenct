import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import API from '../api/axios'

export default function Login() {
  const [form, setForm] = useState({ email: '', password: '' })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { login } = useAuth()
  const navigate = useNavigate()

  const handle = async (e) => {
    e.preventDefault(); setLoading(true); setError('')
    try {
      const r = await API.post('/auth/login', form)
      login(r.data.user, r.data.token)
      navigate('/')
    } catch (err) { setError(err.response?.data?.detail || 'Login failed') }
    setLoading(false)
  }

  return (
    <div className="min-h-screen flex items-center justify-center px-4" style={{ background:'radial-gradient(ellipse at top,rgba(99,102,241,0.12) 0%,transparent 60%),#07070f' }}>
      <div className="w-full max-w-sm">
        <div className="text-center mb-8">
          <div className="w-12 h-12 rounded-2xl mx-auto mb-4 flex items-center justify-center text-xl" style={{ background:'linear-gradient(135deg,#4f46e5,#7c3aed)' }}>⚡</div>
          <h1 className="text-2xl font-bold gradient-text">Welcome back</h1>
          <p className="text-slate-500 text-sm mt-1">Sign in to EventConnect</p>
        </div>
        <form onSubmit={handle} className="glass rounded-2xl p-6 flex flex-col gap-4">
          {error && <div className="bg-red-500/10 border border-red-500/20 rounded-xl p-3 text-red-400 text-sm">{error}</div>}
          <div>
            <label className="text-xs text-slate-400 mb-1.5 block font-medium">Email</label>
            <input className="input-field" type="email" placeholder="you@example.com" value={form.email} onChange={e=>setForm({...form,email:e.target.value})} required />
          </div>
          <div>
            <label className="text-xs text-slate-400 mb-1.5 block font-medium">Password</label>
            <input className="input-field" type="password" placeholder="••••••••" value={form.password} onChange={e=>setForm({...form,password:e.target.value})} required />
          </div>
          <button type="submit" className="btn-primary w-full py-3 text-sm mt-1" disabled={loading}>
            {loading ? 'Signing in…' : 'Sign in'}
          </button>
          <p className="text-center text-xs text-slate-500">
            New here? <Link to="/register" className="text-indigo-400 hover:text-indigo-300">Create account</Link>
          </p>
        </form>
      </div>
    </div>
  )
}
