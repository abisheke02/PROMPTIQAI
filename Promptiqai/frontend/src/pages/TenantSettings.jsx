import { useState, useEffect } from 'react';
import axios from 'axios';
import Layout from '../components/Layout';

const API = 'http://localhost:8010';

const PLAN_STYLES = {
  free:       'bg-app-input text-app-muted',
  pro:        'bg-blue-500/10 text-blue-500',
  enterprise: 'bg-amber-500/10 text-amber-500',
};

const TABS = ['info', 'sso', 'members', 'usage'];

const inputClass = 'w-full bg-app-input border border-app-border rounded-xl px-4 py-2.5 text-sm text-app-text focus:outline-none focus:ring-4 focus:ring-blue-600/5 focus:border-blue-600/50';
const labelClass = 'text-[10px] font-bold text-app-muted uppercase tracking-widest mb-1.5 block';

export default function TenantSettings() {
  const [tenants, setTenants] = useState([]);
  const [selectedTenant, setSelectedTenant] = useState(null);
  const [members, setMembers] = useState([]);
  const [usage, setUsage] = useState(null);
  const [ssoConfig, setSsoConfig] = useState(null);
  const [showCreateTenant, setShowCreateTenant] = useState(false);
  const [showSSOForm, setShowSSOForm] = useState(false);
  const [tab, setTab] = useState('info');

  const token = localStorage.getItem('token');
  const headers = { Authorization: `Bearer ${token}` };

  // Forms
  const [newTenant, setNewTenant] = useState({ name: '', slug: '', domain: '', plan: 'free', max_users: 10, max_documents: 1000 });
  const [ssoForm, setSsoForm] = useState({ provider: 'azure_ad', client_id: '', client_secret: '', metadata_url: '', scopes: 'openid email profile' });

  useEffect(() => { fetchTenants(); }, []);

  const fetchTenants = async () => {
    try {
      const res = await axios.get(`${API}/tenants`, { headers });
      setTenants(res.data || []);
      if (res.data?.length > 0 && !selectedTenant) {
        selectTenant(res.data[0]);
      }
    } catch (e) { console.error(e); }
  };

  const selectTenant = async (tenant) => {
    setSelectedTenant(tenant);
    try {
      const [membersRes, usageRes, ssoRes] = await Promise.all([
        axios.get(`${API}/tenants/${tenant.slug}/members`, { headers }).catch(() => ({ data: [] })),
        axios.get(`${API}/tenants/${tenant.slug}/usage`, { headers }).catch(() => ({ data: null })),
        axios.get(`${API}/auth/sso/${tenant.slug}/config`, { headers }).catch(() => ({ data: { configured: false } })),
      ]);
      setMembers(membersRes.data || []);
      setUsage(usageRes.data);
      setSsoConfig(ssoRes.data);
    } catch (e) { console.error(e); }
  };

  const handleCreateTenant = async () => {
    try {
      await axios.post(`${API}/tenants`, newTenant, { headers });
      setShowCreateTenant(false);
      setNewTenant({ name: '', slug: '', domain: '', plan: 'free', max_users: 10, max_documents: 1000 });
      fetchTenants();
    } catch (e) { alert(e.response?.data?.detail || 'Failed'); }
  };

  const handleConfigureSSO = async () => {
    if (!selectedTenant) return;
    try {
      await axios.post(`${API}/auth/sso/${selectedTenant.slug}/configure`, ssoForm, { headers });
      setShowSSOForm(false);
      selectTenant(selectedTenant);
    } catch (e) { alert(e.response?.data?.detail || 'SSO configuration failed'); }
  };

  const handleRemoveSSO = async () => {
    if (!selectedTenant || !confirm('Remove SSO configuration?')) return;
    try {
      await axios.delete(`${API}/auth/sso/${selectedTenant.slug}/config`, { headers });
      selectTenant(selectedTenant);
    } catch (e) { alert('Failed to remove SSO'); }
  };

  return (
    <Layout>
      <div className='max-w-6xl mx-auto px-6 py-8'>
        <div className='flex items-center justify-between mb-8'>
          <div>
            <h1 className='text-2xl font-bold text-app-text'>Tenant Settings</h1>
            <p className='text-sm text-app-muted mt-1'>Multi-tenant workspace configuration & SSO</p>
          </div>
          <button
            onClick={() => setShowCreateTenant(true)}
            className='text-sm bg-blue-600 text-white px-5 py-2.5 rounded-xl font-bold hover:bg-blue-700 transition-all shadow-lg shadow-blue-600/20'
          >
            + New Tenant
          </button>
        </div>

        <div className='grid grid-cols-1 lg:grid-cols-[250px_1fr] gap-5'>
          {/* Tenant List */}
          <div className='bg-app-card border border-app-border rounded-2xl p-3 h-fit'>
            <p className='text-[10px] font-bold text-app-muted uppercase tracking-widest px-2 mb-2'>Organizations</p>
            {tenants.map((t) => (
              <div
                key={t.id}
                onClick={() => selectTenant(t)}
                className={`px-3 py-2.5 rounded-xl cursor-pointer mb-1 border transition-all ${
                  selectedTenant?.id === t.id ? 'bg-app-input border-app-border' : 'border-transparent hover:bg-app-input/60'
                }`}
              >
                <div className='text-sm font-bold text-app-text'>{t.name}</div>
                <div className='text-xs text-app-muted flex items-center gap-1.5 mt-0.5'>
                  {t.slug}
                  <span className={`text-[9px] px-1.5 py-0.5 rounded-full font-bold uppercase ${PLAN_STYLES[t.plan] || PLAN_STYLES.free}`}>{t.plan}</span>
                </div>
              </div>
            ))}
            {tenants.length === 0 && <p className='text-xs text-app-muted text-center py-4'>No tenants yet</p>}
          </div>

          {/* Tenant Detail */}
          {selectedTenant ? (
            <div>
              {/* Tabs */}
              <div className='flex gap-2 mb-4'>
                {TABS.map((t) => (
                  <button
                    key={t}
                    onClick={() => setTab(t)}
                    className={`text-xs px-4 py-1.5 rounded-lg font-bold capitalize transition-all ${
                      tab === t ? 'bg-blue-600 text-white shadow-md shadow-blue-600/20' : 'bg-app-input text-app-muted hover:text-app-text'
                    }`}
                  >
                    {t}
                  </button>
                ))}
              </div>

              {/* Info Tab */}
              {tab === 'info' && (
                <div className='bg-app-card border border-app-border rounded-2xl p-6'>
                  <div className='grid grid-cols-1 sm:grid-cols-2 gap-5'>
                    <Field label='Name'>{selectedTenant.name}</Field>
                    <Field label='Slug'>{selectedTenant.slug}</Field>
                    <Field label='Domain'>{selectedTenant.domain || '—'}</Field>
                    <Field label='Plan'>
                      <span className={`text-[10px] px-2.5 py-1 rounded-full font-bold uppercase ${PLAN_STYLES[selectedTenant.plan] || PLAN_STYLES.free}`}>
                        {selectedTenant.plan?.toUpperCase()}
                      </span>
                    </Field>
                    <Field label='Status'>
                      <span className={`text-sm font-bold flex items-center gap-1.5 ${selectedTenant.is_active ? 'text-green-500' : 'text-red-500'}`}>
                        <span className={`w-1.5 h-1.5 rounded-full ${selectedTenant.is_active ? 'bg-green-500' : 'bg-red-500'}`} />
                        {selectedTenant.is_active ? 'Active' : 'Inactive'}
                      </span>
                    </Field>
                    <Field label='Created'>{selectedTenant.created_at ? new Date(selectedTenant.created_at).toLocaleDateString() : '—'}</Field>
                  </div>
                </div>
              )}

              {/* SSO Tab */}
              {tab === 'sso' && (
                <div className='bg-app-card border border-app-border rounded-2xl p-6'>
                  <h3 className='text-sm font-bold text-app-text uppercase tracking-widest mb-4'>Single Sign-On (SSO)</h3>
                  {ssoConfig?.configured ? (
                    <div>
                      <div className='grid grid-cols-2 gap-3 mb-4'>
                        <div className='bg-app-input rounded-xl p-3'>
                          <div className='text-[10px] text-app-muted uppercase font-bold tracking-wide'>Provider</div>
                          <div className='text-sm font-bold text-app-text mt-0.5'>{ssoConfig.provider?.replace('_', ' ').toUpperCase()}</div>
                        </div>
                        <div className='bg-app-input rounded-xl p-3'>
                          <div className='text-[10px] text-app-muted uppercase font-bold tracking-wide'>Status</div>
                          <div className='text-sm font-bold text-green-500 mt-0.5 flex items-center gap-1.5'>
                            <span className='w-1.5 h-1.5 rounded-full bg-green-500' /> Configured
                          </div>
                        </div>
                      </div>
                      <p className='text-xs text-app-muted'>Client ID: {ssoConfig.client_id}</p>
                      <p className='text-xs text-app-muted'>Scopes: {ssoConfig.scopes}</p>
                      <div className='flex gap-3 mt-5'>
                        <button onClick={() => setShowSSOForm(true)} className='text-xs font-bold px-4 py-2 rounded-xl border border-app-border bg-app-input text-app-muted hover:text-app-text transition-all'>Reconfigure</button>
                        <button onClick={handleRemoveSSO} className='text-xs font-bold px-4 py-2 rounded-xl border border-red-500/30 text-red-500 hover:bg-red-500/10 transition-all'>Remove SSO</button>
                      </div>
                    </div>
                  ) : (
                    <div className='text-center py-8'>
                      <p className='text-sm text-app-muted mb-4'>SSO is not configured for this tenant</p>
                      <button onClick={() => setShowSSOForm(true)} className='text-sm font-bold px-5 py-2.5 rounded-xl bg-blue-600 text-white hover:bg-blue-700 transition-all shadow-lg shadow-blue-600/20'>Configure SSO</button>
                    </div>
                  )}
                </div>
              )}

              {/* Members Tab */}
              {tab === 'members' && (
                <div className='bg-app-card border border-app-border rounded-2xl p-6'>
                  <h3 className='text-sm font-bold text-app-text uppercase tracking-widest mb-4'>Members ({members.length})</h3>
                  <div className='divide-y divide-app-border/50'>
                    {members.map((m) => (
                      <div key={m.id} className='flex items-center justify-between py-2.5'>
                        <span className='text-sm text-app-text'>{m.email}</span>
                        <span className='text-[10px] px-2 py-0.5 rounded-full bg-app-input text-app-muted font-bold uppercase'>{m.role}</span>
                      </div>
                    ))}
                  </div>
                  {members.length === 0 && <p className='text-sm text-app-muted'>No members</p>}
                </div>
              )}

              {/* Usage Tab */}
              {tab === 'usage' && usage && (
                <div className='bg-app-card border border-app-border rounded-2xl p-6'>
                  <h3 className='text-sm font-bold text-app-text uppercase tracking-widest mb-4'>Usage</h3>
                  <div className='grid grid-cols-1 sm:grid-cols-3 gap-4'>
                    {[
                      { label: 'Users', current: usage.current_users, max: usage.max_users, bar: 'bg-blue-500', text: 'text-blue-500' },
                      { label: 'Documents', current: usage.current_documents, max: usage.max_documents, bar: 'bg-green-500', text: 'text-green-500' },
                      { label: 'Queries Today', current: usage.queries_today, max: usage.max_queries_per_day, bar: 'bg-amber-500', text: 'text-amber-500' },
                    ].map((item) => (
                      <div key={item.label} className='bg-app-input rounded-xl p-4'>
                        <div className='text-[10px] text-app-muted uppercase font-bold tracking-wide mb-2'>{item.label}</div>
                        <div className={`text-lg font-bold ${item.text}`}>{item.current} <span className='text-xs text-app-muted font-normal'>/ {item.max}</span></div>
                        <div className='mt-2 bg-app-border/50 rounded-full h-1.5 overflow-hidden'>
                          <div className={`h-full rounded-full ${item.bar}`} style={{ width: `${Math.min((item.current / item.max) * 100, 100)}%` }} />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
          ) : (
            <div className='flex items-center justify-center text-sm text-app-muted py-16'>
              Select a tenant or create a new one
            </div>
          )}
        </div>

        {/* Create Tenant Modal */}
        {showCreateTenant && (
          <div className='fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4'>
            <div className='bg-app-card border border-app-border rounded-2xl p-6 w-full max-w-md shadow-xl'>
              <h3 className='text-sm font-bold text-app-text uppercase tracking-widest mb-4'>Create New Tenant</h3>
              <div className='flex flex-col gap-3'>
                <div>
                  <label className={labelClass}>Organization Name</label>
                  <input value={newTenant.name} onChange={(e) => setNewTenant({ ...newTenant, name: e.target.value })} className={inputClass} />
                </div>
                <div>
                  <label className={labelClass}>Slug (lowercase, hyphens)</label>
                  <input value={newTenant.slug} onChange={(e) => setNewTenant({ ...newTenant, slug: e.target.value.toLowerCase().replace(/[^a-z0-9-]/g, '') })} className={inputClass} />
                </div>
                <div>
                  <label className={labelClass}>Domain (optional)</label>
                  <input value={newTenant.domain} onChange={(e) => setNewTenant({ ...newTenant, domain: e.target.value })} className={inputClass} />
                </div>
                <div>
                  <label className={labelClass}>Plan</label>
                  <select value={newTenant.plan} onChange={(e) => setNewTenant({ ...newTenant, plan: e.target.value })} className={inputClass}>
                    <option value='free'>Free</option>
                    <option value='pro'>Pro</option>
                    <option value='enterprise'>Enterprise</option>
                  </select>
                </div>
              </div>
              <div className='flex gap-3 mt-6 justify-end'>
                <button onClick={() => setShowCreateTenant(false)} className='text-sm font-bold px-4 py-2 rounded-xl border border-app-border text-app-muted hover:text-app-text transition-all'>Cancel</button>
                <button onClick={handleCreateTenant} className='text-sm font-bold px-5 py-2 rounded-xl bg-blue-600 text-white hover:bg-blue-700 transition-all'>Create</button>
              </div>
            </div>
          </div>
        )}

        {/* SSO Config Modal */}
        {showSSOForm && (
          <div className='fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4'>
            <div className='bg-app-card border border-app-border rounded-2xl p-6 w-full max-w-md shadow-xl'>
              <h3 className='text-sm font-bold text-app-text uppercase tracking-widest mb-4'>Configure SSO</h3>
              <div className='flex flex-col gap-3'>
                <div>
                  <label className={labelClass}>Provider</label>
                  <select value={ssoForm.provider} onChange={(e) => setSsoForm({ ...ssoForm, provider: e.target.value })} className={inputClass}>
                    <option value='azure_ad'>Azure AD</option>
                    <option value='okta'>Okta</option>
                    <option value='google'>Google Workspace</option>
                    <option value='keycloak'>Keycloak</option>
                    <option value='custom'>Custom OIDC</option>
                  </select>
                </div>
                <div>
                  <label className={labelClass}>Client ID</label>
                  <input value={ssoForm.client_id} onChange={(e) => setSsoForm({ ...ssoForm, client_id: e.target.value })} className={inputClass} />
                </div>
                <div>
                  <label className={labelClass}>Client Secret</label>
                  <input type='password' value={ssoForm.client_secret} onChange={(e) => setSsoForm({ ...ssoForm, client_secret: e.target.value })} className={inputClass} />
                </div>
                <div>
                  <label className={labelClass}>Metadata / Discovery URL</label>
                  <input value={ssoForm.metadata_url} onChange={(e) => setSsoForm({ ...ssoForm, metadata_url: e.target.value })} className={inputClass} />
                </div>
                <div>
                  <label className={labelClass}>Scopes</label>
                  <input value={ssoForm.scopes} onChange={(e) => setSsoForm({ ...ssoForm, scopes: e.target.value })} className={inputClass} />
                </div>
              </div>
              <div className='flex gap-3 mt-6 justify-end'>
                <button onClick={() => setShowSSOForm(false)} className='text-sm font-bold px-4 py-2 rounded-xl border border-app-border text-app-muted hover:text-app-text transition-all'>Cancel</button>
                <button onClick={handleConfigureSSO} className='text-sm font-bold px-5 py-2 rounded-xl bg-blue-600 text-white hover:bg-blue-700 transition-all'>Save Configuration</button>
              </div>
            </div>
          </div>
        )}
      </div>
    </Layout>
  );
}

function Field({ label, children }) {
  return (
    <div>
      <label className={labelClass}>{label}</label>
      <div className='text-sm text-app-text mt-1'>{children}</div>
    </div>
  );
}
