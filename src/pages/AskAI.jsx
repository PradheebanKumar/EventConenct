import { useState, useRef, useEffect } from 'react'
import Sidebar from '../components/Sidebar'
import { useAuth } from '../context/AuthContext'

// ── Markdown renderer ──────────────────────────────────────────────────────────
function parseMarkdown(text) {
  const lines = text.split('\n')
  let html = ''
  let inList = false
  let listType = ''

  const inline = (line) => line
    .replace(/\*\*(.+?)\*\*/g, '<strong style="color:#e2e8f0;font-weight:600">$1</strong>')
    .replace(/\*([^*\n]+)\*/g, '<em style="color:#c4b5fd">$1</em>')
    .replace(/`([^`]+)`/g, '<code style="background:rgba(99,102,241,0.18);padding:1px 6px;border-radius:4px;font-size:0.82em;font-family:monospace">$1</code>')
    .replace(/\[([^\]]+)\]\((https?:\/\/[^)]+)\)/g,
      '<a href="$2" target="_blank" rel="noopener noreferrer" style="color:#818cf8;text-decoration:underline;text-underline-offset:3px;word-break:break-all">$1</a>')

  const closeList = () => { if (inList) { html += `</${listType}>`; inList = false; listType = '' } }

  for (const line of lines) {
    if (line.startsWith('### ')) {
      closeList()
      html += `<p style="font-size:0.82rem;font-weight:700;color:#a5b4fc;margin:14px 0 4px;letter-spacing:0.02em">${inline(line.slice(4))}</p>`
    } else if (line.startsWith('## ')) {
      closeList()
      html += `<p style="font-size:0.9rem;font-weight:700;color:#c4b5fd;margin:14px 0 6px">${inline(line.slice(3))}</p>`
    } else if (line.startsWith('# ')) {
      closeList()
      html += `<p style="font-size:1rem;font-weight:800;color:#818cf8;margin:14px 0 8px">${inline(line.slice(2))}</p>`
    } else if (line.trim() === '---') {
      closeList()
      html += '<div style="border-top:1px solid rgba(255,255,255,0.08);margin:10px 0"></div>'
    } else if (line.match(/^[*-] /)) {
      const content = inline(line.replace(/^[*-] /, ''))
      if (!inList || listType !== 'ul') { closeList(); html += '<ul style="margin:4px 0;padding-left:0;list-style:none">'; inList = true; listType = 'ul' }
      html += `<li style="display:flex;gap:8px;margin:3px 0;color:#cbd5e1;line-height:1.55"><span style="color:#6366f1;flex-shrink:0;margin-top:2px">•</span><span>${content}</span></li>`
    } else if (line.match(/^\s{2,}[*-] /)) {
      const content = inline(line.replace(/^\s+[*-] /, ''))
      html += `<li style="display:flex;gap:8px;margin:2px 0 2px 20px;color:#94a3b8;font-size:0.85rem;list-style:none"><span style="color:#4f46e5;flex-shrink:0">◦</span><span>${content}</span></li>`
    } else if (line.match(/^\d+\. /)) {
      const num = line.match(/^(\d+)\./)[1]
      const content = inline(line.replace(/^\d+\. /, ''))
      if (!inList || listType !== 'ol') { closeList(); html += '<ol style="margin:4px 0;padding-left:0;list-style:none;counter-reset:item">'; inList = true; listType = 'ol' }
      html += `<li style="display:flex;gap:10px;margin:4px 0;color:#cbd5e1;line-height:1.55"><span style="color:#6366f1;font-weight:700;flex-shrink:0;min-width:18px">${num}.</span><span>${content}</span></li>`
    } else if (line.trim() === '') {
      closeList()
      html += '<div style="height:5px"></div>'
    } else {
      closeList()
      html += `<p style="margin:3px 0;line-height:1.65;color:#cbd5e1">${inline(line)}</p>`
    }
  }
  closeList()
  return html
}

// ── Tool badges ────────────────────────────────────────────────────────────────
const TOOL_META = {
  search_hackathons: { icon: '🔍', label: 'Searching hackathons' },
  check_deadlines:   { icon: '⏰', label: 'Checking deadlines' },
  get_saved_events:  { icon: '♥',  label: 'Fetching saved events' },
  get_user_projects: { icon: '📁', label: 'Comparing projects' },
  get_pitch_advice:  { icon: '✦',  label: 'Generating pitch advice' },
  get_profile:       { icon: '◉',  label: 'Reading your profile' },
  add_project:       { icon: '＋', label: 'Adding project' },
}

const SUGGESTIONS = [
  'Find AI hackathons closing this month',
  'Which of my projects fits the most hackathons?',
  'Show my saved events with upcoming deadlines',
  'Give me pitch advice for my top project',
  'Find government hackathons for IoT projects',
]

// ── Message component ──────────────────────────────────────────────────────────
function Message({ msg }) {
  const isUser = msg.role === 'user'
  return (
    <div className={`flex ${isUser ? 'justify-end' : 'justify-start'} mb-5`}>
      {!isUser && (
        <div className="w-7 h-7 rounded-lg flex-shrink-0 flex items-center justify-center text-xs mr-2.5 mt-0.5"
          style={{ background: 'linear-gradient(135deg,#4f46e5,#7c3aed)' }}>⚡</div>
      )}
      <div className={`flex flex-col ${isUser ? 'items-end' : 'items-start'}`} style={{ maxWidth: '78%' }}>
        {/* Tool badges */}
        {!isUser && msg.tools?.length > 0 && (
          <div className="flex flex-wrap gap-1 mb-2">
            {msg.tools.map(t => {
              const m = TOOL_META[t] || { icon: '⚙️', label: t }
              return (
                <span key={t} className="inline-flex items-center gap-1 text-[11px] px-2.5 py-1 rounded-full"
                  style={{ background: 'rgba(79,70,229,0.12)', color: '#a5b4fc', border: '1px solid rgba(99,102,241,0.2)' }}>
                  {m.icon} {m.label}
                </span>
              )
            })}
          </div>
        )}
        {/* Bubble */}
        <div className="rounded-2xl px-4 py-3 text-sm"
          style={isUser ? {
            background: 'linear-gradient(135deg,#4f46e5,#6d28d9)',
            color: '#f1f5f9',
            borderBottomRightRadius: '4px',
          } : {
            background: 'rgba(15,23,42,0.7)',
            border: '1px solid rgba(255,255,255,0.06)',
            borderBottomLeftRadius: '4px',
          }}>
          {isUser
            ? <p style={{ lineHeight: 1.6, color: '#f1f5f9' }}>{msg.content}</p>
            : <div dangerouslySetInnerHTML={{ __html: parseMarkdown(msg.content) }} />
          }
          {msg.streaming && (
            <span className="inline-block w-1.5 h-3.5 ml-1 rounded-sm align-middle"
              style={{ background: '#818cf8', animation: 'pulse 1s infinite' }} />
          )}
        </div>
      </div>
      {isUser && (
        <div className="w-7 h-7 rounded-lg flex-shrink-0 flex items-center justify-center text-[10px] font-bold ml-2.5 mt-0.5"
          style={{ background: 'rgba(99,102,241,0.2)', color: '#818cf8', border: '1px solid rgba(99,102,241,0.25)' }}>
          You
        </div>
      )}
    </div>
  )
}

// ── Main page ──────────────────────────────────────────────────────────────────
export default function AskAI() {
  const { user } = useAuth()

  // user comes from AuthContext useEffect (async) — read email directly from localStorage
  // so sessionKey is correct on first render, before AuthContext has loaded user into state
  const storedUser = (() => { try { return JSON.parse(localStorage.getItem('user') || '{}') } catch { return {} } })()
  const email = user?.email || storedUser?.email || 'guest'
  const sessionKey = `ec_ai_session_${email}`
  const messagesKey = `ec_ai_messages_${email}`

  // Persist session ID across navigation — same session until user clears chat
  const [sessionId] = useState(() => {
    const stored = localStorage.getItem(sessionKey)
    if (stored) return stored
    const id = crypto.randomUUID()
    localStorage.setItem(sessionKey, id)
    return id
  })

  // Persist messages across navigation
  const [messages, setMessages] = useState(() => {
    try {
      const stored = localStorage.getItem(messagesKey)
      return stored ? JSON.parse(stored) : []
    } catch { return [] }
  })

  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const bottomRef = useRef(null)
  const inputRef = useRef(null)
  const textareaRef = useRef(null)

  // Save messages to localStorage whenever they change
  useEffect(() => {
    // Keep only last 30 messages to avoid hitting localStorage size limit
    const toSave = messages.slice(-30).map(m => ({ ...m, streaming: false }))
    try { localStorage.setItem(messagesKey, JSON.stringify(toSave)) } catch {}
  }, [messages])

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const sendMessage = async (text) => {
    const question = (text || input).trim()
    if (!question || loading) return
    setInput('')
    if (textareaRef.current) { textareaRef.current.style.height = '44px' }

    setMessages(prev => [...prev, { role: 'user', content: question }])
    setLoading(true)

    const aiId = Date.now()
    setMessages(prev => [...prev, { id: aiId, role: 'ai', content: '', tools: [], streaming: true }])

    try {
      const token = localStorage.getItem('token')
      const res = await fetch('http://127.0.0.1:8000/agent/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Authorization': `Bearer ${token}` },
        body: JSON.stringify({ message: question, session_id: sessionId }),
      })
      if (!res.ok) throw new Error(`HTTP ${res.status}`)

      const reader = res.body.getReader()
      const decoder = new TextDecoder()

      while (true) {
        const { done, value } = await reader.read()
        if (done) break
        for (const line of decoder.decode(value).split('\n')) {
          if (!line.startsWith('data: ')) continue
          try {
            const p = JSON.parse(line.slice(6))
            if (p.type === 'tools') {
              setMessages(prev => prev.map(m => m.id === aiId ? { ...m, tools: p.tools } : m))
            } else if (p.type === 'text') {
              setMessages(prev => prev.map(m => m.id === aiId ? { ...m, content: m.content + p.text } : m))
            } else if (p.type === 'done') {
              setMessages(prev => prev.map(m => m.id === aiId ? { ...m, streaming: false } : m))
            }
          } catch {}
        }
      }
    } catch {
      setMessages(prev => prev.map(m =>
        m.id === aiId ? { ...m, content: 'Something went wrong. Please try again.', streaming: false } : m
      ))
    }
    setLoading(false)
    inputRef.current?.focus()
  }

  const handleKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); sendMessage() }
  }

  return (
    <div className="flex" style={{ minHeight: '100vh' }}>
      <Sidebar />

      {/* Main content — offset for fixed sidebar */}
      <div style={{ marginLeft: '220px', flex: 1, display: 'flex', flexDirection: 'column', height: '100vh', overflow: 'hidden' }}>

        {/* Header */}
        <div style={{ borderBottom: '1px solid rgba(255,255,255,0.05)', padding: '14px 24px', flexShrink: 0 }}
          className="flex items-center gap-3">
          <div className="w-8 h-8 rounded-lg flex items-center justify-center text-sm flex-shrink-0"
            style={{ background: 'linear-gradient(135deg,#4f46e5,#7c3aed)' }}>⚡</div>
          <div>
            <p className="font-semibold text-slate-100 text-sm">EventConnect AI</p>
            <p className="text-[10px] text-slate-500">Groq Router · Gemini Executor · LangChain · LangSmith</p>
          </div>
          <div className="ml-auto flex items-center gap-3">
            {messages.length > 0 && (
              <button
                onClick={() => {
                  const newId = crypto.randomUUID()
                  localStorage.setItem(sessionKey, newId)
                  localStorage.removeItem(messagesKey)
                  setMessages([])
                  window.location.reload()
                }}
                style={{ fontSize: '11px', color: '#475569', background: 'none', border: 'none', cursor: 'pointer', padding: '4px 8px', borderRadius: '6px' }}
                onMouseEnter={e => e.currentTarget.style.color = '#94a3b8'}
                onMouseLeave={e => e.currentTarget.style.color = '#475569'}>
                Clear chat
              </button>
            )}
            <div className="flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" style={{ animation: 'pulse 2s infinite' }} />
              <span className="text-[11px] text-emerald-500">Online</span>
            </div>
          </div>
        </div>

        {/* Messages */}
        <div style={{ flex: 1, overflowY: 'auto', padding: '24px 28px' }}>
          {messages.length === 0 && (
            <div className="flex flex-col items-center justify-center h-full text-center">
              <div className="w-14 h-14 rounded-2xl flex items-center justify-center text-2xl mb-4"
                style={{ background: 'linear-gradient(135deg,#4f46e5,#7c3aed)' }}>⚡</div>
              <h2 className="font-bold text-slate-200 text-base mb-1">Ask me anything</h2>
              <p className="text-slate-500 text-sm mb-8 max-w-xs leading-relaxed">
                Find hackathons, check deadlines, compare projects, and get AI pitch advice.
              </p>
              <div className="flex flex-col gap-2 w-full max-w-sm">
                {SUGGESTIONS.map(s => (
                  <button key={s} onClick={() => sendMessage(s)}
                    className="text-left text-sm px-4 py-2.5 rounded-xl transition-all"
                    style={{ background: 'rgba(15,23,42,0.6)', border: '1px solid rgba(255,255,255,0.06)', color: '#94a3b8' }}
                    onMouseEnter={e => { e.currentTarget.style.borderColor = 'rgba(99,102,241,0.35)'; e.currentTarget.style.color = '#a5b4fc' }}
                    onMouseLeave={e => { e.currentTarget.style.borderColor = 'rgba(255,255,255,0.06)'; e.currentTarget.style.color = '#94a3b8' }}>
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}
          {messages.map((msg, i) => <Message key={msg.id || i} msg={msg} />)}
          <div ref={bottomRef} />
        </div>

        {/* Input */}
        <div style={{ borderTop: '1px solid rgba(255,255,255,0.05)', padding: '14px 24px', flexShrink: 0 }}>
          <div className="flex gap-2 items-end">
            <textarea
              ref={el => { inputRef.current = el; textareaRef.current = el }}
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={handleKey}
              placeholder="Ask about hackathons, deadlines, your projects..."
              rows={1}
              disabled={loading}
              style={{
                flex: 1, resize: 'none', borderRadius: '12px', padding: '10px 14px',
                fontSize: '0.875rem', color: '#e2e8f0', outline: 'none',
                background: 'rgba(15,23,42,0.7)', border: '1px solid rgba(255,255,255,0.07)',
                minHeight: '44px', maxHeight: '120px', fontFamily: 'Inter, sans-serif',
                lineHeight: 1.5, transition: 'border-color 0.15s',
              }}
              onFocus={e => e.target.style.borderColor = 'rgba(99,102,241,0.5)'}
              onBlur={e => e.target.style.borderColor = 'rgba(255,255,255,0.07)'}
              onInput={e => {
                e.target.style.height = 'auto'
                e.target.style.height = Math.min(e.target.scrollHeight, 120) + 'px'
              }}
            />
            <button onClick={() => sendMessage()} disabled={loading || !input.trim()}
              style={{
                width: '42px', height: '42px', borderRadius: '12px', flexShrink: 0,
                display: 'flex', alignItems: 'center', justifyContent: 'center',
                background: loading || !input.trim() ? 'rgba(79,70,229,0.25)' : 'linear-gradient(135deg,#4f46e5,#7c3aed)',
                cursor: loading || !input.trim() ? 'not-allowed' : 'pointer',
                border: 'none', color: 'white', fontSize: '1rem', transition: 'all 0.15s',
              }}>
              {loading
                ? <span style={{ width: 14, height: 14, border: '2px solid rgba(255,255,255,0.3)', borderTopColor: 'white', borderRadius: '50%', display: 'inline-block', animation: 'spin 0.75s linear infinite' }} />
                : '↑'}
            </button>
          </div>
          <p style={{ fontSize: '10px', color: '#334155', textAlign: 'center', marginTop: '8px' }}>
            Enter to send · Shift+Enter for new line
          </p>
        </div>

      </div>
    </div>
  )
}
