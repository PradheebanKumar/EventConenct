import { useState, useEffect, useCallback } from 'react'
import API from '../api/axios'
import Sidebar from '../components/Sidebar'
import EventCard from '../components/EventCard'

const TYPES = ['All', 'Hackathon', 'Competition', 'Workshop', 'Conference']
const MODES = ['All', 'online', 'offline']
const PAGE_SIZE = 12

const ORG_CATEGORIES = [
  { label: 'All', value: 'All', icon: '🌐' },
  { label: 'IIT', value: 'IIT', icon: '🏛️' },
  { label: 'NIT', value: 'NIT', icon: '🎓' },
  { label: 'Indian College', value: 'Indian College', icon: '📚' },
  { label: 'Foreign Univ', value: 'Foreign', icon: '✈️' },
  { label: 'Industry', value: 'Industry', icon: '🏢' },
  { label: 'Government', value: 'Government', icon: '🏛' },
  { label: 'Open Platform', value: 'Open Platform', icon: '🌍' },
]

export default function AllEvents() {
  const [events, setEvents] = useState([])
  const [trending, setTrending] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(0)
  const [loading, setLoading] = useState(true)
  const [search, setSearch] = useState('')
  const [type, setType] = useState('All')
  const [mode, setMode] = useState('All')
  const [orgCategory, setOrgCategory] = useState('All')
  const [hasMore, setHasMore] = useState(false)

  const load = useCallback(async (reset = false) => {
    setLoading(true)
    const skip = reset ? 0 : page * PAGE_SIZE
    try {
      let events = [], total = 0, hasMoreVal = false

      if (search.trim()) {
        // BERT semantic search — understands meaning (AI → agriculture, NLP → chatbot, etc.)
        const params = { q: search.trim(), limit: PAGE_SIZE + skip }
        if (type !== 'All') params.type = type
        if (mode !== 'All') params.mode = mode
        if (orgCategory !== 'All') params.org_category = orgCategory
        const r = await API.get('/events/search', { params })
        const allResults = r.data.results || []
        events = allResults.slice(skip, skip + PAGE_SIZE)
        total = r.data.total
        hasMoreVal = (skip + PAGE_SIZE) < total
      } else {
        // No search — use plain MongoDB filters
        const params = { limit: PAGE_SIZE, skip }
        if (type !== 'All') params.type = type
        if (mode !== 'All') params.mode = mode
        if (orgCategory !== 'All') params.org_category = orgCategory
        const r = await API.get('/events', { params })
        events = r.data.events || []
        total = r.data.total
        hasMoreVal = r.data.has_more
      }

      if (reset) setEvents(events)
      else setEvents(prev => [...prev, ...events])
      setTotal(total)
      setHasMore(hasMoreVal)
      if (reset) setPage(0)
    } catch (e) {
      console.error('Load error:', e)
    }
    setLoading(false)
  }, [search, type, mode, orgCategory, page])

  useEffect(() => {
    const t = setTimeout(() => { load(true) }, 400)
    return () => clearTimeout(t)
  }, [search, type, mode, orgCategory])

  useEffect(() => {
    API.get('/events/trending?limit=4').then(r => setTrending(r.data.trending || [])).catch(() => {})
  }, [])

  const loadMore = () => { const next = page + 1; setPage(next) }
  useEffect(() => { if (page > 0) load(false) }, [page])

  return (
    <div className="flex">
      <Sidebar />
      <div className="main-content">
        <div className="mb-6">
          <h1 className="text-2xl font-bold text-white mb-1">All Events</h1>
          <p className="text-slate-500 text-sm">
            {search.trim()
              ? <span>🧠 <span className="text-violet-400">Semantic search</span> — finding events by meaning, not just keywords</span>
              : `${total} real events from Devpost, CTFtime, MLH, Codeforces & more`
            }
          </p>
        </div>

        {/* Search & Filters */}
        <div className="glass rounded-2xl p-4 mb-6 flex flex-col gap-3" style={{ borderColor:'rgba(255,255,255,0.07)' }}>
          {/* Search bar */}
          <input
            className="input-field w-full"
            placeholder="Search events, tags, organizer, IIT, NIT, Google…"
            value={search}
            onChange={e => setSearch(e.target.value)}
          />

          {/* Row 1: Event type */}
          <div className="flex gap-2 flex-wrap items-center">
            <span className="text-xs text-slate-500 font-semibold w-16">Type</span>
            {TYPES.map(t => (
              <button
                key={t}
                onClick={() => setType(t)}
                className={`text-xs px-3 py-1.5 rounded-lg font-medium transition-all ${type === t ? 'btn-primary' : 'btn-ghost'}`}
              >{t}</button>
            ))}
          </div>

          {/* Row 2: Mode */}
          <div className="flex gap-2 flex-wrap items-center">
            <span className="text-xs text-slate-500 font-semibold w-16">Mode</span>
            {MODES.map(m => (
              <button
                key={m}
                onClick={() => setMode(m)}
                className={`text-xs px-3 py-1.5 rounded-lg font-medium transition-all capitalize ${mode === m ? 'btn-primary' : 'btn-ghost'}`}
              >{m}</button>
            ))}
          </div>

          {/* Row 3: Organizer Category */}
          <div className="flex gap-2 flex-wrap items-center">
            <span className="text-xs text-slate-500 font-semibold w-16">Organizer</span>
            {ORG_CATEGORIES.map(cat => (
              <button
                key={cat.value}
                onClick={() => setOrgCategory(cat.value)}
                className={`text-xs px-3 py-1.5 rounded-lg font-medium transition-all flex items-center gap-1 ${orgCategory === cat.value ? 'btn-primary' : 'btn-ghost'}`}
              >
                <span>{cat.icon}</span>
                <span>{cat.label}</span>
              </button>
            ))}
          </div>

          {/* Active filters summary */}
          {(type !== 'All' || mode !== 'All' || orgCategory !== 'All' || search) && (
            <div className="flex items-center gap-2 pt-1 border-t border-white/5">
              <span className="text-xs text-slate-500">Active:</span>
              {search && <span className="text-xs bg-blue-500/20 text-blue-300 px-2 py-0.5 rounded-full">"{search}"</span>}
              {type !== 'All' && <span className="text-xs bg-purple-500/20 text-purple-300 px-2 py-0.5 rounded-full">{type}</span>}
              {mode !== 'All' && <span className="text-xs bg-green-500/20 text-green-300 px-2 py-0.5 rounded-full capitalize">{mode}</span>}
              {orgCategory !== 'All' && <span className="text-xs bg-amber-500/20 text-amber-300 px-2 py-0.5 rounded-full">{orgCategory}</span>}
              <button
                onClick={() => { setSearch(''); setType('All'); setMode('All'); setOrgCategory('All') }}
                className="text-xs text-slate-500 hover:text-red-400 ml-auto transition-colors"
              >Clear all ×</button>
            </div>
          )}
        </div>

        {/* Trending */}
        {trending.length > 0 && !search && type === 'All' && orgCategory === 'All' && (
          <div className="mb-6">
            <h2 className="text-sm font-semibold text-slate-400 mb-3 flex items-center gap-2">🔥 Trending (Most Saved)</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
              {trending.map(e => <EventCard key={e._id} event={e} />)}
            </div>
          </div>
        )}

        {/* Events grid */}
        {loading && events.length === 0 ? (
          <div className="flex justify-center py-20"><div className="spinner" /></div>
        ) : events.length === 0 ? (
          <div className="glass rounded-2xl p-12 text-center" style={{ borderColor:'rgba(255,255,255,0.06)' }}>
            <div className="text-4xl mb-4">◈</div>
            <p className="text-slate-400 font-medium">No events found</p>
            <p className="text-slate-600 text-sm mt-1">Try a different search or filter</p>
          </div>
        ) : (
          <>
            <div className="flex items-center justify-between mb-4">
              <p className="text-xs text-slate-500">
                {search.trim()
                  ? `🧠 ${total} semantically matched events for "${search}"`
                  : `${total} total events${orgCategory !== 'All' ? ` · ${orgCategory}` : ''}`}
              </p>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {events.map(e => <EventCard key={e._id} event={e} />)}
            </div>
            {hasMore && (
              <div className="flex justify-center mt-8">
                <button onClick={loadMore} className="btn-ghost px-8" disabled={loading}>
                  {loading ? 'Loading…' : 'Load more'}
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </div>
  )
}
