import { useState, useEffect } from 'react';
import axios from 'axios';
import Layout from '../components/Layout';

const API = import.meta.env.VITE_API_URL || 'http://localhost:8010';

const INDUSTRY_ICONS = {
  healthcare: '🏥',
  pharma: '💊',
  defence: '🛡️',
  banking: '🏦',
};

const INDUSTRY_COLORS = {
  healthcare: { bg: 'from-emerald-500/20 to-teal-500/10', border: 'border-emerald-500/30', text: 'text-emerald-400' },
  pharma: { bg: 'from-purple-500/20 to-violet-500/10', border: 'border-purple-500/30', text: 'text-purple-400' },
  defence: { bg: 'from-amber-500/20 to-orange-500/10', border: 'border-amber-500/30', text: 'text-amber-400' },
  banking: { bg: 'from-blue-500/20 to-cyan-500/10', border: 'border-blue-500/30', text: 'text-blue-400' },
};

export default function Industries() {
  const [industries, setIndustries] = useState([]);
  const [loading, setLoading] = useState(true);
  const [selectedIndustry, setSelectedIndustry] = useState(null);
  const [checklist, setChecklist] = useState(null);
  const [fraudAlerts, setFraudAlerts] = useState(null);
  const [fraudDemo, setFraudDemo] = useState(null);
  const [showFraudPanel, setShowFraudPanel] = useState(false);
  const [runningDemo, setRunningDemo] = useState(false);

  const token = localStorage.getItem('token');
  const headers = { Authorization: `Bearer ${token}` };

  useEffect(() => {
    fetchIndustries();
  }, []);

  const fetchIndustries = async () => {
    try {
      const res = await axios.get(`${API}/industries`, { headers });
      setIndustries(res.data.industries || []);
    } catch (err) {
      console.error('Failed to fetch industries:', err);
    } finally {
      setLoading(false);
    }
  };

  const fetchChecklist = async (name) => {
    try {
      const res = await axios.get(`${API}/industries/${name}/compliance-checklist`, { headers });
      setChecklist(res.data);
    } catch (err) {
      console.error('Failed to fetch checklist:', err);
    }
  };

  const fetchFraudAlerts = async () => {
    try {
      const res = await axios.get(`${API}/industries/banking/fraud-alerts`, { headers });
      setFraudAlerts(res.data);
    } catch (err) {
      console.error('Failed to fetch fraud alerts:', err);
    }
  };

  const runFraudDemo = async () => {
    setRunningDemo(true);
    try {
      const res = await axios.post(`${API}/industries/banking/fraud-demo?count=30`, {}, { headers });
      setFraudDemo(res.data);
    } catch (err) {
      console.error('Fraud demo failed:', err);
    } finally {
      setRunningDemo(false);
    }
  };

  const handleCardClick = (industry) => {
    if (selectedIndustry?.name === industry.name) {
      setSelectedIndustry(null);
      setChecklist(null);
    } else {
      setSelectedIndustry(industry);
      fetchChecklist(industry.name);
    }
  };

  if (loading) {
    return (
      <Layout>
      <div className="flex items-center justify-center h-64">
        <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
      </div>
      </Layout>
    );
  }

  return (
    <Layout>
    <div className="p-6 max-w-7xl mx-auto">
      {/* Header */}
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-white flex items-center gap-3">
          <span className="text-3xl">🏢</span> Industry Modules
        </h1>
        <p className="text-gray-400 mt-1">
          Domain-specific compliance, document schemas, and AI guardrails for regulated sectors
        </p>
      </div>

      {/* Industry Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
        {industries.map((ind) => {
          const colors = INDUSTRY_COLORS[ind.name] || INDUSTRY_COLORS.banking;
          const isSelected = selectedIndustry?.name === ind.name;

          return (
            <div
              key={ind.name}
              onClick={() => handleCardClick(ind)}
              className={`cursor-pointer rounded-xl border p-5 transition-all duration-200
                ${isSelected ? `${colors.border} ring-2 ring-offset-0 ring-${colors.text}` : 'border-gray-700 hover:border-gray-500'}
                bg-gradient-to-br ${colors.bg} hover:scale-[1.02]`}
            >
              <div className="text-4xl mb-3">{INDUSTRY_ICONS[ind.name] || '🏢'}</div>
              <h3 className="text-lg font-semibold text-white">{ind.display_name}</h3>
              <p className="text-gray-400 text-sm mt-1 line-clamp-2">{ind.description}</p>

              <div className="mt-4 flex items-center gap-3 text-xs">
                <span className={`px-2 py-1 rounded-full bg-gray-800 ${colors.text}`}>
                  {ind.compliance_count} Standards
                </span>
                <span className="px-2 py-1 rounded-full bg-gray-800 text-gray-300">
                  {ind.doc_type_count} Doc Types
                </span>
              </div>

              <div className="mt-3">
                <span className={`inline-flex items-center gap-1 text-xs ${ind.is_active ? 'text-green-400' : 'text-gray-500'}`}>
                  <span className={`w-2 h-2 rounded-full ${ind.is_active ? 'bg-green-400' : 'bg-gray-500'}`}></span>
                  {ind.is_active ? 'Active' : 'Inactive'}
                </span>
              </div>
            </div>
          );
        })}
      </div>

      {/* Selected Industry Detail Panel */}
      {selectedIndustry && (
        <div className="bg-gray-800/50 rounded-xl border border-gray-700 p-6 mb-8 animate-in fade-in">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-semibold text-white flex items-center gap-2">
              {INDUSTRY_ICONS[selectedIndustry.name]} {selectedIndustry.display_name}
            </h2>
            <button
              onClick={() => { setSelectedIndustry(null); setChecklist(null); }}
              className="text-gray-400 hover:text-white text-sm"
            >
              ✕ Close
            </button>
          </div>

          {/* Document Types */}
          <div className="mb-6">
            <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-wide mb-3">
              Supported Document Types
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-2">
              {selectedIndustry.document_types?.map((dt, i) => (
                <div key={i} className="bg-gray-900/50 rounded-lg p-3 border border-gray-700">
                  <div className="text-sm font-medium text-white">{dt.label}</div>
                  <div className="text-xs text-gray-400 mt-1">{dt.description}</div>
                  <span className={`inline-block mt-2 text-xs px-2 py-0.5 rounded-full
                    ${dt.sensitivity === 'critical' ? 'bg-red-500/20 text-red-400' :
                      dt.sensitivity === 'high' ? 'bg-orange-500/20 text-orange-400' :
                      'bg-yellow-500/20 text-yellow-400'}`}>
                    {dt.sensitivity} sensitivity
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Compliance Checklist */}
          {checklist && (
            <div>
              <h3 className="text-sm font-semibold text-gray-300 uppercase tracking-wide mb-3">
                Compliance Checklist ({checklist.total_items} items — {checklist.critical_items} critical)
              </h3>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr className="text-left text-gray-400 border-b border-gray-700">
                      <th className="pb-2 pr-4">Standard</th>
                      <th className="pb-2 pr-4">Requirement</th>
                      <th className="pb-2 pr-4">Category</th>
                      <th className="pb-2">Severity</th>
                    </tr>
                  </thead>
                  <tbody>
                    {checklist.checklist?.map((item, i) => (
                      <tr key={i} className="border-b border-gray-800">
                        <td className="py-2 pr-4 text-blue-400 font-medium">{item.standard}</td>
                        <td className="py-2 pr-4 text-gray-300">{item.requirement}</td>
                        <td className="py-2 pr-4 text-gray-400">{item.category}</td>
                        <td className="py-2">
                          <span className={`px-2 py-0.5 rounded-full text-xs
                            ${item.severity === 'critical' ? 'bg-red-500/20 text-red-400' :
                              item.severity === 'high' ? 'bg-orange-500/20 text-orange-400' :
                              'bg-yellow-500/20 text-yellow-400'}`}>
                            {item.severity}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Fraud Detection Section (Banking) */}
      <div className="bg-gray-800/50 rounded-xl border border-gray-700 p-6">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-xl font-semibold text-white flex items-center gap-2">
            🔍 Fraud Detection Engine
            <span className="text-xs bg-blue-500/20 text-blue-400 px-2 py-0.5 rounded-full">Banking</span>
          </h2>
          <div className="flex gap-2">
            <button
              onClick={() => { setShowFraudPanel(!showFraudPanel); fetchFraudAlerts(); }}
              className="px-3 py-1.5 bg-gray-700 hover:bg-gray-600 text-white text-sm rounded-lg transition"
            >
              {showFraudPanel ? 'Hide Alerts' : 'View Alerts'}
            </button>
            <button
              onClick={runFraudDemo}
              disabled={runningDemo}
              className="px-3 py-1.5 bg-blue-600 hover:bg-blue-500 text-white text-sm rounded-lg transition disabled:opacity-50"
            >
              {runningDemo ? '⏳ Running...' : '▶ Run Demo Analysis'}
            </button>
          </div>
        </div>

        <p className="text-gray-400 text-sm mb-4">
          Real-time transaction monitoring with rule-based fraud detection. Flags suspicious patterns
          based on RBI/PMLA guidelines — amount thresholds, velocity checks, geographic anomalies, and structuring detection.
        </p>

        {/* Fraud Demo Results */}
        {fraudDemo && (
          <div className="mt-4 space-y-4">
            <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
              <div className="bg-gray-900/50 rounded-lg p-3 text-center">
                <div className="text-2xl font-bold text-white">{fraudDemo.transactions_analyzed}</div>
                <div className="text-xs text-gray-400">Transactions</div>
              </div>
              <div className="bg-gray-900/50 rounded-lg p-3 text-center">
                <div className="text-2xl font-bold text-red-400">{fraudDemo.summary?.critical || 0}</div>
                <div className="text-xs text-gray-400">Critical</div>
              </div>
              <div className="bg-gray-900/50 rounded-lg p-3 text-center">
                <div className="text-2xl font-bold text-orange-400">{fraudDemo.summary?.high || 0}</div>
                <div className="text-xs text-gray-400">High Risk</div>
              </div>
              <div className="bg-gray-900/50 rounded-lg p-3 text-center">
                <div className="text-2xl font-bold text-yellow-400">{fraudDemo.summary?.medium || 0}</div>
                <div className="text-xs text-gray-400">Medium Risk</div>
              </div>
              <div className="bg-gray-900/50 rounded-lg p-3 text-center">
                <div className="text-2xl font-bold text-purple-400">{fraudDemo.summary?.str_required || 0}</div>
                <div className="text-xs text-gray-400">STR Required</div>
              </div>
            </div>

            {/* Top Alerts */}
            <div>
              <h4 className="text-sm font-semibold text-gray-300 mb-2">Top Flagged Transactions:</h4>
              <div className="space-y-2 max-h-64 overflow-y-auto">
                {fraudDemo.summary?.alerts?.slice(0, 10).map((alert, i) => (
                  <div key={i} className="bg-gray-900/50 rounded-lg p-3 border border-gray-700 flex items-center justify-between">
                    <div>
                      <span className={`text-xs font-bold px-2 py-0.5 rounded-full mr-2
                        ${alert.risk_level === 'CRITICAL' ? 'bg-red-500/20 text-red-400' :
                          alert.risk_level === 'HIGH' ? 'bg-orange-500/20 text-orange-400' :
                          'bg-yellow-500/20 text-yellow-400'}`}>
                        {alert.risk_level}
                      </span>
                      <span className="text-sm text-gray-300">
                        {alert.transaction_id} — ₹{(alert.amount || 0).toLocaleString('en-IN')}
                      </span>
                    </div>
                    <div className="text-xs text-gray-400">
                      Score: {alert.risk_score}/100 • {alert.flag_count} flag(s)
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}

        {/* Live Alerts Panel */}
        {showFraudPanel && fraudAlerts && (
          <div className="mt-4 bg-gray-900/50 rounded-lg p-4 border border-gray-700">
            <h4 className="text-sm font-semibold text-gray-300 mb-2">
              Live Alerts ({fraudAlerts.total_alerts} total)
            </h4>
            {fraudAlerts.total_alerts === 0 ? (
              <p className="text-gray-500 text-sm">No alerts yet. Run the demo analysis to generate sample alerts.</p>
            ) : (
              <div className="space-y-2 max-h-48 overflow-y-auto">
                {fraudAlerts.alerts?.slice(0, 5).map((alert, i) => (
                  <div key={i} className="flex items-center gap-3 text-sm">
                    <span className={`w-2 h-2 rounded-full
                      ${alert.risk_level === 'CRITICAL' ? 'bg-red-400' :
                        alert.risk_level === 'HIGH' ? 'bg-orange-400' : 'bg-yellow-400'}`}></span>
                    <span className="text-gray-300">{alert.transaction_id}</span>
                    <span className="text-gray-500">₹{(alert.amount || 0).toLocaleString('en-IN')}</span>
                    <span className="text-gray-500">{alert.recommended_action?.split('.')[0]}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
    </Layout>
  );
}
