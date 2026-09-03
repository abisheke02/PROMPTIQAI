import { useState, useEffect } from 'react';
import axios from 'axios';
import Layout from '../components/Layout';

const API = 'http://localhost:8010';

export default function Identity() {
  const [users, setUsers] = useState([]);
  const [groups, setGroups] = useState([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState('');
  const [filterRole, setFilterRole] = useState('');
  const [filterStatus, setFilterStatus] = useState('');
  const [showCreateUser, setShowCreateUser] = useState(false);
  const [showCreateGroup, setShowCreateGroup] = useState(false);
  const [showActivity, setShowActivity] = useState(null);
  const [activityData, setActivityData] = useState(null);
  const [tab, setTab] = useState('users');
  const [importResult, setImportResult] = useState(null);

  const token = localStorage.getItem('token');
  const headers = { Authorization: `Bearer ${token}` };

  // New user form
  const [newUser, setNewUser] = useState({ email: '', name: '', role: 'analyst', department: '' });
  const [newGroup, setNewGroup] = useState({ name: '', permissions: { chat: true, upload: false, history: true } });

  useEffect(() => { fetchUsers(); fetchGroups(); }, [page, filterRole, filterStatus]);

  const fetchUsers = async () => {
    try {
      const params = { page, per_page: 15 };
      if (search) params.search = search;
      if (filterRole) params.role = filterRole;
      if (filterStatus) params.status = filterStatus;
      const res = await axios.get(`${API}/identity/users`, { headers, params });
      setUsers(res.data.users || []);
      setTotal(res.data.total || 0);
    } catch (e) { console.error('Failed to fetch users:', e); }
  };

  const fetchGroups = async () => {
    try {
      const res = await axios.get(`${API}/identity/groups`, { headers });
      setGroups(res.data || []);
    } catch (e) { console.error('Failed to fetch groups:', e); }
  };

  const handleCreateUser = async () => {
    try {
      await axios.post(`${API}/identity/users`, newUser, { headers });
      setShowCreateUser(false);
      setNewUser({ email: '', name: '', role: 'analyst', department: '' });
      fetchUsers();
    } catch (e) { alert(e.response?.data?.detail || 'Failed to create user'); }
  };

  const handleDeactivate = async (userId) => {
    if (!confirm('Deactivate this user?')) return;
    try {
      await axios.post(`${API}/identity/users/${userId}/deactivate`, {}, { headers });
      fetchUsers();
    } catch (e) { alert(e.response?.data?.detail || 'Failed'); }
  };

  const handleReactivate = async (userId) => {
    try {
      await axios.post(`${API}/identity/users/${userId}/reactivate`, {}, { headers });
      fetchUsers();
    } catch (e) { alert(e.response?.data?.detail || 'Failed'); }
  };

  const handleViewActivity = async (userId) => {
    try {
      const res = await axios.get(`${API}/identity/users/${userId}/activity`, { headers });
      setActivityData(res.data);
      setShowActivity(userId);
    } catch (e) { alert('Failed to load activity'); }
  };

  const handleBulkImport = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    const formData = new FormData();
    formData.append('file', file);
    try {
      const res = await axios.post(`${API}/identity/users/bulk-import`, formData, {
        headers: { ...headers, 'Content-Type': 'multipart/form-data' }
      });
      setImportResult(res.data);
      fetchUsers();
    } catch (e) { alert('Import failed'); }
  };

  const handleCreateGroup = async () => {
    try {
      await axios.post(`${API}/identity/groups`, newGroup, { headers });
      setShowCreateGroup(false);
      setNewGroup({ name: '', permissions: { chat: true, upload: false, history: true } });
      fetchGroups();
    } catch (e) { alert(e.response?.data?.detail || 'Failed'); }
  };

  const roleBadge = (role) => {
    const colors = { admin: '#ef4444', manager: '#f59e0b', analyst: '#6366f1', viewer: '#6b7280' };
    return (
      <span style={{ background: colors[role] || '#6b7280', color: '#fff', padding: '2px 8px', borderRadius: '12px', fontSize: '11px', fontWeight: 600 }}>
        {role}
      </span>
    );
  };

  const statusBadge = (status) => {
    const color = status === 'active' ? '#10b981' : '#ef4444';
    return (
      <span style={{ background: color + '20', color, padding: '2px 8px', borderRadius: '12px', fontSize: '11px', fontWeight: 600 }}>
        {status}
      </span>
    );
  };

  return (
    <Layout>
    <div style={{ padding: '24px', maxWidth: '1200px', margin: '0 auto' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '20px' }}>
        <div>
          <h1 style={{ fontSize: '22px', fontWeight: 700, margin: 0 }}>🔐 Identity Management</h1>
          <p style={{ color: '#9ca3af', fontSize: '13px', margin: '4px 0 0' }}>Manage users, groups, and permissions</p>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ display: 'flex', gap: '8px', marginBottom: '20px' }}>
        <button onClick={() => setTab('users')} style={{ padding: '8px 16px', borderRadius: '8px', border: 'none', background: tab === 'users' ? '#6366f1' : '#1f2937', color: '#fff', cursor: 'pointer', fontWeight: 600 }}>
          Users ({total})
        </button>
        <button onClick={() => setTab('groups')} style={{ padding: '8px 16px', borderRadius: '8px', border: 'none', background: tab === 'groups' ? '#6366f1' : '#1f2937', color: '#fff', cursor: 'pointer', fontWeight: 600 }}>
          Groups ({groups.length})
        </button>
      </div>

      {tab === 'users' && (
        <>
          {/* Controls */}
          <div style={{ display: 'flex', gap: '10px', marginBottom: '16px', flexWrap: 'wrap' }}>
            <input
              type="text" placeholder="Search by email or name..." value={search}
              onChange={(e) => setSearch(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && fetchUsers()}
              style={{ flex: 1, minWidth: '200px', padding: '8px 12px', borderRadius: '8px', border: '1px solid #374151', background: '#111827', color: '#fff', fontSize: '13px' }}
            />
            <select value={filterRole} onChange={(e) => setFilterRole(e.target.value)} style={{ padding: '8px 12px', borderRadius: '8px', border: '1px solid #374151', background: '#111827', color: '#fff', fontSize: '13px' }}>
              <option value="">All Roles</option>
              <option value="admin">Admin</option>
              <option value="manager">Manager</option>
              <option value="analyst">Analyst</option>
            </select>
            <select value={filterStatus} onChange={(e) => setFilterStatus(e.target.value)} style={{ padding: '8px 12px', borderRadius: '8px', border: '1px solid #374151', background: '#111827', color: '#fff', fontSize: '13px' }}>
              <option value="">All Status</option>
              <option value="active">Active</option>
              <option value="inactive">Inactive</option>
            </select>
            <label style={{ padding: '8px 16px', borderRadius: '8px', background: '#1f2937', color: '#d1d5db', cursor: 'pointer', fontSize: '13px', border: '1px solid #374151' }}>
              📥 CSV Import
              <input type="file" accept=".csv" onChange={handleBulkImport} style={{ display: 'none' }} />
            </label>
            <button onClick={() => setShowCreateUser(true)} style={{ padding: '8px 16px', borderRadius: '8px', border: 'none', background: '#6366f1', color: '#fff', cursor: 'pointer', fontWeight: 600, fontSize: '13px' }}>
              + Create User
            </button>
          </div>

          {importResult && (
            <div style={{ background: '#064e3b', border: '1px solid #10b981', borderRadius: '8px', padding: '12px', marginBottom: '12px', fontSize: '12px', color: '#d1fae5' }}>
              Import complete: {importResult.imported} imported, {importResult.skipped} skipped, {importResult.errors?.length || 0} errors
              <button onClick={() => setImportResult(null)} style={{ marginLeft: '12px', background: 'none', border: 'none', color: '#6ee7b7', cursor: 'pointer' }}>✕</button>
            </div>
          )}

          {/* Users Table */}
          <div style={{ background: '#111827', borderRadius: '12px', border: '1px solid #1f2937', overflow: 'hidden' }}>
            <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
              <thead>
                <tr style={{ background: '#1f2937' }}>
                  <th style={{ padding: '12px', textAlign: 'left', color: '#9ca3af', fontWeight: 600 }}>Email</th>
                  <th style={{ padding: '12px', textAlign: 'left', color: '#9ca3af', fontWeight: 600 }}>Name</th>
                  <th style={{ padding: '12px', textAlign: 'left', color: '#9ca3af', fontWeight: 600 }}>Role</th>
                  <th style={{ padding: '12px', textAlign: 'left', color: '#9ca3af', fontWeight: 600 }}>Department</th>
                  <th style={{ padding: '12px', textAlign: 'left', color: '#9ca3af', fontWeight: 600 }}>Status</th>
                  <th style={{ padding: '12px', textAlign: 'right', color: '#9ca3af', fontWeight: 600 }}>Actions</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id} style={{ borderTop: '1px solid #1f2937' }}>
                    <td style={{ padding: '12px', color: '#e5e7eb' }}>{u.email}</td>
                    <td style={{ padding: '12px', color: '#d1d5db' }}>{u.display_name || '—'}</td>
                    <td style={{ padding: '12px' }}>{roleBadge(u.role)}</td>
                    <td style={{ padding: '12px', color: '#9ca3af' }}>{u.department || '—'}</td>
                    <td style={{ padding: '12px' }}>{statusBadge(u.status || 'active')}</td>
                    <td style={{ padding: '12px', textAlign: 'right' }}>
                      <button onClick={() => handleViewActivity(u.id)} style={{ background: 'none', border: 'none', color: '#6366f1', cursor: 'pointer', fontSize: '12px', marginRight: '8px' }}>Activity</button>
                      {(u.status || 'active') === 'active' ? (
                        <button onClick={() => handleDeactivate(u.id)} style={{ background: 'none', border: 'none', color: '#ef4444', cursor: 'pointer', fontSize: '12px' }}>Deactivate</button>
                      ) : (
                        <button onClick={() => handleReactivate(u.id)} style={{ background: 'none', border: 'none', color: '#10b981', cursor: 'pointer', fontSize: '12px' }}>Reactivate</button>
                      )}
                    </td>
                  </tr>
                ))}
                {users.length === 0 && (
                  <tr><td colSpan={6} style={{ padding: '24px', textAlign: 'center', color: '#6b7280' }}>No users found</td></tr>
                )}
              </tbody>
            </table>
          </div>

          {/* Pagination */}
          <div style={{ display: 'flex', justifyContent: 'center', gap: '8px', marginTop: '16px' }}>
            <button disabled={page <= 1} onClick={() => setPage(p => p - 1)} style={{ padding: '6px 12px', borderRadius: '6px', border: '1px solid #374151', background: '#1f2937', color: '#d1d5db', cursor: page <= 1 ? 'not-allowed' : 'pointer' }}>← Prev</button>
            <span style={{ padding: '6px 12px', color: '#9ca3af', fontSize: '13px' }}>Page {page}</span>
            <button disabled={users.length < 15} onClick={() => setPage(p => p + 1)} style={{ padding: '6px 12px', borderRadius: '6px', border: '1px solid #374151', background: '#1f2937', color: '#d1d5db', cursor: users.length < 15 ? 'not-allowed' : 'pointer' }}>Next →</button>
          </div>
        </>
      )}

      {tab === 'groups' && (
        <>
          <div style={{ marginBottom: '16px' }}>
            <button onClick={() => setShowCreateGroup(true)} style={{ padding: '8px 16px', borderRadius: '8px', border: 'none', background: '#6366f1', color: '#fff', cursor: 'pointer', fontWeight: 600, fontSize: '13px' }}>
              + Create Group
            </button>
          </div>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: '12px' }}>
            {groups.map((g) => (
              <div key={g.id} style={{ background: '#111827', borderRadius: '12px', border: '1px solid #1f2937', padding: '16px' }}>
                <h3 style={{ margin: '0 0 8px', fontSize: '15px', color: '#e5e7eb' }}>{g.name}</h3>
                <p style={{ margin: '0 0 8px', fontSize: '12px', color: '#9ca3af' }}>{g.member_count || 0} members</p>
                <div style={{ display: 'flex', flexWrap: 'wrap', gap: '4px' }}>
                  {Object.entries(g.permissions || {}).map(([perm, enabled]) => (
                    <span key={perm} style={{ padding: '2px 6px', borderRadius: '4px', fontSize: '10px', background: enabled ? '#064e3b' : '#1f2937', color: enabled ? '#6ee7b7' : '#6b7280' }}>
                      {perm}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </>
      )}

      {/* Create User Modal */}
      {showCreateUser && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 }}>
          <div style={{ background: '#1f2937', borderRadius: '16px', padding: '24px', width: '400px', border: '1px solid #374151' }}>
            <h3 style={{ margin: '0 0 16px', color: '#e5e7eb' }}>Create New User</h3>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '12px' }}>
              <input placeholder="Email *" value={newUser.email} onChange={(e) => setNewUser({ ...newUser, email: e.target.value })} style={{ padding: '10px', borderRadius: '8px', border: '1px solid #374151', background: '#111827', color: '#fff' }} />
              <input placeholder="Display Name" value={newUser.name} onChange={(e) => setNewUser({ ...newUser, name: e.target.value })} style={{ padding: '10px', borderRadius: '8px', border: '1px solid #374151', background: '#111827', color: '#fff' }} />
              <select value={newUser.role} onChange={(e) => setNewUser({ ...newUser, role: e.target.value })} style={{ padding: '10px', borderRadius: '8px', border: '1px solid #374151', background: '#111827', color: '#fff' }}>
                <option value="analyst">Analyst</option>
                <option value="manager">Manager</option>
                <option value="admin">Admin</option>
              </select>
              <input placeholder="Department" value={newUser.department} onChange={(e) => setNewUser({ ...newUser, department: e.target.value })} style={{ padding: '10px', borderRadius: '8px', border: '1px solid #374151', background: '#111827', color: '#fff' }} />
            </div>
            <div style={{ display: 'flex', gap: '10px', marginTop: '16px', justifyContent: 'flex-end' }}>
              <button onClick={() => setShowCreateUser(false)} style={{ padding: '8px 16px', borderRadius: '8px', border: '1px solid #374151', background: 'transparent', color: '#d1d5db', cursor: 'pointer' }}>Cancel</button>
              <button onClick={handleCreateUser} style={{ padding: '8px 16px', borderRadius: '8px', border: 'none', background: '#6366f1', color: '#fff', cursor: 'pointer', fontWeight: 600 }}>Create</button>
            </div>
          </div>
        </div>
      )}

      {/* Create Group Modal */}
      {showCreateGroup && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 }}>
          <div style={{ background: '#1f2937', borderRadius: '16px', padding: '24px', width: '400px', border: '1px solid #374151' }}>
            <h3 style={{ margin: '0 0 16px', color: '#e5e7eb' }}>Create New Group</h3>
            <input placeholder="Group Name *" value={newGroup.name} onChange={(e) => setNewGroup({ ...newGroup, name: e.target.value })} style={{ width: '100%', padding: '10px', borderRadius: '8px', border: '1px solid #374151', background: '#111827', color: '#fff', marginBottom: '12px', boxSizing: 'border-box' }} />
            <p style={{ color: '#9ca3af', fontSize: '12px', margin: '0 0 8px' }}>Permissions:</p>
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '8px' }}>
              {['chat', 'upload', 'history', 'agents', 'workflows', 'settings'].map((p) => (
                <label key={p} style={{ display: 'flex', alignItems: 'center', gap: '4px', color: '#d1d5db', fontSize: '12px' }}>
                  <input type="checkbox" checked={newGroup.permissions[p] || false} onChange={(e) => setNewGroup({ ...newGroup, permissions: { ...newGroup.permissions, [p]: e.target.checked } })} />
                  {p}
                </label>
              ))}
            </div>
            <div style={{ display: 'flex', gap: '10px', marginTop: '16px', justifyContent: 'flex-end' }}>
              <button onClick={() => setShowCreateGroup(false)} style={{ padding: '8px 16px', borderRadius: '8px', border: '1px solid #374151', background: 'transparent', color: '#d1d5db', cursor: 'pointer' }}>Cancel</button>
              <button onClick={handleCreateGroup} style={{ padding: '8px 16px', borderRadius: '8px', border: 'none', background: '#6366f1', color: '#fff', cursor: 'pointer', fontWeight: 600 }}>Create</button>
            </div>
          </div>
        </div>
      )}

      {/* Activity Modal */}
      {showActivity && activityData && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.7)', display: 'flex', alignItems: 'center', justifyContent: 'center', zIndex: 1000 }}>
          <div style={{ background: '#1f2937', borderRadius: '16px', padding: '24px', width: '500px', border: '1px solid #374151', maxHeight: '80vh', overflow: 'auto' }}>
            <h3 style={{ margin: '0 0 16px', color: '#e5e7eb' }}>📊 User Activity — {activityData.email}</h3>
            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: '12px', marginBottom: '16px' }}>
              <div style={{ background: '#111827', borderRadius: '8px', padding: '12px', textAlign: 'center' }}>
                <div style={{ fontSize: '20px', fontWeight: 700, color: '#6366f1' }}>{activityData.total_queries}</div>
                <div style={{ fontSize: '11px', color: '#9ca3af' }}>Total Queries</div>
              </div>
              <div style={{ background: '#111827', borderRadius: '8px', padding: '12px', textAlign: 'center' }}>
                <div style={{ fontSize: '20px', fontWeight: 700, color: '#10b981' }}>{activityData.queries_this_week}</div>
                <div style={{ fontSize: '11px', color: '#9ca3af' }}>This Week</div>
              </div>
              <div style={{ background: '#111827', borderRadius: '8px', padding: '12px', textAlign: 'center' }}>
                <div style={{ fontSize: '14px', fontWeight: 600, color: '#f59e0b' }}>{activityData.last_active ? new Date(activityData.last_active).toLocaleDateString() : 'Never'}</div>
                <div style={{ fontSize: '11px', color: '#9ca3af' }}>Last Active</div>
              </div>
            </div>
            {activityData.recent_queries?.length > 0 && (
              <>
                <p style={{ color: '#9ca3af', fontSize: '12px', margin: '0 0 8px' }}>Recent Queries:</p>
                {activityData.recent_queries.map((q, i) => (
                  <div key={i} style={{ background: '#111827', borderRadius: '6px', padding: '8px 12px', marginBottom: '6px', fontSize: '12px', color: '#d1d5db' }}>
                    {q.question}
                  </div>
                ))}
              </>
            )}
            <button onClick={() => { setShowActivity(null); setActivityData(null); }} style={{ marginTop: '16px', padding: '8px 16px', borderRadius: '8px', border: 'none', background: '#374151', color: '#d1d5db', cursor: 'pointer', width: '100%' }}>Close</button>
          </div>
        </div>
      )}
    </div>
    </Layout>
  );
}
