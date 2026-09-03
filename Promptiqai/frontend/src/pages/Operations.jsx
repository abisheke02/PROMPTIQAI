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
    <div style={{ padding: '24px', color: '#e2e8f0' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
        <h1 style={{ fontSize: '22px', margin: 0 }}>⚙️ Operations Monitoring</h1>
        <button onClick={triggerCollection} style={btnStyle}>🔄 Collect Now</button>
      </div>

      {/* Summary Cards */}
      {summary && (
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px', marginBottom: '24px' }}>
          <SummaryCard label="System Status" value={summary.status?.toUpperCase()} color={statusColor(summary.status)} />
          <SummaryCard label="Uptime" value={`${summary.uptime_percent}%`} color="#10b981" />
          <SummaryCard label="Queries Today" value={summary.queries_today} color="#6366f1" />
          <SummaryCard label="Avg Response" value={`${summary.avg_response_time_ms}ms`} color="#f59e0b" />
        </div>
      )}

      {/* Service Health */}
      <h2 style={{ fontSize: '16px', marginBottom: '12px' }}>Service Health</h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '12px', marginBottom: '24px' }}>
        {Object.entries(services).map(([name, svc]) => (
          <div key={name} style={{ ...cardStyle, borderLeft: `4px solid ${svc.healthy ? '#10b981' : '#ef4444'}` }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <span style={{ fontWeight: 600, fontSize: '13px', textTransform: 'capitalize' }}>{name}</span>
              <span style={{ fontSize: '18px' }}>{svc.healthy ? '🟢' : '🔴'}</span>
            </div>
            <div style={{ fontSize: '12px', color: '#94a3b8', marginTop: '4px' }}>
              {svc.status}
              {svc.model_count !== undefined && ` • ${svc.model_count} models`}
              {svc.active_shards !== undefined && ` • ${svc.active_shards} shards`}
            </div>
          </div>
        ))}
      </div>

      {/* Resource Metrics */}
      <h2 style={{ fontSize: '16px', marginBottom: '12px' }}>Resource Utilization</h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: '12px', marginBottom: '24px' }}>
        {metrics.filter(m => ['cpu_percent', 'memory_percent', 'disk_percent'].includes(m.metric_name)).map(m => (
          <div key={m.metric_name} style={cardStyle}>
            <div style={{ fontSize: '12px', color: '#94a3b8', marginBottom: '6px' }}>
              {m.metric_name === 'cpu_percent' ? '🖥️ CPU' : m.metric_name === 'memory_percent' ? '🧠 Memory' : '💾 Disk'}
            </div>
            <div style={{ fontSize: '20px', fontWeight: 700, marginBottom: '8px' }}>{m.metric_value}%</div>
            <div style={{ background: '#0f172a', borderRadius: '4px', height: '8px', overflow: 'hidden' }}>
              <div style={{ background: m.metric_value > 85 ? '#ef4444' : m.metric_value > 60 ? '#f59e0b' : '#10b981', width: `${m.metric_value}%`, height: '100%', borderRadius: '4px', transition: 'width 0.5s' }} />
            </div>
          </div>
        ))}
      </div>

      {/* Additional Metrics */}
      <h2 style={{ fontSize: '16px', marginBottom: '12px' }}>Infrastructure Metrics</h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(200px, 1fr))', gap: '10px', marginBottom: '24px' }}>
        {metrics.filter(m => !['cpu_percent', 'memory_percent', 'disk_percent', 'service_healthy'].includes(m.metric_name)).map((m, i) => (
          <div key={i} style={{ ...cardStyle, padding: '12px' }}>
            <div style={{ fontSize: '11px', color: '#64748b', textTransform: 'uppercase' }}>{m.component}</div>
            <div style={{ fontSize: '12px', color: '#94a3b8' }}>{m.metric_name.replace(/_/g, ' ')}</div>
            <div style={{ fontSize: '18px', fontWeight: 600, marginTop: '4px' }}>{m.metric_value} {m.unit}</div>
          </div>
        ))}
      </div>

      {/* Alerts */}
      <h2 style={{ fontSize: '16px', marginBottom: '12px' }}>Active Alerts ({alerts.length})</h2>
      {alerts.length === 0 ? (
        <div style={{ ...cardStyle, textAlign: 'center', color: '#64748b', padding: '24px' }}>✅ No active alerts</div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
          {alerts.map(alert => (
            <div key={alert.id} style={{ ...cardStyle, borderLeft: `4px solid ${severityColor(alert.severity)}`, display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
              <div>
                <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                  <span style={{ ...badgeStyle, background: severityColor(alert.severity) }}>{alert.severity}</span>
                  <span style={{ fontWeight: 500, fontSize: '13px' }}>{alert.message}</span>
                </div>
                <div style={{ fontSize: '11px', color: '#64748b', marginTop: '4px' }}>
                  {alert.component} • {new Date(alert.triggered_at).toLocaleString()}
                </div>
              </div>
              <div style={{ display: 'flex', gap: '6px' }}>
                {!alert.acknowledged_at && (
                  <button onClick={() => acknowledgeAlert(alert.id)} style={smallBtn} title="Acknowledge">👁️</button>
                )}
                <button onClick={() => resolveAlert(alert.id)} style={smallBtn} title="Resolve">✅</button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
    </Layout>
  );
}

function SummaryCard({ label, value, color }) {
  return (
    <div style={cardStyle}>
      <div style={{ fontSize: '11px', color: '#94a3b8', textTransform: 'uppercase', marginBottom: '4px' }}>{label}</div>
      <div style={{ fontSize: '22px', fontWeight: 700, color }}>{value}</div>
    </div>
  );
}

function statusColor(status) {
  return status === 'healthy' ? '#10b981' : status === 'warning' ? '#f59e0b' : '#ef4444';
}

function severityColor(sev) {
  return sev === 'critical' ? '#ef4444' : sev === 'warning' ? '#f59e0b' : '#3b82f6';
}

const btnStyle = { padding: '8px 16px', background: '#6366f1', color: 'white', border: 'none', borderRadius: '6px', fontSize: '13px', cursor: 'pointer' };
const cardStyle = { background: '#1e293b', border: '1px solid #334155', borderRadius: '8px', padding: '16px' };
const badgeStyle = { padding: '2px 8px', borderRadius: '10px', fontSize: '10px', color: 'white', fontWeight: 600, textTransform: 'uppercase' };
const smallBtn = { background: 'none', border: '1px solid #334155', borderRadius: '4px', cursor: 'pointer', padding: '4px 8px', fontSize: '14px' };
