import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import Layout from '../components/Layout'

const SERVICE_LABELS = {
  elasticsearch: 'Elasticsearch',
  ollama: 'Llama3 / Ollama',
  postgres: 'PostgreSQL',
  databricks: 'Databricks',
}

function StatusDot({ status }) {
  if (status === 'healthy' || status === 'configured')
    return <span className='w-2 h-2 bg-green-500 rounded-full inline-block shadow-[0_0_8px_rgba(34,197,94,0.4)]'/>
  if (status === 'demo_mode')
    return <span className='w-2 h-2 bg-yellow-400 rounded-full inline-block shadow-[0_0_8px_rgba(250,204,21,0.4)]'/>
  return <span className='w-2 h-2 bg-red-400 rounded-full inline-block shadow-[0_0_8px_rgba(248,113,113,0.4)]'/>
}

function StatusBadge({ status }) {
  const map = {
    healthy:     'bg-green-500/10 text-green-500 border-green-500/20',
    configured:  'bg-green-500/10 text-green-500 border-green-500/20',
    demo_mode:   'bg-yellow-500/10 text-yellow-500 border-yellow-500/20',
    unreachable: 'bg-red-500/10 text-red-500 border-red-500/20',
  }
  const labels = {
    healthy: 'Healthy', configured: 'Connected',
    demo_mode: 'Demo Mode', unreachable: 'Unreachable',
  }
  return (
    <span className={`text-[10px] px-2 py-0.5 rounded-full border font-bold uppercase ${map[status] || 'bg-app-input text-app-muted border-app-border'}`}>
      {labels[status] || status}
    </span>
  )
}

function StatCard({ label, value, sub, icon, color }) {
  const colors = {
    blue:  'bg-blue-600/10 text-blue-600 border-blue-600/20',
    green: 'bg-green-600/10 text-green-600 border-green-600/20',
    purple:'bg-purple-600/10 text-purple-600 border-purple-600/20',
    orange:'bg-orange-600/10 text-orange-600 border-orange-600/20',
  }
  return (
    <div className='bg-app-card rounded-xl border border-app-border p-5 shadow-sm transition-all hover:shadow-md'>
      <div className='flex items-start justify-between mb-3'>
        <p className='text-[10px] font-bold text-app-muted uppercase tracking-wider'>{label}</p>
        <div className={`w-8 h-8 rounded-lg border flex items-center justify-center text-base ${colors[color]}`}>
          {icon}
        </div>
      </div>
      <p className='text-3xl font-bold text-app-text'>{value ?? '—'}</p>
      {sub && <p className='text-[11px] text-app-muted mt-1 font-medium'>{sub}</p>}
    </div>
  )
}

function timeAgo(iso) {
  if (!iso) return ''
  const diff = Math.floor((Date.now() - new Date(iso)) / 1000)
  if (diff < 60) return `${diff}s ago`
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`
  return `${Math.floor(diff / 86400)}d ago`
}

export default function Dashboard() {
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [syncing, setSyncing] = useState(false)
  const [syncMsg, setSyncMsg] = useState(null)
  const navigate = useNavigate()
  const role = localStorage.getItem('role') || ''

  const fetchStats = async () => {
    const token = localStorage.getItem('token')
    try {
      const res = await fetch('http://localhost:8010/stats', {
        headers: { Authorization: `Bearer ${token}` }
      })
      if (res.status === 401) { navigate('/login'); return }
      setStats(await res.json())
    } catch {
      // keep existing stats, retry on next interval
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchStats()
    const id = setInterval(fetchStats, 15000)
    return () => clearInterval(id)
  }, [])

  const handleSync = async () => {
    setSyncing(true)
    setSyncMsg(null)
    const token = localStorage.getItem('token')
    try {
      const res = await fetch('http://localhost:8010/sync', {
        method: 'POST',
        headers: { Authorization: `Bearer ${token}` }
      })
      const data = await res.json()
      if (res.ok) {
        setSyncMsg({ ok: true, text: `✓ Synced ${data.docs_synced} docs · ${data.chunks_indexed} chunks indexed` })
        fetchStats()
      } else {
        setSyncMsg({ ok: false, text: `✗ ${data.detail}` })
      }
    } catch {
      setSyncMsg({ ok: false, text: '✗ Sync failed — check connection' })
    } finally {
      setSyncing(false)
    }
  }

  return (
    <Layout title='Dashboard'>
      <div className='max-w-6xl mx-auto px-6 py-8'>
        {/* Page title & Actions */}
        <div className='mb-8 flex justify-between items-end'>
          <div>
            <h1 className='text-2xl font-bold text-app-text'>Platform Overview</h1>
            <p className='text-sm text-app-muted mt-1'>Real-time status of your private AI deployment</p>
          </div>
          {(role === 'admin' || role === 'manager') && (
            <button
              onClick={handleSync}
              disabled={syncing}
              className='text-xs bg-green-600 text-white px-4 py-2 rounded-lg font-bold hover:bg-green-700 disabled:opacity-50 transition-all shadow-md shadow-green-600/20'
            >
              {syncing ? '⟳ Syncing...' : '⟳ Sync Databricks'}
            </button>
          )}
        </div>

        {loading ? (
          <div className='flex flex-col items-center justify-center py-32 gap-4'>
            <div className='flex gap-2'>
              {[0,1,2].map(i => (
                <div key={i} className='w-2.5 h-2.5 bg-blue-600 rounded-full animate-bounce' style={{animationDelay:`${i*150}ms`}}/>
              ))}
            </div>
            <p className='text-xs font-bold text-app-muted uppercase tracking-widest'>Connecting to node...</p>
          </div>
        ) : (
          <>
            {/* Sync message */}
            {syncMsg && (
              <div className={`mb-6 px-4 py-3 rounded-lg text-sm font-bold border animate-in fade-in slide-in-from-top-2 duration-300 ${syncMsg.ok ? 'bg-green-500/10 text-green-500 border-green-500/20' : 'bg-red-500/10 text-red-500 border-red-500/20'}`}>
                {syncMsg.text}
              </div>
            )}

            {/* Stat cards */}
            <div className='grid grid-cols-2 lg:grid-cols-4 gap-6 mb-8'>
              <StatCard label='Total Queries' value={stats?.total_queries} sub='Lifetime volume' icon='💬' color='blue'/>
              <StatCard label='Queries Today' value={stats?.queries_today} sub={new Date().toLocaleDateString('en-IN', {day:'numeric',month:'short'})} icon='📈' color='green'/>
              <StatCard label='Docs Indexed' value={stats?.docs_indexed?.toLocaleString()} sub='Searchable chunks' icon='📂' color='purple'/>
              <StatCard label='Active Users' value={stats?.active_users} sub='Last 7 days' icon='👥' color='orange'/>
            </div>

            <div className='grid lg:grid-cols-2 gap-8 mb-8'>
              {/* System health */}
              <div className='bg-app-card rounded-xl border border-app-border shadow-sm p-6'>
                <div className='flex items-center justify-between mb-6'>
                  <h2 className='text-xs font-bold text-app-text uppercase tracking-widest'>Infrastructure</h2>
                  <span className='text-[10px] text-app-muted font-bold bg-app-input px-2 py-0.5 rounded'>LIVE · 15S</span>
                </div>
                <div className='space-y-4'>
                  {Object.entries(stats?.services || {}).map(([svc, status]) => (
                    <div key={svc} className='flex items-center justify-between py-2 border-b border-app-border/50 last:border-0'>
                      <div className='flex items-center gap-3'>
                        <StatusDot status={status} />
                        <div>
                          <p className='text-sm font-bold text-app-text'>{SERVICE_LABELS[svc]}</p>
                          {svc === 'ollama' && stats?.ollama_models?.length > 0 && (
                            <p className='text-[11px] text-app-muted font-medium'>{stats.ollama_models.join(' · ')}</p>
                          )}
                          {svc === 'elasticsearch' && (
                            <p className='text-[11px] text-app-muted font-medium'>Cluster: {stats?.es_cluster_status || 'unknown'}</p>
                          )}
                          {svc === 'databricks' && status === 'demo_mode' && (
                            <p className='text-[11px] text-yellow-500/80 font-medium'>Offline Demo Data Active</p>
                          )}
                        </div>
                      </div>
                      <StatusBadge status={status} />
                    </div>
                  ))}
                </div>
              </div>

              {/* Recent queries */}
              <div className='bg-app-card rounded-xl border border-app-border shadow-sm p-6'>
                <div className='flex items-center justify-between mb-6'>
                  <h2 className='text-xs font-bold text-app-text uppercase tracking-widest'>Audit Feed</h2>
                  <button
                    onClick={() => navigate('/history')}
                    className='text-[10px] text-blue-600 font-bold hover:underline'
                  >
                    FULL LOG →
                  </button>
                </div>
                {stats?.recent_queries?.length === 0 ? (
                  <div className='text-center py-12 text-app-muted text-sm font-medium'>No query traffic detected</div>
                ) : (
                  <div className='space-y-4'>
                    {stats?.recent_queries?.map((q, i) => (
                      <div key={i} className='flex items-start gap-3 py-2 border-b border-app-border/50 last:border-0'>
                        <div className='w-7 h-7 bg-app-input rounded-full flex items-center justify-center shrink-0 mt-0.5 border border-app-border'>
                          <span className='text-app-text text-[10px] font-bold'>{q.user_email?.[0]?.toUpperCase()}</span>
                        </div>
                        <div className='flex-1 min-w-0'>
                          <p className='text-xs text-app-text font-bold truncate'>{q.query}</p>
                          <p className='text-[10px] text-app-muted mt-1 font-medium'>
                            {q.user_email.split('@')[0]} · {q.doc_count} docs · {timeAgo(q.timestamp)}
                          </p>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            {/* Architecture banner */}
            <div className='bg-slate-950 rounded-xl p-8 text-white border border-slate-800 shadow-2xl overflow-hidden relative'>
              <div className='absolute top-0 right-0 w-64 h-64 bg-blue-600/10 blur-3xl rounded-full -mr-32 -mt-32'/>
              <div className='relative z-10 flex items-center justify-between flex-wrap gap-6'>
                <div>
                  <h3 className='font-bold text-xl mb-2'>Air-Gapped Privacy</h3>
                  <p className='text-slate-400 text-sm max-w-md'>Multi-layer security architecture ensures no data ever leaves your internal network. 100% compliant and private.</p>
                </div>
                <div className='flex items-center gap-2 flex-wrap'>
                  {['Databricks', 'Elasticsearch', 'Llama3', 'EnterpriseIQ'].map((step, i) => (
                    <div key={i} className='flex items-center gap-2'>
                       <span className='text-[10px] font-bold bg-white/5 text-white/80 px-4 py-2 rounded-lg border border-white/10 hover:bg-white/10 transition-colors'>
                        {step}
                      </span>
                      {i < 3 && <span className='text-white/20'>→</span>}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </>
        )}
      </div>
    </Layout>
  )
}
