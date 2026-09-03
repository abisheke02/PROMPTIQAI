import { useState, useEffect } from 'react'
import Layout from '../components/Layout'

const AGENT_ICONS = {
  'FinOps Optimizer': '💰',
  'Security Analyst': '🛡️',
  'Infrastructure Automation': '⚙️',
  'Health Analyst': '🏥',
  'custom': '🤖',
}

const TYPE_COLORS = {
  preset: 'bg-purple-500/10 text-purple-500 border-purple-500/20',
  custom: 'bg-blue-500/10 text-blue-500 border-blue-500/20',
}

function StatusBadge({ active }) {
  return active
    ? <span className='text-[10px] px-2 py-0.5 rounded-full border font-bold bg-green-500/10 text-green-500 border-green-500/20'>ACTIVE</span>
    : <span className='text-[10px] px-2 py-0.5 rounded-full border font-bold bg-red-500/10 text-red-500 border-red-500/20'>DISABLED</span>
}

function AgentCard({ agent, onRun, onEdit, onDelete }) {
  const icon = AGENT_ICONS[agent.name] || AGENT_ICONS['custom']
  const typeClass = TYPE_COLORS[agent.type] || TYPE_COLORS['custom']

  return (
    <div className='bg-app-card rounded-xl border border-app-border p-5 shadow-sm hover:shadow-md transition-all group'>
      <div className='flex items-start justify-between mb-3'>
        <div className='flex items-center gap-3'>
          <div className='w-10 h-10 rounded-lg bg-app-input flex items-center justify-center text-xl'>
            {icon}
          </div>
          <div>
            <h3 className='text-sm font-bold text-app-text'>{agent.name}</h3>
            <span className={`text-[10px] px-2 py-0.5 rounded-full border font-bold uppercase ${typeClass}`}>
              {agent.type}
            </span>
          </div>
        </div>
        <StatusBadge active={agent.is_active} />
      </div>

      <p className='text-[11px] text-app-muted leading-relaxed mb-4 line-clamp-2'>
        {agent.description || 'No description provided.'}
      </p>

      {/* Tools */}
      <div className='flex flex-wrap gap-1 mb-4'>
        {(agent.tools_config || []).map(tool => (
          <span key={tool} className='text-[10px] px-2 py-0.5 rounded bg-app-input text-app-muted font-medium'>
            {tool}
          </span>
        ))}
      </div>

      {/* Stats */}
      <div className='flex items-center justify-between text-[10px] text-app-muted mb-4 border-t border-app-border pt-3'>
        <span>Runs: <strong className='text-app-text'>{agent.run_count || 0}</strong></span>
        <span>Last: <strong className='text-app-text'>{agent.last_run_status || 'never'}</strong></span>
        {agent.last_run_at && <span>{timeAgo(agent.last_run_at)}</span>}
      </div>

      {/* Actions */}
      <div className='flex gap-2'>
        <button
          onClick={() => onRun(agent)}
          className='flex-1 text-[11px] font-bold py-2 rounded-lg bg-blue-600 text-white hover:bg-blue-700 transition-colors shadow-sm'
        >
          ▶ Run
        </button>
        <button
          onClick={() => onEdit(agent)}
          className='px-3 py-2 text-[11px] font-medium rounded-lg bg-app-input text-app-muted hover:text-app-text transition-colors'
        >
          Edit
        </button>
        <button
          onClick={() => onDelete(agent)}
          className='px-3 py-2 text-[11px] font-medium rounded-lg bg-app-input text-red-400 hover:text-red-500 hover:bg-red-500/10 transition-colors'
        >
          ✕
        </button>
      </div>
    </div>
  )
}

function CreateModal({ open, onClose, onSave }) {
  const [form, setForm] = useState({ name: '', description: '', system_prompt: '', tools_config: [], type: 'custom' })
  const allTools = ['jenkins', 'ansible', 'rest_api', 'email', 'slack']

  if (!open) return null

  const toggleTool = (tool) => {
    setForm(f => ({
      ...f,
      tools_config: f.tools_config.includes(tool)
        ? f.tools_config.filter(t => t !== tool)
        : [...f.tools_config, tool]
    }))
  }

  return (
    <div className='fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm'>
      <div className='bg-app-card border border-app-border rounded-2xl p-6 w-full max-w-lg shadow-2xl max-h-[80vh] overflow-y-auto'>
        <h2 className='text-lg font-bold text-app-text mb-4'>Create New Agent</h2>

        <div className='space-y-4'>
          <div>
            <label className='text-[11px] font-bold text-app-muted uppercase mb-1 block'>Agent Name</label>
            <input
              className='w-full px-3 py-2 rounded-lg bg-app-input border border-app-border text-sm text-app-text focus:outline-none focus:ring-2 focus:ring-blue-500/50'
              value={form.name} onChange={e => setForm({...form, name: e.target.value})}
              placeholder='e.g., Cost Optimizer, Log Analyzer'
            />
          </div>
          <div>
            <label className='text-[11px] font-bold text-app-muted uppercase mb-1 block'>Description</label>
            <input
              className='w-full px-3 py-2 rounded-lg bg-app-input border border-app-border text-sm text-app-text focus:outline-none focus:ring-2 focus:ring-blue-500/50'
              value={form.description} onChange={e => setForm({...form, description: e.target.value})}
              placeholder='What does this agent do?'
            />
          </div>
          <div>
            <label className='text-[11px] font-bold text-app-muted uppercase mb-1 block'>System Prompt</label>
            <textarea
              className='w-full px-3 py-2 rounded-lg bg-app-input border border-app-border text-sm text-app-text focus:outline-none focus:ring-2 focus:ring-blue-500/50 h-24 resize-none'
              value={form.system_prompt} onChange={e => setForm({...form, system_prompt: e.target.value})}
              placeholder='Instructions for the agent...'
            />
          </div>
          <div>
            <label className='text-[11px] font-bold text-app-muted uppercase mb-1 block'>Tools</label>
            <div className='flex flex-wrap gap-2'>
              {allTools.map(tool => (
                <button
                  key={tool}
                  onClick={() => toggleTool(tool)}
                  className={`text-[11px] px-3 py-1.5 rounded-lg font-medium border transition-colors ${
                    form.tools_config.includes(tool)
                      ? 'bg-blue-600 text-white border-blue-600'
                      : 'bg-app-input text-app-muted border-app-border hover:border-blue-500'
                  }`}
                >
                  {tool}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className='flex gap-3 mt-6'>
          <button
            onClick={() => onSave(form)}
            disabled={!form.name}
            className='flex-1 py-2.5 rounded-lg bg-blue-600 text-white text-sm font-bold hover:bg-blue-700 transition-colors disabled:opacity-50 disabled:cursor-not-allowed'
          >
            Create Agent
          </button>
          <button
            onClick={onClose}
            className='px-4 py-2.5 rounded-lg bg-app-input text-app-muted text-sm font-medium hover:text-app-text transition-colors'
          >
            Cancel
          </button>
        </div>
      </div>
    </div>
  )
}

function RunModal({ open, agent, onClose }) {
  const [input, setInput] = useState('')
  const [result, setResult] = useState(null)
  const [loading, setLoading] = useState(false)

  if (!open || !agent) return null

  const handleRun = async () => {
    setLoading(true)
    setResult(null)
    const token = localStorage.getItem('token')
    try {
      const res = await fetch(`http://localhost:8010/agents/${agent.id}/run`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ input })
      })
      const data = await res.json()
      setResult(data)
    } catch (e) {
      setResult({ status: 'failed', output: e.message })
    }
    setLoading(false)
  }

  return (
    <div className='fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm'>
      <div className='bg-app-card border border-app-border rounded-2xl p-6 w-full max-w-2xl shadow-2xl max-h-[80vh] overflow-y-auto'>
        <h2 className='text-lg font-bold text-app-text mb-1'>Run: {agent.name}</h2>
        <p className='text-[11px] text-app-muted mb-4'>{agent.description}</p>

        <div className='mb-4'>
          <textarea
            className='w-full px-3 py-2 rounded-lg bg-app-input border border-app-border text-sm text-app-text focus:outline-none focus:ring-2 focus:ring-blue-500/50 h-20 resize-none'
            value={input} onChange={e => setInput(e.target.value)}
            placeholder='Enter your task or question for the agent...'
          />
        </div>

        <button
          onClick={handleRun}
          disabled={!input || loading}
          className='w-full py-2.5 rounded-lg bg-blue-600 text-white text-sm font-bold hover:bg-blue-700 transition-colors disabled:opacity-50 mb-4'
        >
          {loading ? '⏳ Running...' : '▶ Execute Agent'}
        </button>

        {result && (
          <div className={`rounded-lg border p-4 ${result.status === 'success' ? 'bg-green-500/5 border-green-500/20' : 'bg-red-500/5 border-red-500/20'}`}>
            <div className='flex items-center gap-2 mb-2'>
              <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${result.status === 'success' ? 'bg-green-500/10 text-green-500' : 'bg-red-500/10 text-red-500'}`}>
                {result.status?.toUpperCase()}
              </span>
              {result.duration_ms && <span className='text-[10px] text-app-muted'>{result.duration_ms}ms</span>}
              {result.tokens_used && <span className='text-[10px] text-app-muted'>{result.tokens_used} tokens</span>}
            </div>
            <pre className='text-[11px] text-app-text whitespace-pre-wrap leading-relaxed'>{result.output}</pre>
            {result.tools_used?.length > 0 && (
              <div className='mt-2 pt-2 border-t border-app-border'>
                <span className='text-[10px] text-app-muted'>Tools used: </span>
                {result.tools_used.map(t => <span key={t} className='text-[10px] px-2 py-0.5 rounded bg-app-input text-app-muted ml-1'>{t}</span>)}
              </div>
            )}
          </div>
        )}

        <button onClick={onClose} className='mt-4 w-full py-2 rounded-lg bg-app-input text-app-muted text-sm font-medium hover:text-app-text'>
          Close
        </button>
      </div>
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

export default function Agents() {
  const [agents, setAgents] = useState([])
  const [loading, setLoading] = useState(true)
  const [showCreate, setShowCreate] = useState(false)
  const [runAgent, setRunAgent] = useState(null)

  const fetchAgents = async () => {
    const token = localStorage.getItem('token')
    try {
      const res = await fetch('http://localhost:8010/agents', {
        headers: { Authorization: `Bearer ${token}` }
      })
      const data = await res.json()
      setAgents(data.agents || [])
    } catch (e) {
      console.error('Failed to fetch agents:', e)
    }
    setLoading(false)
  }

  useEffect(() => { fetchAgents() }, [])

  const handleCreate = async (form) => {
    const token = localStorage.getItem('token')
    try {
      await fetch('http://localhost:8010/agents', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify(form)
      })
      setShowCreate(false)
      fetchAgents()
    } catch (e) {
      alert('Failed to create agent: ' + e.message)
    }
  }

  const handleDelete = async (agent) => {
    if (!confirm(`Delete agent "${agent.name}"?`)) return
    const token = localStorage.getItem('token')
    try {
      await fetch(`http://localhost:8010/agents/${agent.id}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` }
      })
      fetchAgents()
    } catch (e) {
      alert('Failed to delete: ' + e.message)
    }
  }

  return (
    <Layout>
      <div className='max-w-screen-xl mx-auto px-4 py-6'>
        {/* Header */}
        <div className='flex items-center justify-between mb-6'>
          <div>
            <h1 className='text-xl font-bold text-app-text'>AI Agents</h1>
            <p className='text-[11px] text-app-muted mt-1'>Configure and run specialized AI agents for automated tasks</p>
          </div>
          <button
            onClick={() => setShowCreate(true)}
            className='px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-bold hover:bg-blue-700 transition-colors shadow-md shadow-blue-600/20'
          >
            + Create Agent
          </button>
        </div>

        {/* Agent Grid */}
        {loading ? (
          <div className='text-center py-12 text-app-muted'>Loading agents...</div>
        ) : agents.length === 0 ? (
          <div className='text-center py-12'>
            <p className='text-app-muted text-sm'>No agents configured yet.</p>
            <button onClick={() => setShowCreate(true)} className='mt-3 text-blue-500 text-sm font-medium hover:underline'>
              Create your first agent →
            </button>
          </div>
        ) : (
          <div className='grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4'>
            {agents.map(agent => (
              <AgentCard
                key={agent.id}
                agent={agent}
                onRun={setRunAgent}
                onEdit={() => {}}
                onDelete={handleDelete}
              />
            ))}
          </div>
        )}
      </div>

      <CreateModal open={showCreate} onClose={() => setShowCreate(false)} onSave={handleCreate} />
      <RunModal open={!!runAgent} agent={runAgent} onClose={() => setRunAgent(null)} />
    </Layout>
  )
}
