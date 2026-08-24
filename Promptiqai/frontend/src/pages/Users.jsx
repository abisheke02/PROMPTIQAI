import { useState, useEffect } from 'react'
import Layout from '../components/Layout'

const ROLES = ['analyst', 'manager', 'admin']

const ROLE_STYLES = {
  admin:   'bg-purple-500/10 text-purple-500 border-purple-500/20',
  manager: 'bg-blue-500/10 text-blue-500 border-blue-500/20',
  analyst: 'bg-app-input text-app-muted border-app-border',
}

export default function Users() {
  const [users, setUsers]       = useState([])
  const [loading, setLoading]   = useState(true)
  const [showForm, setShowForm] = useState(false)
  const [form, setForm]         = useState({ email: '', password: '', role: 'analyst' })
  const [saving, setSaving]     = useState(false)
  const [msg, setMsg]           = useState(null)
  const myEmail = localStorage.getItem('email')

  const token = () => localStorage.getItem('token')

  const fetchUsers = () => {
    fetch('http://localhost:8010/users', {
      headers: { Authorization: `Bearer ${token()}` }
    })
      .then(r => r.json())
      .then(data => {
        if (Array.isArray(data)) {
          setUsers(data);
          setMsg(null);
        } else {
          setMsg({ ok: false, text: data.detail || 'Failed to load users' });
          setUsers([]);
        }
        setLoading(false);
      })
      .catch(() => {
        setMsg({ ok: false, text: 'Network error to backend' });
        setLoading(false);
      });
  }

  useEffect(() => { fetchUsers() }, [])

  const createUser = async () => {
    if (!form.email || !form.password) return
    setSaving(true)
    setMsg(null)
    const res = await fetch('http://localhost:8010/users', {
      method: 'POST',
      headers: { Authorization: `Bearer ${token()}`, 'Content-Type': 'application/json' },
      body: JSON.stringify(form),
    })
    if (res.ok) {
      setMsg({ ok: true, text: `User ${form.email} created` })
      setForm({ email: '', password: '', role: 'analyst' })
      setShowForm(false)
      fetchUsers()
    } else {
      const d = await res.json()
      setMsg({ ok: false, text: d.detail || 'Failed to create user' })
    }
    setSaving(false)
  }

  const deleteUser = async (id, email) => {
    if (!confirm(`Delete ${email}?`)) return
    await fetch(`http://localhost:8010/users/${id}`, {
      method: 'DELETE',
      headers: { Authorization: `Bearer ${token()}` },
    })
    setMsg({ ok: true, text: `${email} removed` })
    fetchUsers()
  }

  const changeRole = async (id, role) => {
    await fetch(`http://localhost:8010/users/${id}`, {
      method: 'PATCH',
      headers: { Authorization: `Bearer ${token()}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ role }),
    })
    fetchUsers()
  }

  return (
    <Layout title='User Management'>
      <div className='max-w-4xl mx-auto px-6 py-8'>
        <div className='flex items-center justify-between mb-8'>
          <div>
            <h1 className='text-2xl font-bold text-app-text'>User Management</h1>
            <p className='text-sm text-app-muted mt-1'>Add, remove and manage user access levels</p>
          </div>
          <button
            onClick={() => { setShowForm(!showForm); setMsg(null) }}
            className='text-sm bg-blue-600 text-white px-5 py-2.5 rounded-xl font-bold hover:bg-blue-700 transition-all shadow-lg shadow-blue-600/20'
          >
            {showForm ? '✕ Cancel' : '+ Add User'}
          </button>
        </div>

        {msg && (
          <div className={`mb-6 px-4 py-3 rounded-xl border text-sm font-bold ${msg.ok ? 'bg-green-500/10 border-green-500/20 text-green-500' : 'bg-red-500/10 border-red-500/20 text-red-500'}`}>
            {msg.text}
          </div>
        )}

        {/* Add user form */}
        {showForm && (
          <div className='bg-app-card border border-app-border rounded-2xl p-6 mb-6'>
            <p className='text-xs font-bold text-app-text uppercase tracking-widest mb-4'>New User</p>
            <div className='grid grid-cols-1 sm:grid-cols-3 gap-4 mb-4'>
              <div>
                <label className='text-[10px] font-bold text-app-muted uppercase tracking-widest mb-1.5 block'>Email</label>
                <input
                  value={form.email}
                  onChange={e => setForm(p => ({...p, email: e.target.value}))}
                  placeholder='user@organisation.com'
                  className='w-full bg-app-input border border-app-border rounded-xl px-4 py-2.5 text-sm text-app-text focus:outline-none focus:ring-4 focus:ring-blue-600/5 focus:border-blue-600/50'
                />
              </div>
              <div>
                <label className='text-[10px] font-bold text-app-muted uppercase tracking-widest mb-1.5 block'>Password</label>
                <input
                  type='password'
                  value={form.password}
                  onChange={e => setForm(p => ({...p, password: e.target.value}))}
                  placeholder='••••••••'
                  className='w-full bg-app-input border border-app-border rounded-xl px-4 py-2.5 text-sm text-app-text focus:outline-none focus:ring-4 focus:ring-blue-600/5 focus:border-blue-600/50'
                />
              </div>
              <div>
                <label className='text-[10px] font-bold text-app-muted uppercase tracking-widest mb-1.5 block'>Role</label>
                <select
                  value={form.role}
                  onChange={e => setForm(p => ({...p, role: e.target.value}))}
                  className='w-full bg-app-input border border-app-border rounded-xl px-4 py-2.5 text-sm text-app-text focus:outline-none focus:ring-4 focus:ring-blue-600/5 focus:border-blue-600/50'
                >
                  {ROLES.map(r => <option key={r} value={r} className='capitalize'>{r}</option>)}
                </select>
              </div>
            </div>
            <button
              onClick={createUser}
              disabled={saving || !form.email || !form.password}
              className='bg-blue-600 text-white px-6 py-2.5 rounded-xl text-sm font-bold hover:bg-blue-700 disabled:opacity-40 transition-all'
            >
              {saving ? 'Creating...' : 'Create User'}
            </button>
          </div>
        )}

        {/* Users table */}
        <div className='bg-app-card border border-app-border rounded-2xl overflow-hidden shadow-sm'>
          {loading ? (
            <div className='flex justify-center py-16'>
              <div className='flex gap-2'>
                {[0,1,2].map(i => <div key={i} className='w-2 h-2 bg-blue-600 rounded-full animate-bounce' style={{animationDelay:`${i*150}ms`}}/>)}
              </div>
            </div>
          ) : (
            <table className='w-full text-sm'>
              <thead>
                <tr className='bg-app-input border-b border-app-border'>
                  <th className='text-left px-6 py-4 text-[10px] font-bold text-app-muted uppercase tracking-widest'>User</th>
                  <th className='text-left px-6 py-4 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Role</th>
                  <th className='text-left px-6 py-4 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Joined</th>
                  <th className='text-right px-6 py-4 text-[10px] font-bold text-app-muted uppercase tracking-widest'>Actions</th>
                </tr>
              </thead>
              <tbody className='divide-y divide-app-border/50'>
                {users.map(u => (
                  <tr key={u.id} className='hover:bg-app-input/50 transition-colors'>
                    <td className='px-6 py-4'>
                      <div className='flex items-center gap-3'>
                        <div className='w-8 h-8 bg-blue-600/10 rounded-full flex items-center justify-center border border-blue-600/20'>
                          <span className='text-blue-600 text-xs font-bold'>{u.email[0]?.toUpperCase()}</span>
                        </div>
                        <div>
                          <p className='text-sm font-bold text-app-text'>{u.email}</p>
                          {u.email === myEmail && (
                            <span className='text-[9px] text-blue-500 font-bold uppercase'>You</span>
                          )}
                        </div>
                      </div>
                    </td>
                    <td className='px-6 py-4'>
                      <select
                        value={u.role}
                        onChange={e => changeRole(u.id, e.target.value)}
                        disabled={u.email === myEmail}
                        className={`text-[10px] px-2 py-0.5 rounded-full border font-bold capitalize cursor-pointer focus:outline-none ${ROLE_STYLES[u.role] || ROLE_STYLES.analyst}`}
                      >
                        {ROLES.map(r => <option key={r} value={r}>{r}</option>)}
                      </select>
                    </td>
                    <td className='px-6 py-4'>
                      <p className='text-xs text-app-muted'>
                        {u.created_at ? new Date(u.created_at).toLocaleDateString('en-IN', {day:'numeric',month:'short',year:'numeric'}) : '—'}
                      </p>
                    </td>
                    <td className='px-6 py-4 text-right'>
                      {u.email !== myEmail && (
                        <button
                          onClick={() => deleteUser(u.id, u.email)}
                          className='text-[10px] font-bold text-app-muted hover:text-red-500 border border-app-border hover:border-red-500/30 px-3 py-1.5 rounded-lg transition-all'
                        >
                          Remove
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>

        <p className='text-[10px] text-app-muted font-bold uppercase tracking-widest mt-4 text-center'>
          {users.length} users · Role changes take effect on next login
        </p>
      </div>
    </Layout>
  )
}
