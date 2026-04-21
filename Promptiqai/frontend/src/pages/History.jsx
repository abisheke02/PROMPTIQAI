import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import Layout from '../components/Layout'

function timeAgo(iso) {
  if (!iso) return ''
  const diff = Math.floor((Date.now() - new Date(iso)) / 1000)
  if (diff < 60) return `${diff}s ago`
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`
  return `${Math.floor(diff / 86400)}d ago`
}

function RoleBadge({ role }) {
  const styles = {
    admin:   'bg-purple-500/10 text-purple-500 border-purple-500/20',
    manager: 'bg-blue-500/10 text-blue-500 border-blue-500/20',
    analyst: 'bg-app-input text-app-muted border-app-border',
  }
  return (
    <span className={`text-[10px] px-2 py-0.5 rounded-full border capitalize font-bold ${styles[role] || styles.analyst}`}>
      {role}
    </span>
  )
}

function exportCSV(rows) {
  const header = ['Timestamp', 'User', 'Role', 'Query', 'Docs Retrieved', 'Doc Count']
  const lines = rows.map(r => [
    r.timestamp,
    r.user_email || '',
    r.user_role || '',
    `"${(r.query || '').replace(/"/g, '""')}"`,
    `"${(r.retrieved_doc_ids || []).join(', ')}"`,
    r.retrieved_doc_ids?.length || 0,
  ].join(','))
  const csv = [header.join(','), ...lines].join('\n')
  const blob = new Blob([csv], { type: 'text/csv' })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `promptiq_audit_log_${new Date().toISOString().slice(0,10)}.csv`
  a.click()
  URL.revokeObjectURL(url)
}

export default function History() {
  const [allRows, setAllRows] = useState([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const navigate = useNavigate()
  const role = localStorage.getItem('role') || 'analyst'
  const email = localStorage.getItem('email') || ''

  useEffect(() => {
    const token = localStorage.getItem('token')
    fetch('http://localhost:8000/history', {
      headers: { Authorization: `Bearer ${token}` }
    })
      .then(r => r.json())
      .then(data => {
        if (Array.isArray(data)) {
          setAllRows(data);
        } else {
          setAllRows([]);
        }
        setLoading(false);
      })
      .catch(() => setLoading(false))
  }, [])

  const filtered = allRows.filter(r =>
    !search ||
    r.query?.toLowerCase().includes(search.toLowerCase()) ||
    r.user_email?.toLowerCase().includes(search.toLowerCase())
  )

  const todayCount = allRows.filter(r =>
    r.timestamp && new Date(r.timestamp).toDateString() === new Date().toDateString()
  ).length

  return (
    <Layout title='Audit Engine'>
      <div className='max-w-6xl mx-auto px-6 py-8'>
        {/* Page title + stats */}
        <div className='flex items-start justify-between mb-8 flex-wrap gap-4'>
          <div>
            <h1 className='text-2xl font-bold text-app-text'>Query Audit Log</h1>
            <p className='text-sm text-app-muted mt-1'>
              {role === 'analyst'
                ? `Showing personal history · ${email}`
                : `Global access active · Viewing all organisational traffic`}
            </p>
          </div>
          <div className='flex items-center gap-4'>
            <div className='text-center bg-app-card border border-app-border rounded-xl px-5 py-3 shadow-sm'>
              <p className='text-2xl font-bold text-app-text'>{allRows.length}</p>
              <p className='text-[10px] font-bold text-app-muted uppercase tracking-widest'>Total</p>
            </div>
            <div className='text-center bg-app-card border border-app-border rounded-xl px-5 py-3 shadow-sm'>
              <p className='text-2xl font-bold text-blue-600'>{todayCount}</p>
              <p className='text-[10px] font-bold text-app-muted uppercase tracking-widest'>Today</p>
            </div>
            <button
              onClick={() => exportCSV(filtered)}
              className='flex items-center gap-2 text-xs bg-app-card border border-app-border rounded-xl px-5 py-3 shadow-sm hover:bg-app-input transition-all font-bold text-app-text'
            >
              ⬇ EXPORT LOG
            </button>
          </div>
        </div>

        {/* Role notice for admin/manager */}
        {role !== 'analyst' && (
          <div className='flex items-center gap-3 bg-blue-500/10 border border-blue-500/20 rounded-xl px-5 py-3 mb-6'>
            <span className='animate-pulse'>🛡️</span>
            <p className='text-xs text-app-text font-bold uppercase tracking-wide'>
              Elevated privileges active: All queries are visible for security auditing.
            </p>
          </div>
        )}

        {/* Search bar */}
        <div className='relative mb-6'>
          <span className='absolute left-4 top-1/2 -translate-y-1/2 text-app-muted text-sm'>🔎</span>
          <input
            className='w-full pl-10 pr-4 py-3 text-sm border border-app-border rounded-xl bg-app-card text-app-text focus:outline-none focus:ring-4 focus:ring-blue-500/5 shadow-sm transition-all'
            placeholder='Search indices, queries or users...'
            value={search}
            onChange={e => setSearch(e.target.value)}
          />
          {search && (
            <button
              onClick={() => setSearch('')}
              className='absolute right-4 top-1/2 -translate-y-1/2 text-app-muted hover:text-app-text text-sm'
            >✕</button>
          )}
        </div>

        {/* Table container */}
        <div className='bg-app-card border border-app-border rounded-2xl overflow-hidden shadow-sm'>
          {loading ? (
            <div className='flex flex-col items-center justify-center py-20 gap-4 font-bold text-app-muted uppercase tracking-widest text-[10px]'>
              <div className='flex gap-2'>
                {[0,1,2].map(i => (
                  <div key={i} className='w-2 h-2 bg-blue-600 rounded-full animate-bounce' style={{animationDelay:`${i*150}ms`}}/>
                ))}
              </div>
              Streaming log data...
            </div>
          ) : filtered.length === 0 ? (
            <div className='p-20 text-center text-app-muted text-sm font-medium'>
              {search ? 'Zero matches found for your criteria' : 'No activity recorded in audit trail'}
            </div>
          ) : (
            <table className='w-full text-sm'>
              <thead>
                <tr className='bg-app-input border-b border-app-border'>
                  <th className='text-left px-6 py-4 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Timeline</th>
                  {role !== 'analyst' && (
                    <th className='text-left px-6 py-4 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Accessing Identity</th>
                  )}
                  <th className='text-left px-6 py-4 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Intelligence Query</th>
                  <th className='text-left px-6 py-4 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Retrieved Segments</th>
                  <th className='text-left px-6 py-4 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Hits</th>
                </tr>
              </thead>
              <tbody className='divide-y divide-app-border/50'>
                {filtered.map((row, i) => (
                  <tr key={i} className='hover:bg-app-input/50 transition-colors group'>
                    <td className='px-6 py-4 whitespace-nowrap'>
                      <p className='text-xs text-app-text font-bold group-hover:text-blue-500 transition-colors'>{timeAgo(row.timestamp)}</p>
                      <p className='text-[10px] text-app-muted font-medium mt-0.5'>{new Date(row.timestamp).toLocaleString('en-IN', {
                        day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit'
                      })}</p>
                    </td>
                    {role !== 'analyst' && (
                      <td className='px-6 py-4 whitespace-nowrap'>
                        <p className='text-xs text-app-text font-bold'>{row.user_email?.split('@')[0]}</p>
                        <div className='mt-1'>
                          <RoleBadge role={row.user_role} />
                        </div>
                      </td>
                    )}
                    <td className='px-6 py-4'>
                      <p className='text-xs text-app-text font-medium leading-relaxed line-clamp-2 max-w-sm italic'>"{row.query?.trim()}"</p>
                    </td>
                    <td className='px-6 py-4'>
                      <div className='flex flex-wrap gap-1.5'>
                        {(row.retrieved_doc_ids || []).slice(0, 2).map((id, j) => (
                          <span key={j} className='text-[10px] bg-blue-500/5 text-blue-500 px-2 py-0.5 rounded border border-blue-500/20 font-bold'>
                            {id.slice(0, 15)}...
                          </span>
                        ))}
                        {(row.retrieved_doc_ids || []).length > 2 && (
                          <span className='text-[10px] text-app-muted font-bold ml-1'>+{row.retrieved_doc_ids.length - 2} MORE</span>
                        )}
                      </div>
                    </td>
                    <td className='px-6 py-4'>
                      <span className='text-xs font-bold text-app-text bg-app-input px-3 py-1 rounded-lg border border-app-border'>
                        {row.retrieved_doc_ids?.length || 0}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        {filtered.length > 0 && (
          <div className='flex items-center justify-between mt-6 px-2'>
            <p className='text-[10px] text-app-muted font-bold uppercase tracking-widest'>
              Immutable Audit Segment · PG-SQL DB
            </p>
            <p className='text-[10px] text-app-muted font-bold uppercase tracking-widest'>
              {filtered.length} Indices Displayed
            </p>
          </div>
        )}
      </div>
    </Layout>
  )
}
