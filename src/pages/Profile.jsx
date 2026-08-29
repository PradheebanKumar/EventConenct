import { useState, useEffect } from 'react'
import API from '../api/axios'
import Sidebar from '../components/Sidebar'

const INTERESTS = ['AI/ML','Web Dev','Cybersecurity','Data Science','Blockchain','IoT','Mobile','Cloud','Robotics','AR/VR','Fintech','Open Source']
const PREFS = [
  { key:'new_matches', label:'New event matches', desc:'When a new event matches your project' },
  { key:'deadline_7days', label:'7 days before deadline', desc:'Remind 1 week before registration closes' },
  { key:'deadline_3days', label:'3 days before deadline', desc:'Remind 3 days before registration closes' },
  { key:'deadline_1day', label:'Last day reminder', desc:'Alert on the final day to register' },
  { key:'weekly_digest', label:'Weekly digest', desc:'Top matched events every Monday' },
]

export default function Profile() {
  const [profile, setProfile] = useState(null)
  const [newProject, setNewProject] = useState({ title:'', interests:[] })
  const [msg, setMsg] = useState('')
  const [editPref, setEditPref] = useState(false)

  useEffect(() => { API.get('/user/profile').then(r => setProfile(r.data)).catch(()=>{}) }, [])

  const togglePref = async (key) => {
    const current = profile?.notification_prefs?.[key] ?? true
    await API.put('/user/notification-prefs', { [key]: !current }).catch(()=>{})
    setProfile(prev => ({ ...prev, notification_prefs: { ...prev?.notification_prefs, [key]: !current } }))
  }

  const addProject = async () => {
    if (!newProject.title.trim()) return
    const r = await API.post('/user/projects', newProject)
    setProfile(prev => ({ ...prev, projects: [...(prev?.projects||[]), r.data.project] }))
    setNewProject({ title:'', interests:[] }); setMsg('Project added!')
    setTimeout(() => setMsg(''), 2000)
  }

  const deleteProject = async (id) => {
    await API.delete(`/user/projects/${id}`)
    setProfile(prev => ({ ...prev, projects: prev.projects.filter(p => p.id!==id) }))
  }

  const toggleInterest = t => setNewProject(prev => ({
    ...prev,
    interests: prev.interests.includes(t) ? prev.interests.filter(x=>x!==t) : prev.interests.length<4 ? [...prev.interests,t] : prev.interests
  }))

  if (!profile) return <div className="flex"><Sidebar /><div className="main-content flex items-center justify-center"><div className="spinner" /></div></div>

  return (
    <div className="flex">
      <Sidebar />
      <div className="main-content max-w-3xl">
        <h1 className="text-2xl font-bold text-white mb-6">Profile</h1>

        {msg && <div className="mb-4 glass rounded-xl p-3 text-green-400 text-sm border-green-500/20">{msg}</div>}

        {/* Account info */}
        <div className="glass rounded-2xl p-6 mb-6" style={{ borderColor:'rgba(255,255,255,0.06)' }}>
          <h2 className="font-semibold text-white mb-4 text-sm">Account Info</h2>
          <div className="flex items-center gap-4 mb-4">
            <div className="w-14 h-14 rounded-2xl flex items-center justify-center text-xl font-bold shrink-0"
              style={{ background:'linear-gradient(135deg,#4f46e5,#7c3aed)' }}>
              {profile.name?.charAt(0)?.toUpperCase()}
            </div>
            <div>
              <p className="font-semibold text-white">{profile.name}</p>
              <p className="text-slate-400 text-sm">{profile.email}</p>
              <p className="text-slate-500 text-xs">{profile.college} · {profile.department}</p>
            </div>
          </div>
        </div>

        {/* Projects */}
        <div className="glass rounded-2xl p-6 mb-6" style={{ borderColor:'rgba(255,255,255,0.06)' }}>
          <h2 className="font-semibold text-white mb-4 text-sm">My Projects</h2>

          {(profile.projects || []).length === 0 && (
            <p className="text-slate-600 text-sm mb-4">No projects yet. Add one to get AI recommendations.</p>
          )}

          <div className="flex flex-col gap-2 mb-5">
            {(profile.projects || []).map(p => (
              <div key={p.id} className="flex items-start justify-between gap-3 rounded-xl p-3" style={{ background:'rgba(255,255,255,0.04)', border:'1px solid rgba(255,255,255,0.07)' }}>
                <div>
                  <p className="text-sm font-medium text-slate-200">{p.title}</p>
                  <div className="flex flex-wrap gap-1 mt-1.5">
                    {(p.interests||[]).map((t,i) => <span key={i} className="text-[10px] px-2 py-0.5 rounded-full" style={{ background:'rgba(99,102,241,0.1)',color:'#a5b4fc',border:'1px solid rgba(99,102,241,0.15)' }}>{t}</span>)}
                  </div>
                </div>
                <button onClick={()=>deleteProject(p.id)} className="text-red-400 hover:text-red-300 text-sm shrink-0 hover:bg-red-500/10 rounded-lg p-1.5 transition-colors">✕</button>
              </div>
            ))}
          </div>

          {/* Add project form */}
          <div className="rounded-xl p-4" style={{ background:'rgba(255,255,255,0.03)', border:'1px solid rgba(255,255,255,0.06)' }}>
            <p className="text-xs text-slate-400 font-medium mb-2">Add New Project</p>
            <input className="input-field mb-3" placeholder="Project title e.g. AI Chatbot for Healthcare"
              value={newProject.title} onChange={e=>setNewProject({...newProject,title:e.target.value})} />
            <p className="text-xs text-slate-500 mb-2">Select interests (up to 4)</p>
            <div className="flex flex-wrap gap-1.5 mb-3">
              {INTERESTS.map(t => (
                <button key={t} onClick={()=>toggleInterest(t)}
                  className={`text-xs px-2.5 py-1 rounded-full transition-all ${newProject.interests.includes(t)?'text-indigo-200':'btn-ghost text-slate-500'}`}
                  style={newProject.interests.includes(t)?{background:'rgba(99,102,241,0.2)',border:'1px solid rgba(99,102,241,0.35)'}:{}}>
                  {t}
                </button>
              ))}
            </div>
            <button onClick={addProject} className="btn-primary text-xs py-2 px-4" disabled={!newProject.title.trim()}>+ Add Project</button>
          </div>
        </div>

        {/* Notification preferences */}
        <div className="glass rounded-2xl p-6" style={{ borderColor:'rgba(255,255,255,0.06)' }}>
          <h2 className="font-semibold text-white mb-4 text-sm">Notification Preferences</h2>
          <div className="flex flex-col gap-3">
            {PREFS.map(({ key, label, desc }) => {
              const on = profile?.notification_prefs?.[key] ?? true
              return (
                <div key={key} className="flex items-center justify-between gap-3 py-2 border-b border-white/5 last:border-0">
                  <div>
                    <p className="text-sm text-slate-200 font-medium">{label}</p>
                    <p className="text-xs text-slate-500">{desc}</p>
                  </div>
                  <button onClick={()=>togglePref(key)}
                    className={`w-11 h-6 rounded-full transition-all relative shrink-0 ${on?'bg-indigo-600':'bg-slate-700'}`}>
                    <span className={`absolute top-1 w-4 h-4 rounded-full bg-white transition-all ${on?'left-6':'left-1'}`} />
                  </button>
                </div>
              )
            })}
          </div>
        </div>
      </div>
    </div>
  )
}
