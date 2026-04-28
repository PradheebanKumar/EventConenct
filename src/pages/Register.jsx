import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import API from '../api/axios'

export default function Register() {
  const [form, setForm] = useState({ name:'', email:'', password:'', college:'', department:'' })
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const { login } = useAuth()
  const navigate = useNavigate()
  const set = k => e => setForm({...form,[k]:e.target.value})

  const handle = async (e) => {
    e.preventDefault(); setLoading(true); setError('')
    try {
      const r = await API.post('/auth/register', form)
      login(r.data.user, r.data.token)
      navigate('/')
    } catch (err) { setError(err.response?.data?.detail || 'Registration failed') }
    setLoading(false)
  }

  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-8" style={{ background:'radial-gradient(ellipse at top,rgba(99,102,241,0.12) 0%,transparent 60%),#07070f' }}>
      <div className="w-full max-w-sm">
        <div className="text-center mb-8">
          <div className="w-12 h-12 rounded-2xl mx-auto mb-4 flex items-center justify-center text-xl" style={{ background:'linear-gradient(135deg,#4f46e5,#7c3aed)' }}>⚡</div>
          <h1 className="text-2xl font-bold gradient-text">Join EventConnect</h1>
          <p className="text-slate-500 text-sm mt-1">Find events that match your projects</p>
        </div>
        <form onSubmit={handle} className="glass rounded-2xl p-6 flex flex-col gap-4">
          {error && <div className="bg-red-500/10 border border-red-500/20 rounded-xl p-3 text-red-400 text-sm">{error}</div>}
          {[
            { k:'name', label:'Full Name', type:'text', ph:'John Doe' },
            { k:'email', label:'Email', type:'email', ph:'you@example.com' },
            { k:'password', label:'Password', type:'password', ph:'Min 6 characters' },
            { k:'college', label:'College', type:'text', ph:'Your college name' },
            { k:'department', label:'Department', type:'text', ph:'e.g. Computer Science' },
          ].map(({ k, label, type, ph }) => (
            <div key={k}>
              <label className="text-xs text-slate-400 mb-1.5 block font-medium">{label}</label>
              <input className="input-field" type={type} placeholder={ph} value={form[k]} onChange={set(k)} required />
            </div>
          ))}
          <button type="submit" className="btn-primary w-full py-3 text-sm mt-1" disabled={loading}>
            {loading ? 'Creating account…' : 'Create Account'}
          </button>
          <p className="text-center text-xs text-slate-500">
            Already have an account? <Link to="/login" className="text-indigo-400 hover:text-indigo-300">Sign in</Link>
          </p>
        </form>
      </div>
    </div>
  )
}
