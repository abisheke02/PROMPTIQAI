import { useState, useEffect } from 'react';
import axios from 'axios';
import Layout from '../components/Layout';

const API = 'http://localhost:8010';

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
      const res = await axios.post(`${API}/tenants`, newTenant, { headers });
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

  const planColors = { free: '#6b7280', pro: '#6366f1', enterprise: '#f59e0b' };

  return (
    <Layout>
    <div style={{ padding: '24px', maxWidth: '1200px', margin: '0 auto' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
        <div>
          <h1 style={{ fontSize: '22px', fontWeight: 700, margin: 0 }}>🏢 Tenant Settings</h1>
          <p style={{ color: '#9ca3af', fontSize: '13px', margin: '4px 0 0' }}>Multi-tenant workspace configuration & SSO</p>
        </div>
        <button onClick={() => setShowCreateTenant(true)} style={{ padding: '8px 16px', borderRadius: '8px', border: 'none', background: '#6366f1', color: '#fff', cursor: 'pointer', fontWeight: 600, fontSize: '13px' }}>
          + New Tenant
        </button>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '250px 1fr', gap: '20px' }}>
        {/* Tenant List */}
        <div style={{ background: '#111827', borderRadius: '12px', border: '1px solid #1f2937', padding: '12px' }}>
          <p style={{ color: '#9ca3af', fontSize: '11px', fontWeight: 600, margin: '0 0 8px', textTransform: 'uppercase' }}>Organizations</p>
          {tenants.map((t) => (
            <div
              key={t.id}
              onClick={() => selectTenant(t)}
              style={{
                padding: '10px 12px', borderRadius: '8px', cursor: 'pointer', marginBottom: '4px',
                background: selectedTenant?.id === t.id ? '#1f2937' : 'transparent',
                border: selectedTenant?.id === t.id ? '1px solid #374151' : '1px solid transparent',
              }}
            >
              <div style={{ fontSize: '13px', fontWeight: 600, color: '#e5e7eb' }}>{t.name}</div>
              <div style={{ fontSize: '11px', color: '#6b7280' }}>{t.slug} • <span style={{ color: planColors[t.plan] }}>{t.plan}</span></div>
            </div>
          ))}
          {tenants.length === 0 && <p style={{ color: '#6b7280', fontSize: '12px', textAlign: 'center' }}>No tenants yet</p>}
        </div>

        {/* Tenant Detail */}
        {selectedTenant ? (
          <div>
            {/* Tabs */}
            <div style={{ display: 'flex', gap: '8px', marginBottom: '16px' }}>
              {['info', 'sso', 'members', 'usage'].map((t) => (
                <button key={t} onClick={() => setTab(t)} style={{ padding: '6px 14px', borderRadius: '6px', border: 'none', background: tab === t ? '#6366f1' : '#1f2937', color: '#fff', cursor: 'pointer', fontSize: '12px', fontWeight: 500, textTransform: 'capitalize' }}>
                  {t}
                </button>
              ))}
            </div>

            {/* Info Tab */}
            {tab === 'info' && (
              <div style={{ background: '#111827', borderRadius: '12px', border: '1px solid #1f2937', padding: '20px' }}>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                  <div>
                    <label style={{ fontSize: '11px', color: '#9ca3af', textTransform: 'uppercase', fontWeight: 600 }}>Name</label>
                    <p style={{ color: '#e5e7eb', fontSize: '15px', margin: '4px 0 0' }}>{selectedTenant.name}</p>
                  </div>
                  <div>
                    <label style={{ fontSize: '11px', color: '#9ca3af', textTransform: 'uppercase', fontWeight: 600 }}>Slug</label>
                    <p style={{ color: '#e5e7eb', fontSize: '15px', margin: '4px 0 0' }}>{selectedTenant.slug}</p>
                  </div>
                  <div>
                    <label style={{ fontSize: '11px', color: '#9ca3af', textTransform: 'uppercase', fontWeight: 600 }}>Domain</label>
                    <p style={{ color: '#e5e7eb', fontSize: '15px', margin: '4px 0 0' }}>{selectedTenant.domain || '—'}</p>
                  </div>
                  <div>
                    <label style={{ fontSize: '11px', color: '#9ca3af', textTransform: 'uppercase', fontWeight: 600 }}>Plan</label>
                    <p style={{ margin: '4px 0 0' }}>
                      <span style={{ background: planColors[selectedTenant.plan], color: '#fff', padding: '3px 10px', borderRadius: '12px', fontSize: '12px', fontWeight: 600 }}>
                        {selectedTenant.plan?.toUpperCase()}
                      </span>
                    </p>
                  </div>
                  <div>
                    <label style={{ fontSize: '11px', color: '#9ca3af', textTransform: 'uppercase', fontWeight: 600 }}>Status</label>
                    <p style={{ margin: '4px 0 0' }}>
                      <span style={{ color: selectedTenant.is_active ? '#10b981' : '#ef4444', fontWeight: 600, fontSize: '13px' }}>
                        {selectedTenant.is_active ? '● Active' : '● Inactive'}
                      </span>
                    </p>
                  </div>
                  <div>
                    <label style={{ fontSize: '11px', color: '#9ca3af', textTransform: 'uppercase', fontWeight: 600 }}>Created</label>
                    <p style={{ color: '#e5e7eb', fontSize: '13px', margin: '4px 0 0' }}>{selectedTenant.created_at ? new Date(selectedTenant.created_at).toLocaleDateString() : '—'}</p>
                  </div>
                </div>
              </div>
            )}

            {/* SSO Tab */}
            {tab === 'sso' && (
              <div style={{ background: '#111827', borderRadius: '12px', border: '1px solid #1f2937', padding: '20px' }}>
                <h3 style={{ margin: '0 0 16px', fontSize: '15px', color: '#e5e7eb' }}>🔑 Single Sign-On (SSO)</h3>
                {ssoConfig?.configured ? (
                  <div>
                    <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '12px', marginBottom: '16px' }}>
                      <div style={{ background: '#1f2937', borderRadius: '8px', padding: '12px' }}>
                        <div style={{ fontSize: '11px', color: '#9ca3af' }}>Provider</div>
                        <div style={{ fontSize: '14px', color: '#e5e7eb', fontWeight: 600 }}>{ssoConfig.provider?.replace('_', ' ').toUpperCase()}</div>
                      </div>
                      <div style={{ background: '#1f2937', borderRadius: '8px', padding: '12px' }}>
                        <div style={{ fontSize: '11px', color: '#9ca3af' }}>Status</div>
                        <div style={{ fontSize: '14px', color: '#10b981', fontWeight: 600 }}>● Configured</div>
                      </div>
                    </div>
                    <p style={{ fontSize: '12px', color: '#9ca3af' }}>Client ID: {ssoConfig.client_id}</p>
                    <p style={{ fontSize: '12px', color: '#9ca3af' }}>Scopes: {ssoConfig.scopes}</p>
                    <div style={{ marginTop: '16px', display: 'flex', gap: '8px' }}>
                      <button onClick={() => setShowSSOForm(true)} style={{ padding: '8px 14px', borderRadius: '6px', border: '1px solid #374151', background: '#1f2937', color: '#d1d5db', cursor: 'pointer', fontSize: '12px' }}>Reconfigure</button>
                      <button onClick={handleRemoveSSO} style={{ padding: '8px 14px', borderRadius: '6px', border: '1px solid #ef4444', background: 'transparent', color: '#ef4444', cursor: 'pointer', fontSize: '12px' }}>Remove SSO</button>
                    </div>
                  </div>
                ) : (
                  <div style={{ textAlign: 'center', padding: '24px' }}>
                    <p style={{ color: '#6b7280', marginBottom: '12px' }}>SSO is not configured for this tenant</p>
                    <button onClick={() => setShowSSOForm(true)} style={{ padding: '10px 20px', borderRadius: '8px', border: 'none', background: '#6366f1', color: '#fff', cursor: 'pointer', fontWeight: 600 }}>Configure SSO</button>
                  </div>
                )}
              </div>
            )}

            {/* Members Tab */}
            {tab === 'members' && (
              <div style={{ background: '#111827', borderRadius: '12px', border: '1px solid #1f2937', padding: '20px' }}>
                <h3 style={{ margin: '0 0 16px', fontSize: '15px', color: '#e5e7eb' }}>👥 Members ({members.length})</h3>
                {members.map((m) => (
                  <div key={m.id} style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', padding: '10px 0', borderBottom: '1px solid #1f2937' }}>
                    <div>
                      <span style={{ color: '#e5e7eb', fontSize: '13px' }}>{m.email}</span>
                    </div>
                    <span style={{ background: '#374151', color: '#d1d5db', padding: '2px 8px', borderRadius: '10px', fontSize: '11px' }}>{m.role}</span>
                  </div>
                ))}
                {members.length === 0 && <p style={{ color: '#6b7280', fontSize: '13px' }}>No members</p>}
              </div>
            )}

            {/* Usage Tab */}
            {tab === 'usage' && usage && (
              <div style={{ background: '#111827', borderRadius: '12px', border: '1px solid #1f2937', padding: '20px' }}>
                <h3 style={{ margin: '0 0 16px', fontSize: '15px', color: '#e5e7eb' }}>📊 Usage</h3>
                <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '12px' }}>
                  {[
                    { label: 'Users', current: usage.current_users, max: usage.max_users, color: '#6366f1' },
                    { label: 'Documents', current: usage.current_documents, max: usage.max_documents, color: '#10b981' },
                    { label: 'Queries Today', current: usage.queries_today, max: usage.max_queries_per_day, color: '#f59e0b' },
                  ].map((item) => (
                    <div key={item.label} style={{ background: '#1f2937', borderRadius: '8px', padding: '14px' }}>
                      <div style={{ fontSize: '11px', color: '#9ca3af', marginBottom: '8px' }}>{item.label}</div>
                      <div style={{ fontSize: '18px', fontWeight: 700, color: item.color }}>{item.current} <span style={{ fontSize: '12px', color: '#6b7280' }}>/ {item.max}</span></div>
                      <div style={{ marginTop: '8px', background: '#374151', borderRadius: '4px', height: '6px', overflow: 'hidden' }}>
                        <div style={{ width: `${Math.min((item.current / item.max) * 100, 100)}%`, height: '100%', background: item.color, borderRadius: '4px' }}></div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        ) : (
          <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#6b7280' }}>
            Select a tenant or create a new one
          </div>
        )}
      </div>

      {/* Create Tenant Modal */}
      {showCreateTenant && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 }}>
          <div style={{ background: '#1f2937', borderRadius: '16px', padding: '24px', width: '420px', border: '1px solid #374151' }}>
            <h3 style={{ margin: '0 0 16px', color: '#e5e7eb' }}>Create New Tenant</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <input placeholder="Organization Name *" value={newTenant.name} onChange={(e) => setNewTenant({ ...newTenant, name: e.target.value })} style={{ padding: '10px', borderRadius: '8px', border: '1px solid #374151', background: '#111827', color: '#fff' }} />
              <input placeholder="Slug (lowercase, hyphens) *" value={newTenant.slug} onChange={(e) => setNewTenant({ ...newTenant, slug: e.target.value.toLowerCase().replace(/[^a-z0-9-]/g, '') })} style={{ padding: '10px', borderRadius: '8px', border: '1px solid #374151', background: '#111827', color: '#fff' }} />
              <input placeholder="Domain (optional)" value={newTenant.domain} onChange={(e) => setNewTenant({ ...newTenant, domain: e.target.value })} style={{ padding: '10px', borderRadius: '8px', border: '1px solid #374151', background: '#111827', color: '#fff' }} />
              <select value={newTenant.plan} onChange={(e) => setNewTenant({ ...newTenant, plan: e.target.value })} style={{ padding: '10px', borderRadius: '8px', border: '1px solid #374151', background: '#111827', color: '#fff' }}>
                <option value="free">Free</option>
                <option value="pro">Pro</option>
                <option value="enterprise">Enterprise</option>
              </select>
            </div>
            <div style={{ display: 'flex', gap: '10px', marginTop: '16px', justifyContent: 'flex-end' }}>
              <button onClick={() => setShowCreateTenant(false)} style={{ padding: '8px 16px', borderRadius: '8px', border: '1px solid #374151', background: 'transparent', color: '#d1d5db', cursor: 'pointer' }}>Cancel</button>
              <button onClick={handleCreateTenant} style={{ padding: '8px 16px', borderRadius: '8px', border: 'none', background: '#6366f1', color: '#fff', cursor: 'pointer', fontWeight: 600 }}>Create</button>
            </div>
          </div>
        </div>
      )}

      {/* SSO Config Modal */}
      {showSSOForm && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 }}>
          <div style={{ background: '#1f2937', borderRadius: '16px', padding: '24px', width: '450px', border: '1px solid #374151' }}>
            <h3 style={{ margin: '0 0 16px', color: '#e5e7eb' }}>🔑 Configure SSO</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <select value={ssoForm.provider} onChange={(e) => setSsoForm({ ...ssoForm, provider: e.target.value })} style={{ padding: '10px', borderRadius: '8px', border: '1px solid #374151', background: '#111827', color: '#fff' }}>
                <option value="azure_ad">Azure AD</option>
                <option value="okta">Okta</option>
                <option value="google">Google Workspace</option>
                <option value="keycloak">Keycloak</option>
                <option value="custom">Custom OIDC</option>
              </select>
              <input placeholder="Client ID *" value={ssoForm.client_id} onChange={(e) => setSsoForm({ ...ssoForm, client_id: e.target.value })} style={{ padding: '10px', borderRadius: '8px', border: '1px solid #374151', background: '#111827', color: '#fff' }} />
              <input placeholder="Client Secret *" type="password" value={ssoForm.client_secret} onChange={(e) => setSsoForm({ ...ssoForm, client_secret: e.target.value })} style={{ padding: '10px', borderRadius: '8px', border: '1px solid #374151', background: '#111827', color: '#fff' }} />
              <input placeholder="Metadata URL / Discovery URL" value={ssoForm.metadata_url} onChange={(e) => setSsoForm({ ...ssoForm, metadata_url: e.target.value })} style={{ padding: '10px', borderRadius: '8px', border: '1px solid #374151', background: '#111827', color: '#fff' }} />
              <input placeholder="Scopes" value={ssoForm.scopes} onChange={(e) => setSsoForm({ ...ssoForm, scopes: e.target.value })} style={{ padding: '10px', borderRadius: '8px', border: '1px solid #374151', background: '#111827', color: '#fff' }} />
            </div>
            <div style={{ display: 'flex', gap: '10px', marginTop: '16px', justifyContent: 'flex-end' }}>
              <button onClick={() => setShowSSOForm(false)} style={{ padding: '8px 16px', borderRadius: '8px', border: '1px solid #374151', background: 'transparent', color: '#d1d5db', cursor: 'pointer' }}>Cancel</button>
              <button onClick={handleConfigureSSO} style={{ padding: '8px 16px', borderRadius: '8px', border: 'none', background: '#6366f1', color: '#fff', cursor: 'pointer', fontWeight: 600 }}>Save Configuration</button>
            </div>
          </div>
        </div>
      )}
    </div>
    </Layout>
  );
}
