import { useState, useEffect } from 'react'
import Layout from '../components/Layout'
import {
  BarChart, Bar, PieChart, Pie, Cell, LineChart, Line,
  XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend
} from 'recharts'

const token = () => localStorage.getItem('token')

const COLORS = ['#2563eb', '#16a34a', '#ea580c', '#9333ea', '#0891b2', '#dc2626', '#ca8a04']

function StatCard({ label, value, sub, color = 'blue' }) {
  const colors = { blue: 'text-blue-600', green: 'text-green-600', orange: 'text-orange-500', red: 'text-red-500' }
  return (
    <div className='bg-app-card border border-app-border rounded-xl p-5 shadow-sm'>
      <p className='text-[10px] font-bold text-app-muted uppercase tracking-widest mb-2'>{label}</p>
      <p className={`text-3xl font-bold ${colors[color]}`}>{value ?? '—'}</p>
      {sub && <p className='text-[11px] text-app-muted mt-1'>{sub}</p>}
    </div>
  )
}

function Section({ title, icon, loading, children, demo }) {
  return (
    <div className='bg-app-card border border-app-border rounded-2xl p-6 shadow-sm'>
      <div className='flex items-center justify-between mb-5'>
        <div className='flex items-center gap-2'>
          <span className='text-lg'>{icon}</span>
          <h2 className='text-xs font-bold text-app-text uppercase tracking-widest'>{title}</h2>
          {demo && <span className='text-[9px] px-2 py-0.5 rounded-full border font-bold bg-app-input text-app-muted border-app-border'>DEMO</span>}
        </div>
        {loading && (
          <div className='flex gap-1'>
            {[0,1,2].map(i => <div key={i} className='w-1.5 h-1.5 bg-blue-500 rounded-full animate-bounce' style={{animationDelay:`${i*150}ms`}}/>)}
          </div>
        )}
      </div>
      {children}
    </div>
  )
}

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null
  return (
    <div className='bg-app-card border border-app-border rounded-xl p-3 shadow-lg text-xs'>
      {label && <p className='font-bold text-app-text mb-1'>{label}</p>}
      {payload.map((p, i) => (
        <p key={i} style={{ color: p.color }} className='font-medium'>{p.name}: {p.value}</p>
      ))}
    </div>
  )
}

export default function Insights() {
  const role = localStorage.getItem('role') || ''

  const [jiraCompleted, setJiraCompleted] = useState([])
  const [jiraStuck,     setJiraStuck]     = useState([])
  const [leave,         setLeave]         = useState([])
  const [headcount,     setHeadcount]     = useState({})
  const [attrition,     setAttrition]     = useState(null)
  const [dailyStats,    setDailyStats]    = useState([])
  const [loadingJira,   setLoadingJira]   = useState(true)
  const [loadingHrms,   setLoadingHrms]   = useState(true)
  const [demoJira,      setDemoJira]      = useState(false)
  const [demoHrms,      setDemoHrms]      = useState(false)

  useEffect(() => {
    Promise.all([
      fetch('http://localhost:8000/jira/completed', { headers: { Authorization: `Bearer ${token()}` } }).then(r => r.json()),
      fetch('http://localhost:8000/jira/stuck',     { headers: { Authorization: `Bearer ${token()}` } }).then(r => r.json()),
    ]).then(([completed, stuck]) => {
      setJiraCompleted(completed.issues || [])
      setJiraStuck(stuck.issues || [])
      setDemoJira(completed.demo || stuck.demo)
      setLoadingJira(false)
    }).catch(() => setLoadingJira(false))

    fetch('http://localhost:8000/stats/daily', { headers: { Authorization: `Bearer ${token()}` } })
      .then(r => r.json()).then(d => setDailyStats(d.data || [])).catch(() => {})

    Promise.all([
      fetch('http://localhost:8000/hrms/leave?min_days=10', { headers: { Authorization: `Bearer ${token()}` } }).then(r => r.json()),
      fetch('http://localhost:8000/hrms/headcount',          { headers: { Authorization: `Bearer ${token()}` } }).then(r => r.json()),
      fetch('http://localhost:8000/hrms/attrition?months=3', { headers: { Authorization: `Bearer ${token()}` } }).then(r => r.json()),
    ]).then(([lv, hc, att]) => {
      setLeave(lv.employees || [])
      setHeadcount(hc.headcount || {})
      setAttrition(att)
      setDemoHrms(lv.demo || hc.demo)
      setLoadingHrms(false)
    }).catch(() => setLoadingHrms(false))
  }, [])

  const totalHeadcount = Object.values(headcount).reduce((a, b) => a + b, 0)

  // Chart data
  const headcountData = Object.entries(headcount).map(([name, value]) => ({ name, value }))

  const jiraStatusData = [
    { name: 'Completed', value: jiraCompleted.length, fill: '#16a34a' },
    { name: 'Stuck',     value: jiraStuck.length,     fill: '#dc2626' },
  ].filter(d => d.value > 0)

  const leaveData = leave.map(emp => ({
    name: (emp.employee_name || emp.name || '').split(' ')[0],
    days: emp.total_days,
    dept: emp.department,
  }))

  return (
    <Layout title='Insights'>
      <div className='max-w-6xl mx-auto px-6 py-8'>
        <div className='mb-8'>
          <h1 className='text-2xl font-bold text-app-text'>Data Intelligence</h1>
          <p className='text-sm text-app-muted mt-1'>Live insights from Jira, HRMS and platform data</p>
        </div>

        {/* KPI cards */}
        <div className='grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8'>
          <StatCard label='Completed This Week' value={jiraCompleted.length} sub='Jira issues closed'    color='green' />
          <StatCard label='Stuck in Progress'   value={jiraStuck.length}    sub='Idle 5+ days'          color='red' />
          <StatCard label='On Extended Leave'   value={leave.length}        sub='10+ days leave'        color='orange' />
          <StatCard label='Total Headcount'     value={totalHeadcount || '—'} sub='All departments'    color='blue' />
        </div>

        {/* Row 1 — Jira charts */}
        <div className='grid lg:grid-cols-2 gap-6 mb-6'>

          {/* Jira status pie */}
          <Section title='Sprint Status' icon='🎯' loading={loadingJira} demo={demoJira}>
            {jiraStatusData.length > 0 ? (
              <ResponsiveContainer width='100%' height={220}>
                <PieChart>
                  <Pie data={jiraStatusData} dataKey='value' nameKey='name' cx='50%' cy='50%' outerRadius={80} label={({ name, value }) => `${name}: ${value}`}>
                    {jiraStatusData.map((entry, i) => <Cell key={i} fill={entry.fill} />)}
                  </Pie>
                  <Tooltip content={<CustomTooltip />} />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className='flex items-center justify-center h-40 text-app-muted text-sm'>No Jira data</div>
            )}
          </Section>

          {/* Completed issues list */}
          <Section title='Completed This Week' icon='✅' loading={loadingJira} demo={demoJira}>
            {jiraCompleted.length === 0 && !loadingJira ? (
              <p className='text-sm text-app-muted text-center py-8'>No completed issues this week</p>
            ) : (
              <div className='space-y-2 max-h-56 overflow-y-auto'>
                {jiraCompleted.map((issue, i) => (
                  <div key={i} className='flex items-center justify-between py-2 border-b border-app-border/40 last:border-0'>
                    <div className='flex-1 min-w-0 pr-3'>
                      <span className='text-[10px] font-bold text-blue-500 mr-2'>{issue.key}</span>
                      <span className='text-xs text-app-text truncate'>{issue.summary}</span>
                    </div>
                    <span className='text-[10px] text-app-muted shrink-0'>{issue.assignee?.split(' ')[0]}</span>
                  </div>
                ))}
              </div>
            )}
          </Section>
        </div>

        {/* Row 2 — HRMS charts */}
        {(role === 'admin' || role === 'manager') && (
          <div className='grid lg:grid-cols-2 gap-6 mb-6'>

            {/* Headcount bar chart */}
            <Section title='Headcount by Department' icon='👥' loading={loadingHrms} demo={demoHrms}>
              {headcountData.length > 0 ? (
                <ResponsiveContainer width='100%' height={220}>
                  <BarChart data={headcountData} margin={{ top: 5, right: 10, left: -20, bottom: 40 }}>
                    <CartesianGrid strokeDasharray='3 3' stroke='var(--color-border, #e5e7eb)' />
                    <XAxis dataKey='name' tick={{ fontSize: 10, fill: 'var(--color-muted, #6b7280)' }} angle={-35} textAnchor='end' interval={0} />
                    <YAxis tick={{ fontSize: 10, fill: 'var(--color-muted, #6b7280)' }} />
                    <Tooltip content={<CustomTooltip />} />
                    <Bar dataKey='value' name='Employees' radius={[4,4,0,0]}>
                      {headcountData.map((_, i) => <Cell key={i} fill={COLORS[i % COLORS.length]} />)}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <div className='flex items-center justify-center h-40 text-app-muted text-sm'>No headcount data</div>
              )}
            </Section>

            {/* Leave bar chart */}
            <Section title='Extended Leave (10+ Days)' icon='🏖️' loading={loadingHrms} demo={demoHrms}>
              {leaveData.length > 0 ? (
                <ResponsiveContainer width='100%' height={220}>
                  <BarChart data={leaveData} margin={{ top: 5, right: 10, left: -20, bottom: 5 }}>
                    <CartesianGrid strokeDasharray='3 3' stroke='var(--color-border, #e5e7eb)' />
                    <XAxis dataKey='name' tick={{ fontSize: 10, fill: 'var(--color-muted, #6b7280)' }} />
                    <YAxis tick={{ fontSize: 10, fill: 'var(--color-muted, #6b7280)' }} />
                    <Tooltip content={<CustomTooltip />} />
                    <Bar dataKey='days' name='Days Leave' fill='#ea580c' radius={[4,4,0,0]} />
                  </BarChart>
                </ResponsiveContainer>
              ) : (
                <p className='text-sm text-app-muted text-center py-12'>No employees on extended leave</p>
              )}
            </Section>
          </div>
        )}

        {/* Stuck issues table */}
        <Section title='Stuck Issues (5+ Days Idle)' icon='🔴' loading={loadingJira} demo={demoJira}>
          {jiraStuck.length === 0 && !loadingJira ? (
            <p className='text-sm text-app-muted text-center py-6'>No stuck issues — all clear!</p>
          ) : (
            <div className='overflow-x-auto'>
              <table className='w-full text-sm'>
                <thead>
                  <tr className='border-b border-app-border'>
                    <th className='text-left py-2 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Key</th>
                    <th className='text-left py-2 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Summary</th>
                    <th className='text-left py-2 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Assignee</th>
                    <th className='text-left py-2 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Last Update</th>
                  </tr>
                </thead>
                <tbody className='divide-y divide-app-border/40'>
                  {jiraStuck.map((issue, i) => (
                    <tr key={i} className='hover:bg-app-input/40 transition-colors'>
                      <td className='py-2.5 pr-4 font-bold text-red-500 text-xs whitespace-nowrap'>{issue.key}</td>
                      <td className='py-2.5 pr-4 text-app-text max-w-xs truncate'>{issue.summary}</td>
                      <td className='py-2.5 pr-4 text-app-muted text-xs whitespace-nowrap'>{issue.assignee}</td>
                      <td className='py-2.5 text-app-muted text-xs whitespace-nowrap'>{issue.updated?.slice(0,10)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Section>

        {/* Attrition banner */}
        {attrition && (role === 'admin' || role === 'manager') && (
          <div className='mt-6 bg-app-card border border-app-border rounded-2xl p-5 flex items-center justify-between'>
            <div>
              <p className='text-[10px] font-bold text-app-muted uppercase tracking-widest mb-1'>Attrition — Last 3 Months</p>
              <p className='text-3xl font-bold text-app-text'>{attrition.attrition_rate || '—'}</p>
              {attrition.resigned && <p className='text-sm text-app-muted mt-1'>{attrition.resigned} resignations</p>}
            </div>
            {demoHrms && <p className='text-[11px] text-app-muted max-w-xs text-right'>Connect HRMS in Settings → Connectors for live data</p>}
          </div>
        )}

        {/* Platform Usage — real data from audit log */}
        {dailyStats.length > 0 && (
          <div className='mt-6'>
            <Section title='Platform Query Volume (Last 7 Days)' icon='📊' loading={false}>
              <ResponsiveContainer width='100%' height={220}>
                <LineChart data={dailyStats} margin={{ top: 5, right: 20, left: -20, bottom: 5 }}>
                  <CartesianGrid strokeDasharray='3 3' stroke='var(--color-border, #e5e7eb)' />
                  <XAxis dataKey='date' tick={{ fontSize: 10, fill: 'var(--color-muted, #6b7280)' }}
                    tickFormatter={d => d.slice(5)} />
                  <YAxis tick={{ fontSize: 10, fill: 'var(--color-muted, #6b7280)' }} allowDecimals={false} />
                  <Tooltip content={<CustomTooltip />} />
                  <Line type='monotone' dataKey='queries' name='Queries' stroke='#2563eb'
                    strokeWidth={2} dot={{ fill: '#2563eb', r: 4 }} activeDot={{ r: 6 }} />
                </LineChart>
              </ResponsiveContainer>
            </Section>
          </div>
        )}

        <p className='text-[10px] text-app-muted font-bold uppercase tracking-widest mt-5 text-center'>
          {demoJira || demoHrms ? 'Demo data — configure Jira and HRMS in Settings → Connectors' : 'Live data from connected sources'}
        </p>
      </div>
    </Layout>
  )
}
