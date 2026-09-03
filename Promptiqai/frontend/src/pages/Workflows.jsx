import { useState, useEffect } from 'react'
import Layout from '../components/Layout'

const TOOL_ICONS = { jenkins: '🏗️', ansible: '⚙️', rest_api: '🌐', email: '📧', slack: '💬' }
const STATUS_STYLES = {
  success: 'bg-green-500/10 text-green-500 border-green-500/20',
  failed:  'bg-red-500/10 text-red-500 border-red-500/20',
  running: 'bg-blue-500/10 text-blue-500 border-blue-500/20',
  cancelled: 'bg-yellow-500/10 text-yellow-500 border-yellow-500/20',
}

function StatusBadge({ status }) {
  const cls = STATUS_STYLES[status] || 'bg-app-input text-app-muted border-app-border'
  return (
    <span className={`text-[10px] px-2 py-0.5 rounded-full border font-bold uppercase ${cls}`}>
      {status || 'never'}
    </span>
  )
}

function WorkflowCard({ workflow, onExecute, onViewHistory, onDelete }) {
  const successRate = workflow.success_rate || 0

  return (
    <div className='bg-app-card rounded-xl border border-app-border p-5 shadow-sm hover:shadow-md transition-all'>
      <div className='flex items-start justify-between mb-3'>
        <div>
          <h3 className='text-sm font-bold text-app-text'>{workflow.name}</h3>
          {workflow.agent_name && (
            <span className='text-[10px] text-app-muted'>Agent: {workflow.agent_name}</span>
          )}
        </div>
        <StatusBadge status={workflow.last_status} />
      </div>

      <p className='text-[11px] text-app-muted leading-relaxed mb-3 line-clamp-2'>
        {workflow.description || 'No description.'}
      </p>

      {/* Schedule */}
      {workflow.schedule_cron && (
        <div className='text-[10px] text-app-muted mb-3 flex items-center gap-1'>
          <span>🕐</span>
          <span className='font-mono bg-app-input px-1.5 py-0.5 rounded'>{workflow.schedule_cron}</span>
        </div>
      )}

      {/* Tools */}
      <div className='flex flex-wrap gap-1 mb-3'>
        {(workflow.tools || []).map(tool => (
          <span key={tool} className='text-[10px] px-2 py-0.5 rounded bg-app-input text-app-muted font-medium'>
            {TOOL_ICONS[tool] || '🔧'} {tool}
          </span>
        ))}
      </div>

      {/* Stats Row */}
      <div className='grid grid-cols-3 gap-2 mb-4 pt-3 border-t border-app-border'>
        <div className='text-center'>
          <p className='text-lg font-bold text-app-text'>{workflow.exec_count || 0}</p>
          <p className='text-[9px] text-app-muted uppercase'>Runs</p>
        </div>
        <div className='text-center'>
          <p className='text-lg font-bold text-green-500'>{successRate}%</p>
          <p className='text-[9px] text-app-muted uppercase'>Success</p>
        </div>
        <div className='text-center'>
          <p className='text-lg font-bold text-app-text'>{workflow.success_count || 0}</p>
          <p className='text-[9px] text-app-muted uppercase'>Passed</p>
        </div>
      </div>

      {/* Actions */}
      <div className='flex gap-2'>
        <button
          onClick={() => onExecute(workflow)}
          className='flex-1 text-[11px] font-bold py-2 rounded-lg bg-blue-600 text-white hover:bg-blue-700 transition-colors'
        >
          ▶ Execute
        </button>
        <button
          onClick={() => onViewHistory(workflow)}
          className='px-3 py-2 text-[11px] font-medium rounded-lg bg-app-input text-app-muted hover:text-app-text transition-colors'
        >
          History
        </button>
        <button
          onClick={() => onDelete(workflow)}
          className='px-3 py-2 text-[11px] font-medium rounded-lg bg-app-input text-red-400 hover:text-red-500 hover:bg-red-500/10 transition-colors'
        >
          ✕
        </button>
      </div>
    </div>
  )
}

function CreateWorkflowModal({ open, onClose, onSave, agents }) {
  const [form, setForm] = useState({ name: '', description: '', agent_id: null, schedule_cron: '', tools: [], trigger_type: 'manual' })
  const allTools = ['jenkins', 'ansible', 'rest_api', 'email', 'slack']

  if (!open) return null

  const toggleTool = (tool) => {
    setForm(f => ({
      ...f,
      tools: f.tools.includes(tool) ? f.tools.filter(t => t !== tool) : [...f.tools, tool]
    }))
  }

  return (
    <div className='fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm'>
      <div className='bg-app-card border border-app-border rounded-2xl p-6 w-full max-w-lg shadow-2xl max-h-[80vh] overflow-y-auto'>
        <h2 className='text-lg font-bold text-app-text mb-4'>Create Workflow</h2>

        <div className='space-y-4'>
          <div>
            <label className='text-[11px] font-bold text-app-muted uppercase mb-1 block'>Workflow Name</label>
            <input
              className='w-full px-3 py-2 rounded-lg bg-app-input border border-app-border text-sm text-app-text focus:outline-none focus:ring-2 focus:ring-blue-500/50'
              value={form.name} onChange={e => setForm({...form, name: e.target.value})}
              placeholder='e.g., Daily Security Scan'
            />
          </div>
          <div>
            <label className='text-[11px] font-bold text-app-muted uppercase mb-1 block'>Description</label>
            <input
              className='w-full px-3 py-2 rounded-lg bg-app-input border border-app-border text-sm text-app-text focus:outline-none focus:ring-2 focus:ring-blue-500/50'
              value={form.description} onChange={e => setForm({...form, description: e.target.value})}
              placeholder='What does this workflow accomplish?'
            />
          </div>
          <div>
            <label className='text-[11px] font-bold text-app-muted uppercase mb-1 block'>Linked Agent</label>
            <select
              className='w-full px-3 py-2 rounded-lg bg-app-input border border-app-border text-sm text-app-text focus:outline-none'
              value={form.agent_id || ''} onChange={e => setForm({...form, agent_id: e.target.value ? parseInt(e.target.value) : null})}
            >
              <option value=''>None (generic execution)</option>
              {agents.map(a => <option key={a.id} value={a.id}>{a.name}</option>)}
            </select>
          </div>
          <div>
            <label className='text-[11px] font-bold text-app-muted uppercase mb-1 block'>Schedule (Cron)</label>
            <input
              className='w-full px-3 py-2 rounded-lg bg-app-input border border-app-border text-sm text-app-text font-mono focus:outline-none focus:ring-2 focus:ring-blue-500/50'
              value={form.schedule_cron} onChange={e => setForm({...form, schedule_cron: e.target.value})}
              placeholder='0 9 * * * (daily at 9am) or leave empty for manual'
            />
            <p className='text-[10px] text-app-muted mt-1'>Format: minute hour day month weekday</p>
          </div>
          <div>
            <label className='text-[11px] font-bold text-app-muted uppercase mb-1 block'>Tools</label>
            <div className='flex flex-wrap gap-2'>
              {allTools.map(tool => (
                <button
                  key={tool}
                  onClick={() => toggleTool(tool)}
                  className={`text-[11px] px-3 py-1.5 rounded-lg font-medium border transition-colors ${
                    form.tools.includes(tool)
                      ? 'bg-blue-600 text-white border-blue-600'
                      : 'bg-app-input text-app-muted border-app-border hover:border-blue-500'
                  }`}
                >
                  {TOOL_ICONS[tool]} {tool}
                </button>
              ))}
            </div>
          </div>
        </div>

        <div className='flex gap-3 mt-6'>
          <button
            onClick={() => onSave(form)}
            disabled={!form.name}
            className='flex-1 py-2.5 rounded-lg bg-blue-600 text-white text-sm font-bold hover:bg-blue-700 transition-colors disabled:opacity-50'
          >
            Create Workflow
          </button>
          <button onClick={onClose} className='px-4 py-2.5 rounded-lg bg-app-input text-app-muted text-sm font-medium hover:text-app-text'>
            Cancel
          </button>
        </div>
      </div>
    </div>
  )
}

function HistoryModal({ open, workflow, onClose }) {
  const [executions, setExecutions] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    if (!open || !workflow) return
    const token = localStorage.getItem('token')
    fetch(`http://localhost:8010/workflows/${workflow.id}/executions`, {
      headers: { Authorization: `Bearer ${token}` }
    })
      .then(r => r.json())
      .then(data => { setExecutions(data.executions || []); setLoading(false) })
      .catch(() => setLoading(false))
  }, [open, workflow])

  if (!open || !workflow) return null

  return (
    <div className='fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm'>
      <div className='bg-app-card border border-app-border rounded-2xl p-6 w-full max-w-2xl shadow-2xl max-h-[80vh] overflow-y-auto'>
        <h2 className='text-lg font-bold text-app-text mb-1'>Execution History: {workflow.name}</h2>
        <p className='text-[11px] text-app-muted mb-4'>{workflow.exec_count} total executions</p>

        {loading ? (
          <p className='text-app-muted text-sm py-4'>Loading...</p>
        ) : executions.length === 0 ? (
          <p className='text-app-muted text-sm py-4'>No executions yet.</p>
        ) : (
          <div className='space-y-2'>
            {executions.map(exec => (
              <div key={exec.id} className='flex items-center gap-3 p-3 rounded-lg bg-app-input border border-app-border'>
                <StatusBadge status={exec.status} />
                <div className='flex-1 min-w-0'>
                  <p className='text-[11px] text-app-text truncate'>{exec.result_summary || exec.error_message || 'No output'}</p>
                  <p className='text-[10px] text-app-muted'>{exec.triggered_by} • {exec.duration_ms}ms • {exec.tokens_used} tokens</p>
                </div>
                <span className='text-[10px] text-app-muted whitespace-nowrap'>
                  {exec.started_at ? new Date(exec.started_at).toLocaleString() : ''}
                </span>
              </div>
            ))}
          </div>
        )}

        <button onClick={onClose} className='mt-4 w-full py-2 rounded-lg bg-app-input text-app-muted text-sm font-medium hover:text-app-text'>
          Close
        </button>
      </div>
    </div>
  )
}

export default function Workflows() {
  const [workflows, setWorkflows] = useState([])
  const [agents, setAgents] = useState([])
  const [loading, setLoading] = useState(true)
  const [showCreate, setShowCreate] = useState(false)
  const [historyWorkflow, setHistoryWorkflow] = useState(null)

  const fetchData = async () => {
    const token = localStorage.getItem('token')
    try {
      const [wfRes, agRes] = await Promise.all([
        fetch('http://localhost:8010/workflows', { headers: { Authorization: `Bearer ${token}` } }),
        fetch('http://localhost:8010/agents', { headers: { Authorization: `Bearer ${token}` } }),
      ])
      const wfData = await wfRes.json()
      const agData = await agRes.json()
      setWorkflows(wfData.workflows || [])
      setAgents(agData.agents || [])
    } catch (e) {
      console.error('Failed to fetch:', e)
    }
    setLoading(false)
  }

  useEffect(() => { fetchData() }, [])

  const handleCreate = async (form) => {
    const token = localStorage.getItem('token')
    try {
      await fetch('http://localhost:8010/workflows', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify(form)
      })
      setShowCreate(false)
      fetchData()
    } catch (e) {
      alert('Failed to create: ' + e.message)
    }
  }

  const handleExecute = async (workflow) => {
    const token = localStorage.getItem('token')
    try {
      const res = await fetch(`http://localhost:8010/workflows/${workflow.id}/execute`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify({ input: '' })
      })
      const data = await res.json()
      alert(`Workflow executed: ${data.status}\n\n${data.output || data.error || ''}`)
      fetchData()
    } catch (e) {
      alert('Execution failed: ' + e.message)
    }
  }

  const handleDelete = async (workflow) => {
    if (!confirm(`Delete workflow "${workflow.name}"?`)) return
    const token = localStorage.getItem('token')
    try {
      await fetch(`http://localhost:8010/workflows/${workflow.id}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${token}` }
      })
      fetchData()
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
            <h1 className='text-xl font-bold text-app-text'>Workflows</h1>
            <p className='text-[11px] text-app-muted mt-1'>Automated task pipelines with scheduling and tool integrations</p>
          </div>
          <button
            onClick={() => setShowCreate(true)}
            className='px-4 py-2 rounded-lg bg-blue-600 text-white text-sm font-bold hover:bg-blue-700 transition-colors shadow-md shadow-blue-600/20'
          >
            + Create Workflow
          </button>
        </div>

        {/* Workflow Grid */}
        {loading ? (
          <div className='text-center py-12 text-app-muted'>Loading workflows...</div>
        ) : workflows.length === 0 ? (
          <div className='text-center py-12'>
            <p className='text-app-muted text-sm'>No workflows configured yet.</p>
            <button onClick={() => setShowCreate(true)} className='mt-3 text-blue-500 text-sm font-medium hover:underline'>
              Create your first workflow →
            </button>
          </div>
        ) : (
          <div className='grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4'>
            {workflows.map(wf => (
              <WorkflowCard
                key={wf.id}
                workflow={wf}
                onExecute={handleExecute}
                onViewHistory={setHistoryWorkflow}
                onDelete={handleDelete}
              />
            ))}
          </div>
        )}
      </div>

      <CreateWorkflowModal open={showCreate} onClose={() => setShowCreate(false)} onSave={handleCreate} agents={agents} />
      <HistoryModal open={!!historyWorkflow} workflow={historyWorkflow} onClose={() => setHistoryWorkflow(null)} />
    </Layout>
  )
}
