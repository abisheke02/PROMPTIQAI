import { useState, useEffect } from 'react';
import axios from 'axios';
import Layout from '../components/Layout';

const API = import.meta.env.VITE_API_URL || 'http://localhost:8010';

export default function Operations() {
  const [health, setHealth] = useState(null);
  const [alerts, setAlerts] = useState([]);
  const [metrics, setMetrics] = useState([]);
  const [summary, setSummary] = useState(null);
  const [loading, setLoading] = useState(true);

  const token = localStorage.getItem('token');
  const headers = { Authorization: `Bearer ${token}` };

  useEffect(() => { fetchAll(); const interval = setInterval(fetchAll, 30000); return () => clearInterval(interval); }, []);

  const fetchAll = async () => {
    setLoading(true);
    try {
      const [healthRes, alertsRes, metricsRes, summaryRes] = await Promise.allSettled([
        axios.get(`${API}/operations/health`, { headers }),
        axios.get(`${API}/operations/alerts`, { headers }),
        axios.get(`${API}/operations/metrics?hours=1&limit=50`, { headers }),
        axios.get(`${API}/operations/summary`, { headers }),
      ]);
      if (healthRes.status === 'fulfilled') setHealth(healthRes.value.data);
      if (alertsRes.status === 'fulfilled') setAlerts(alertsRes.value.data.alerts || []);
      if (metricsRes.status === 'fulfilled') setMetrics(metricsRes.value.data.latest || []);
      if (summaryRes.status === 'fulfilled') setSummary(summaryRes.value.data);
    } catch (e) { console.error(e); }
    setLoading(false);
  };

  const acknowledgeAlert = async (id) => {
    await axios.post(`${API}/operations/alerts/${id}/acknowledge`, {}, { headers });
    fetchAll();
  };

  const resolveAlert = async (id) => {
    await axios.post(`${API}/operations/alerts/${id}/resolve`, {}, { headers });
    fetchAll();
  };

  const triggerCollection = async () => {
    await axios.post(`${API}/operations/metrics/collect`, {}, { headers });
    fetchAll();
  };

  const services = health?.services || {};

  return (
    <Layout>
      <div className='max-w-6xl mx-auto px-6 py-8'>
        <div className='flex items-center justify-between mb-8'>
          <div>
            <h1 className='text-2xl font-bold text-app-text'>Operations Monitoring</h1>
            <p className='text-sm text-app-muted mt-1'>Live infrastructure health, resource usage, and alerts</p>
          </div>
          <button
            onClick={triggerCollection}
            disabled={loading}
            className='text-sm bg-blue-600 text-white px-5 py-2.5 rounded-xl font-bold hover:bg-blue-700 disabled:opacity-50 transition-all shadow-lg shadow-blue-600/20'
          >
            {loading ? 'Collecting…' : 'Collect Now'}
          </button>
        </div>

        {/* Summary Cards */}
        {summary && (
          <div className='grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8'>
            <SummaryCard label='System Status' value={summary.status?.toUpperCase()} tone={statusTone(summary.status)} />
            <SummaryCard label='Uptime' value={`${summary.uptime_percent}%`} tone='text-green-500' />
            <SummaryCard label='Queries Today' value={summary.queries_today} tone='text-blue-500' />
            <SummaryCard label='Avg Response' value={`${summary.avg_response_time_ms}ms`} tone='text-amber-500' />
          </div>
        )}

        {/* Service Health */}
        <SectionHeading>Service Health</SectionHeading>
        <div className='grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8'>
          {Object.entries(services).map(([name, svc]) => (
            <div key={name} className={`bg-app-card border border-app-border rounded-2xl p-4 border-l-4 ${svc.healthy ? 'border-l-green-500' : 'border-l-red-500'}`}>
              <div className='flex items-center justify-between'>
                <span className='text-sm font-bold text-app-text capitalize'>{name}</span>
                <span className={`w-2 h-2 rounded-full ${svc.healthy ? 'bg-green-500' : 'bg-red-500'}`} />
              </div>
              <div className='text-xs text-app-muted mt-1.5'>
                {svc.status}
                {svc.model_count !== undefined && ` · ${svc.model_count} models`}
                {svc.active_shards !== undefined && ` · ${svc.active_shards} shards`}
              </div>
            </div>
          ))}
          {Object.keys(services).length === 0 && (
            <p className='text-sm text-app-muted col-span-full py-6 text-center'>No service health data yet</p>
          )}
        </div>

        {/* Resource Metrics */}
        <SectionHeading>Resource Utilization</SectionHeading>
        <div className='grid grid-cols-1 sm:grid-cols-3 gap-4 mb-8'>
          {metrics.filter(m => ['cpu_percent', 'memory_percent', 'disk_percent'].includes(m.metric_name)).map(m => (
            <div key={m.metric_name} className='bg-app-card border border-app-border rounded-2xl p-4'>
              <div className='text-xs text-app-muted mb-2'>
                {m.metric_name === 'cpu_percent' ? 'CPU' : m.metric_name === 'memory_percent' ? 'Memory' : 'Disk'}
              </div>
              <div className='text-xl font-bold text-app-text mb-2'>{m.metric_value}%</div>
              <div className='bg-app-input rounded-full h-2 overflow-hidden'>
                <div
                  className={`h-full rounded-full transition-all ${m.metric_value > 85 ? 'bg-red-500' : m.metric_value > 60 ? 'bg-amber-500' : 'bg-green-500'}`}
                  style={{ width: `${m.metric_value}%` }}
                />
              </div>
            </div>
          ))}
          {metrics.filter(m => ['cpu_percent', 'memory_percent', 'disk_percent'].includes(m.metric_name)).length === 0 && (
            <p className='text-sm text-app-muted col-span-full py-6 text-center'>No resource metrics collected yet</p>
          )}
        </div>

        {/* Additional Metrics */}
        <SectionHeading>Infrastructure Metrics</SectionHeading>
        <div className='grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-3 mb-8'>
          {metrics.filter(m => !['cpu_percent', 'memory_percent', 'disk_percent', 'service_healthy'].includes(m.metric_name)).map((m, i) => (
            <div key={i} className='bg-app-card border border-app-border rounded-xl p-3'>
              <div className='text-[10px] text-app-muted uppercase font-bold tracking-wide'>{m.component}</div>
              <div className='text-xs text-app-muted capitalize'>{m.metric_name.replace(/_/g, ' ')}</div>
              <div className='text-base font-bold text-app-text mt-1'>{m.metric_value} {m.unit}</div>
            </div>
          ))}
        </div>

        {/* Alerts */}
        <SectionHeading>Active Alerts ({alerts.length})</SectionHeading>
        {alerts.length === 0 ? (
          <div className='bg-app-card border border-app-border rounded-2xl text-center text-app-muted py-8 text-sm'>No active alerts</div>
        ) : (
          <div className='flex flex-col gap-2'>
            {alerts.map(alert => (
              <div key={alert.id} className={`bg-app-card border border-app-border rounded-2xl p-4 border-l-4 ${severityBorder(alert.severity)} flex items-center justify-between gap-4`}>
                <div className='min-w-0'>
                  <div className='flex items-center gap-2'>
                    <span className={`text-[10px] px-2 py-0.5 rounded-full font-bold uppercase text-white ${severityBg(alert.severity)}`}>{alert.severity}</span>
                    <span className='text-sm font-medium text-app-text truncate'>{alert.message}</span>
                  </div>
                  <div className='text-xs text-app-muted mt-1'>
                    {alert.component} · {new Date(alert.triggered_at).toLocaleString()}
                  </div>
                </div>
                <div className='flex gap-2 shrink-0'>
                  {!alert.acknowledged_at && (
                    <button onClick={() => acknowledgeAlert(alert.id)} title='Acknowledge' className='text-xs font-bold px-3 py-1.5 rounded-lg border border-app-border text-app-muted hover:text-app-text transition-all'>
                      Ack
                    </button>
                  )}
                  <button onClick={() => resolveAlert(alert.id)} title='Resolve' className='text-xs font-bold px-3 py-1.5 rounded-lg border border-green-500/20 bg-green-500/10 text-green-500 hover:bg-green-500/20 transition-all'>
                    Resolve
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </Layout>
  );
}

function SectionHeading({ children }) {
  return <h2 className='text-xs font-bold text-app-muted uppercase tracking-widest mb-3'>{children}</h2>;
}

function SummaryCard({ label, value, tone }) {
  return (
    <div className='bg-app-card border border-app-border rounded-2xl p-4'>
      <div className='text-[10px] text-app-muted uppercase font-bold tracking-widest mb-1.5'>{label}</div>
      <div className={`text-xl font-bold ${tone}`}>{value}</div>
    </div>
  );
}

function statusTone(status) {
  return status === 'healthy' ? 'text-green-500' : status === 'warning' ? 'text-amber-500' : 'text-red-500';
}

function severityBg(sev) {
  return sev === 'critical' ? 'bg-red-500' : sev === 'warning' ? 'bg-amber-500' : 'bg-blue-500';
}

function severityBorder(sev) {
  return sev === 'critical' ? 'border-l-red-500' : sev === 'warning' ? 'border-l-amber-500' : 'border-l-blue-500';
}
