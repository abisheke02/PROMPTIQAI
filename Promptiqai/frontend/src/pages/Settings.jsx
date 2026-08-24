import { useState, useEffect } from 'react'
import Layout from '../components/Layout'

const FIELD = ({ label, value, onChange, placeholder, type = 'text', hint }) => (
  <div>
    <label className='text-[10px] font-bold text-app-muted uppercase tracking-widest mb-1.5 block'>{label}</label>
    <input
      type={type}
      value={value}
      onChange={e => onChange(e.target.value)}
      placeholder={placeholder}
      className='w-full bg-app-input border border-app-border rounded-xl px-4 py-3 text-sm text-app-text focus:outline-none focus:ring-4 focus:ring-blue-600/5 focus:border-blue-600/50 transition-all'
    />
    {hint && <p className='text-[10px] text-app-muted mt-1'>{hint}</p>}
  </div>
)

export default function Settings() {
  const [brand, setBrand]     = useState({ company_name: '', logo_url: '', primary_color: '#2563eb', tagline: '' })
  const [db, setDb]           = useState({ databricks_host: '', databricks_token: '', databricks_warehouse: '', databricks_table: 'promptiq.documents' })
  const [loading, setLoading] = useState(true)
  const [saving, setSaving]   = useState(false)
  const [msg, setMsg]         = useState(null)

  const token = () => localStorage.getItem('token')

  useEffect(() => {
    fetch('http://localhost:8010/settings', {
      headers: { Authorization: `Bearer ${token()}` }
    })
      .then(r => r.json())
      .then(data => {
        setBrand({
          company_name:  data.company_name  || '',
          logo_url:      data.logo_url      || '',
          primary_color: data.primary_color || '#2563eb',
          tagline:       data.tagline       || '',
        })
        setDb({
          databricks_host:      data.databricks_host      || '',
          databricks_token:     data.databricks_token     || '',
          databricks_warehouse: data.databricks_warehouse || '',
          databricks_table:     data.databricks_table     || 'promptiq.documents',
        })
        setLoading(false)
      })
      .catch(() => setLoading(false))
  }, [])

  const save = async () => {
    setSaving(true)
    setMsg(null)
    const res = await fetch('http://localhost:8010/settings', {
      method: 'POST',
      headers: { Authorization: `Bearer ${token()}`, 'Content-Type': 'application/json' },
      body: JSON.stringify({ ...brand, ...db }),
    })
    if (res.ok) {
      setMsg({ ok: true, text: 'Settings saved. Sync Databricks on the Dashboard to apply new connection.' })
    } else {
      setMsg({ ok: false, text: 'Failed to save settings' })
    }
    setSaving(false)
  }

  if (loading) return (
    <Layout title='Settings'>
      <div className='flex justify-center py-32'>
        <div className='flex gap-2'>
          {[0,1,2].map(i => <div key={i} className='w-2.5 h-2.5 bg-blue-600 rounded-full animate-bounce' style={{animationDelay:`${i*150}ms`}}/>)}
        </div>
      </div>
    </Layout>
  )

  return (
    <Layout title='Settings'>
      <div className='max-w-3xl mx-auto px-6 py-8'>
        <div className='mb-8'>
          <h1 className='text-2xl font-bold text-app-text'>Platform Settings</h1>
          <p className='text-sm text-app-muted mt-1'>Configure branding and data source connections</p>
        </div>

        {msg && (
          <div className={`mb-6 px-4 py-3 rounded-xl border text-sm font-bold ${msg.ok ? 'bg-green-500/10 border-green-500/20 text-green-500' : 'bg-red-500/10 border-red-500/20 text-red-500'}`}>
            {msg.text}
          </div>
        )}

        {/* Branding */}
        <div className='bg-app-card border border-app-border rounded-2xl p-6 mb-6'>
          <div className='flex items-center gap-2 mb-5'>
            <span className='w-1.5 h-1.5 bg-blue-500 rounded-full'/>
            <h2 className='text-xs font-bold text-app-text uppercase tracking-widest'>Branding</h2>
          </div>
          <div className='grid grid-cols-1 sm:grid-cols-2 gap-4'>
            <FIELD label='Company Name' value={brand.company_name} onChange={v => setBrand(p => ({...p, company_name: v}))} placeholder='Acme Bank Ltd.' />
            <FIELD label='Tagline' value={brand.tagline} onChange={v => setBrand(p => ({...p, tagline: v}))} placeholder='Enterprise AI Platform' />
            <FIELD label='Logo URL' value={brand.logo_url} onChange={v => setBrand(p => ({...p, logo_url: v}))} placeholder='https://...' hint='Leave blank to use default PQ logo' />
            <div>
              <label className='text-[10px] font-bold text-app-muted uppercase tracking-widest mb-1.5 block'>Primary Color</label>
              <div className='flex items-center gap-3'>
                <input
                  type='color'
                  value={brand.primary_color}
                  onChange={e => setBrand(p => ({...p, primary_color: e.target.value}))}
                  className='w-10 h-10 rounded-lg border border-app-border cursor-pointer bg-app-input'
                />
                <input
                  type='text'
                  value={brand.primary_color}
                  onChange={e => setBrand(p => ({...p, primary_color: e.target.value}))}
                  className='flex-1 bg-app-input border border-app-border rounded-xl px-4 py-3 text-sm text-app-text focus:outline-none focus:ring-4 focus:ring-blue-600/5 focus:border-blue-600/50'
                />
              </div>
            </div>
          </div>

          {/* Live preview */}
          {brand.company_name && (
            <div className='mt-5 p-4 bg-app-input rounded-xl border border-app-border'>
              <p className='text-[10px] font-bold text-app-muted uppercase tracking-widest mb-3'>Preview</p>
              <div className='flex items-center gap-3'>
                {brand.logo_url ? (
                  <img src={brand.logo_url} alt='logo' className='w-8 h-8 rounded-lg object-cover' onError={e => e.target.style.display='none'} />
                ) : (
                  <div className='w-8 h-8 rounded-lg flex items-center justify-center text-white text-xs font-bold' style={{backgroundColor: brand.primary_color}}>
                    {brand.company_name.slice(0,2).toUpperCase()}
                  </div>
                )}
                <div>
                  <p className='text-sm font-bold text-app-text'>{brand.company_name}</p>
                  {brand.tagline && <p className='text-[10px] text-app-muted'>{brand.tagline}</p>}
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Databricks */}
        <div className='bg-app-card border border-app-border rounded-2xl p-6 mb-6'>
          <div className='flex items-center gap-2 mb-5'>
            <span className='w-1.5 h-1.5 bg-orange-500 rounded-full'/>
            <h2 className='text-xs font-bold text-app-text uppercase tracking-widest'>Databricks Connection</h2>
          </div>
          <div className='grid grid-cols-1 sm:grid-cols-2 gap-4'>
            <FIELD
              label='Workspace Host'
              value={db.databricks_host}
              onChange={v => setDb(p => ({...p, databricks_host: v}))}
              placeholder='https://dbc-xxxxx.cloud.databricks.com'
            />
            <FIELD
              label='Access Token'
              type='password'
              value={db.databricks_token}
              onChange={v => setDb(p => ({...p, databricks_token: v}))}
              placeholder='dapi••••••••••••'
              hint='Never shared outside this server'
            />
            <FIELD
              label='SQL Warehouse ID'
              value={db.databricks_warehouse}
              onChange={v => setDb(p => ({...p, databricks_warehouse: v}))}
              placeholder='Leave blank to auto-detect'
            />
            <FIELD
              label='Documents Table'
              value={db.databricks_table}
              onChange={v => setDb(p => ({...p, databricks_table: v}))}
              placeholder='catalog.schema.table'
              hint='Must have: id, content, department, doc_type columns'
            />
          </div>
          <div className='mt-4 bg-blue-500/5 border border-blue-500/20 rounded-xl px-4 py-3'>
            <p className='text-[11px] text-blue-500 font-bold'>After saving, click "Sync Databricks" on the Dashboard to pull and index documents.</p>
          </div>
        </div>

        <button
          onClick={save}
          disabled={saving}
          className='w-full bg-blue-600 text-white rounded-xl py-4 text-sm font-bold hover:bg-blue-700 disabled:opacity-40 transition-all shadow-xl shadow-blue-600/20'
        >
          {saving ? 'Saving...' : 'Save Settings'}
        </button>

        <p className='text-[10px] text-app-muted text-center mt-4 font-bold uppercase tracking-widest'>
          Changes are applied immediately · Restart not required
        </p>
      </div>
    </Layout>
  )
}
