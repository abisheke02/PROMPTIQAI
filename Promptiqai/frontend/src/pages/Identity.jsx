import { useState, useEffect } from 'react';
import axios from 'axios';
import Layout from '../components/Layout';

const API = 'http://localhost:8010';

const ROLE_STYLES = {
  admin:   'bg-purple-500/10 text-purple-500 border-purple-500/20',
  manager: 'bg-blue-500/10 text-blue-500 border-blue-500/20',
  analyst: 'bg-app-input text-app-muted border-app-border',
  viewer:  'bg-app-input text-app-muted border-app-border',
};

const STATUS_STYLES = {
  active:   'bg-green-500/10 text-green-500 border-green-500/20',
  inactive: 'bg-red-500/10 text-red-500 border-red-500/20',
};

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

  const inputClass = 'w-full bg-app-input border border-app-border rounded-xl px-4 py-2.5 text-sm text-app-text focus:outline-none focus:ring-4 focus:ring-blue-600/5 focus:border-blue-600/50';
  const labelClass = 'text-[10px] font-bold text-app-muted uppercase tracking-widest mb-1.5 block';

  return (
    <Layout>
      <div className='max-w-6xl mx-auto px-6 py-8'>
        <div className='flex items-center justify-between mb-8'>
          <div>
            <h1 className='text-2xl font-bold text-app-text'>Identity Management</h1>
            <p className='text-sm text-app-muted mt-1'>Manage users, groups, and permissions</p>
          </div>
        </div>

        {/* Tabs */}
        <div className='flex gap-2 mb-6'>
          <button
            onClick={() => setTab('users')}
            className={`text-sm px-5 py-2 rounded-xl font-bold transition-all ${tab === 'users' ? 'bg-blue-600 text-white shadow-lg shadow-blue-600/20' : 'bg-app-input text-app-muted hover:text-app-text'}`}
          >
            Users ({total})
          </button>
          <button
            onClick={() => setTab('groups')}
            className={`text-sm px-5 py-2 rounded-xl font-bold transition-all ${tab === 'groups' ? 'bg-blue-600 text-white shadow-lg shadow-blue-600/20' : 'bg-app-input text-app-muted hover:text-app-text'}`}
          >
            Groups ({groups.length})
          </button>
        </div>

        {tab === 'users' && (
          <>
            {/* Controls */}
            <div className='flex flex-wrap gap-3 mb-4'>
              <input
                type='text' placeholder='Search by email or name...' value={search}
                onChange={(e) => setSearch(e.target.value)}
                onKeyDown={(e) => e.key === 'Enter' && fetchUsers()}
                className={`flex-1 min-w-[200px] ${inputClass}`}
              />
              <select value={filterRole} onChange={(e) => setFilterRole(e.target.value)} className={`sm:w-40 ${inputClass}`}>
                <option value=''>All Roles</option>
                <option value='admin'>Admin</option>
                <option value='manager'>Manager</option>
                <option value='analyst'>Analyst</option>
              </select>
              <select value={filterStatus} onChange={(e) => setFilterStatus(e.target.value)} className={`sm:w-40 ${inputClass}`}>
                <option value=''>All Status</option>
                <option value='active'>Active</option>
                <option value='inactive'>Inactive</option>
              </select>
              <label className='px-5 py-2.5 rounded-xl bg-app-input border border-app-border text-app-muted hover:text-app-text text-sm font-bold cursor-pointer transition-all flex items-center'>
                CSV Import
                <input type='file' accept='.csv' onChange={handleBulkImport} className='hidden' />
              </label>
              <button
                onClick={() => setShowCreateUser(true)}
                className='text-sm bg-blue-600 text-white px-5 py-2.5 rounded-xl font-bold hover:bg-blue-700 transition-all shadow-lg shadow-blue-600/20'
              >
                + Create User
              </button>
            </div>

            {importResult && (
              <div className='mb-4 px-4 py-3 rounded-xl border border-green-500/20 bg-green-500/10 text-sm font-bold text-green-500 flex items-center justify-between'>
                <span>Import complete: {importResult.imported} imported, {importResult.skipped} skipped, {importResult.errors?.length || 0} errors</span>
                <button onClick={() => setImportResult(null)} className='text-green-500/70 hover:text-green-500'>✕</button>
              </div>
            )}

            {/* Users Table */}
            <div className='bg-app-card border border-app-border rounded-2xl overflow-hidden shadow-sm'>
              <table className='w-full text-sm'>
                <thead>
                  <tr className='bg-app-input border-b border-app-border'>
                    <th className='text-left px-6 py-4 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Email</th>
                    <th className='text-left px-6 py-4 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Name</th>
                    <th className='text-left px-6 py-4 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Role</th>
                    <th className='text-left px-6 py-4 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Department</th>
                    <th className='text-left px-6 py-4 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Status</th>
                    <th className='text-right px-6 py-4 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Actions</th>
                  </tr>
                </thead>
                <tbody className='divide-y divide-app-border/50'>
                  {users.map((u) => (
                    <tr key={u.id} className='hover:bg-app-input/50 transition-colors'>
                      <td className='px-6 py-4 text-app-text font-medium'>{u.email}</td>
                      <td className='px-6 py-4 text-app-muted'>{u.display_name || '—'}</td>
                      <td className='px-6 py-4'>
                        <span className={`text-[10px] px-2 py-0.5 rounded-full border font-bold capitalize ${ROLE_STYLES[u.role] || ROLE_STYLES.analyst}`}>
                          {u.role}
                        </span>
                      </td>
                      <td className='px-6 py-4 text-app-muted'>{u.department || '—'}</td>
                      <td className='px-6 py-4'>
                        <span className={`text-[10px] px-2 py-0.5 rounded-full border font-bold capitalize ${STATUS_STYLES[u.status || 'active']}`}>
                          {u.status || 'active'}
                        </span>
                      </td>
                      <td className='px-6 py-4 text-right whitespace-nowrap'>
                        <button onClick={() => handleViewActivity(u.id)} className='text-xs font-bold text-blue-500 hover:text-blue-600 mr-4'>Activity</button>
                        {(u.status || 'active') === 'active' ? (
                          <button onClick={() => handleDeactivate(u.id)} className='text-xs font-bold text-app-muted hover:text-red-500'>Deactivate</button>
                        ) : (
                          <button onClick={() => handleReactivate(u.id)} className='text-xs font-bold text-app-muted hover:text-green-500'>Reactivate</button>
                        )}
                      </td>
                    </tr>
                  ))}
                  {users.length === 0 && (
                    <tr><td colSpan={6} className='px-6 py-10 text-center text-app-muted'>No users found</td></tr>
                  )}
                </tbody>
              </table>
            </div>

            {/* Pagination */}
            <div className='flex items-center justify-center gap-3 mt-5'>
              <button
                disabled={page <= 1} onClick={() => setPage(p => p - 1)}
                className='text-xs font-bold px-4 py-2 rounded-xl border border-app-border bg-app-input text-app-muted hover:text-app-text disabled:opacity-40 disabled:cursor-not-allowed transition-all'
              >
                ← Prev
              </button>
              <span className='text-xs text-app-muted font-bold'>Page {page}</span>
              <button
                disabled={users.length < 15} onClick={() => setPage(p => p + 1)}
                className='text-xs font-bold px-4 py-2 rounded-xl border border-app-border bg-app-input text-app-muted hover:text-app-text disabled:opacity-40 disabled:cursor-not-allowed transition-all'
              >
                Next →
              </button>
            </div>
          </>
        )}

        {tab === 'groups' && (
          <>
            <div className='mb-5'>
              <button
                onClick={() => setShowCreateGroup(true)}
                className='text-sm bg-blue-600 text-white px-5 py-2.5 rounded-xl font-bold hover:bg-blue-700 transition-all shadow-lg shadow-blue-600/20'
              >
                + Create Group
              </button>
            </div>
            <div className='grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4'>
              {groups.map((g) => (
                <div key={g.id} className='bg-app-card border border-app-border rounded-2xl p-5'>
                  <h3 className='text-sm font-bold text-app-text mb-1'>{g.name}</h3>
                  <p className='text-xs text-app-muted mb-3'>{g.member_count || 0} members</p>
                  <div className='flex flex-wrap gap-1.5'>
                    {Object.entries(g.permissions || {}).map(([perm, enabled]) => (
                      <span
                        key={perm}
                        className={`text-[10px] px-2 py-0.5 rounded-full font-bold ${enabled ? 'bg-green-500/10 text-green-500' : 'bg-app-input text-app-muted'}`}
                      >
                        {perm}
                      </span>
                    ))}
                  </div>
                </div>
              ))}
              {groups.length === 0 && (
                <p className='text-sm text-app-muted col-span-full text-center py-10'>No groups yet</p>
              )}
            </div>
          </>
        )}

        {/* Create User Modal */}
        {showCreateUser && (
          <div className='fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4'>
            <div className='bg-app-card border border-app-border rounded-2xl p-6 w-full max-w-sm shadow-xl'>
              <h3 className='text-sm font-bold text-app-text uppercase tracking-widest mb-4'>Create New User</h3>
              <div className='flex flex-col gap-3'>
                <div>
                  <label className={labelClass}>Email</label>
                  <input placeholder='user@organisation.com' value={newUser.email} onChange={(e) => setNewUser({ ...newUser, email: e.target.value })} className={inputClass} />
                </div>
                <div>
                  <label className={labelClass}>Display Name</label>
                  <input placeholder='Jane Doe' value={newUser.name} onChange={(e) => setNewUser({ ...newUser, name: e.target.value })} className={inputClass} />
                </div>
                <div>
                  <label className={labelClass}>Role</label>
                  <select value={newUser.role} onChange={(e) => setNewUser({ ...newUser, role: e.target.value })} className={inputClass}>
                    <option value='analyst'>Analyst</option>
                    <option value='manager'>Manager</option>
                    <option value='admin'>Admin</option>
                  </select>
                </div>
                <div>
                  <label className={labelClass}>Department</label>
                  <input placeholder='Risk & Compliance' value={newUser.department} onChange={(e) => setNewUser({ ...newUser, department: e.target.value })} className={inputClass} />
                </div>
              </div>
              <div className='flex gap-3 mt-6 justify-end'>
                <button onClick={() => setShowCreateUser(false)} className='text-sm font-bold px-4 py-2 rounded-xl border border-app-border text-app-muted hover:text-app-text transition-all'>Cancel</button>
                <button onClick={handleCreateUser} className='text-sm font-bold px-5 py-2 rounded-xl bg-blue-600 text-white hover:bg-blue-700 transition-all'>Create</button>
              </div>
            </div>
          </div>
        )}

        {/* Create Group Modal */}
        {showCreateGroup && (
          <div className='fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4'>
            <div className='bg-app-card border border-app-border rounded-2xl p-6 w-full max-w-sm shadow-xl'>
              <h3 className='text-sm font-bold text-app-text uppercase tracking-widest mb-4'>Create New Group</h3>
              <label className={labelClass}>Group Name</label>
              <input placeholder='Compliance Reviewers' value={newGroup.name} onChange={(e) => setNewGroup({ ...newGroup, name: e.target.value })} className={`${inputClass} mb-4`} />
              <p className={labelClass}>Permissions</p>
              <div className='flex flex-wrap gap-3'>
                {['chat', 'upload', 'history', 'agents', 'workflows', 'settings'].map((p) => (
                  <label key={p} className='flex items-center gap-1.5 text-xs text-app-muted capitalize'>
                    <input type='checkbox' checked={newGroup.permissions[p] || false} onChange={(e) => setNewGroup({ ...newGroup, permissions: { ...newGroup.permissions, [p]: e.target.checked } })} />
                    {p}
                  </label>
                ))}
              </div>
              <div className='flex gap-3 mt-6 justify-end'>
                <button onClick={() => setShowCreateGroup(false)} className='text-sm font-bold px-4 py-2 rounded-xl border border-app-border text-app-muted hover:text-app-text transition-all'>Cancel</button>
                <button onClick={handleCreateGroup} className='text-sm font-bold px-5 py-2 rounded-xl bg-blue-600 text-white hover:bg-blue-700 transition-all'>Create</button>
              </div>
            </div>
          </div>
        )}

        {/* Activity Modal */}
        {showActivity && activityData && (
          <div className='fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4'>
            <div className='bg-app-card border border-app-border rounded-2xl p-6 w-full max-w-md max-h-[80vh] overflow-y-auto shadow-xl'>
              <h3 className='text-sm font-bold text-app-text uppercase tracking-widest mb-4'>User Activity — {activityData.email}</h3>
              <div className='grid grid-cols-3 gap-3 mb-5'>
                <div className='bg-app-input rounded-xl p-3 text-center'>
                  <div className='text-xl font-bold text-blue-500'>{activityData.total_queries}</div>
                  <div className='text-[10px] text-app-muted font-bold uppercase tracking-wide mt-1'>Total Queries</div>
                </div>
                <div className='bg-app-input rounded-xl p-3 text-center'>
                  <div className='text-xl font-bold text-green-500'>{activityData.queries_this_week}</div>
                  <div className='text-[10px] text-app-muted font-bold uppercase tracking-wide mt-1'>This Week</div>
                </div>
                <div className='bg-app-input rounded-xl p-3 text-center'>
                  <div className='text-sm font-bold text-amber-500'>{activityData.last_active ? new Date(activityData.last_active).toLocaleDateString() : 'Never'}</div>
                  <div className='text-[10px] text-app-muted font-bold uppercase tracking-wide mt-1'>Last Active</div>
                </div>
              </div>
              {activityData.recent_queries?.length > 0 && (
                <>
                  <p className={labelClass}>Recent Queries</p>
                  <div className='flex flex-col gap-2'>
                    {activityData.recent_queries.map((q, i) => (
                      <div key={i} className='bg-app-input rounded-lg px-3 py-2 text-xs text-app-text'>{q.question}</div>
                    ))}
                  </div>
                </>
              )}
              <button
                onClick={() => { setShowActivity(null); setActivityData(null); }}
                className='mt-5 w-full text-sm font-bold px-4 py-2.5 rounded-xl bg-app-input text-app-muted hover:text-app-text transition-all'
              >
                Close
              </button>
            </div>
          </div>
        )}
      </div>
    </Layout>
  );
}
