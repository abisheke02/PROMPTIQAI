import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import axios from 'axios'
import ThemeToggle from '../components/ThemeToggle'

const FEATURES = [
  { icon: '🔒', title: 'Zero Data Egress', desc: 'Ollama, Elasticsearch, and PostgreSQL run on your own infrastructure — nothing ever calls out to OpenAI or any external API.' },
  { icon: '🧠', title: 'RAG, Not Fine-Tuning', desc: 'Llama3 runs locally, unmodified. It answers only from retrieved document chunks, so knowledge updates instantly — no retraining, no GPU needed.' },
  { icon: '📂', title: 'Your Data Sources', desc: 'Live-synced from Databricks, PDF uploads, and connectors (Jira, HRMS) — all feeding one Elasticsearch vector index.' },
  { icon: '📋', title: 'Full Audit Trail', desc: 'Every query, retrieved source, user, and timestamp is written permanently to PostgreSQL for compliance review.' },
]

const SECTORS = ['Banking', 'Legal', 'Government', 'Healthcare', 'Insurance']

export default function Login() {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const navigate = useNavigate()

  const handleLogin = async () => {
    if (!email || !password) return
    setLoading(true)
    setError('')
    try {
      const res = await axios.post('http://localhost:8010/auth/login', { email, password })
      localStorage.setItem('token', res.data.token)
      localStorage.setItem('role', res.data.role)
      localStorage.setItem('email', res.data.email)
      navigate('/dashboard')
    } catch {
      setError('Invalid email or password')
    } finally {
      setLoading(false)
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter') handleLogin()
  }

  return (
    <div className='min-h-screen flex bg-app-bg transition-colors duration-300'>
      {/* Left panel — product pitch */}
      <div className='hidden lg:flex flex-col justify-between w-1/2 bg-slate-950 text-white p-12 relative overflow-hidden'>
        <div className='absolute top-0 left-0 w-full h-full bg-gradient-to-br from-blue-600/10 to-transparent pointer-events-none' />
        <div className='relative z-10'>
          {/* Logo */}
          <div className='flex items-center gap-3 mb-16'>
            <div className='w-10 h-10 bg-blue-600 rounded-xl flex items-center justify-center shadow-2xl shadow-blue-600/30'>
              <span className='text-white text-sm font-bold'>EI</span>
            </div>
            <div>
              <span className='text-xl font-bold'>EnterpriseIQ</span>
              <span className='ml-2 text-[10px] bg-blue-500/10 text-blue-400 px-2.5 py-1 rounded-lg border border-blue-500/20 font-bold uppercase tracking-wider'>Enterprise</span>
            </div>
          </div>

          {/* Headline */}
          <h2 className='text-5xl font-bold leading-tight mb-6'>
            Intelligence that stays<br />
            <span className='text-blue-500'>Inside Your Perimeter</span>
          </h2>
          <p className='text-slate-400 text-lg mb-12 leading-relaxed max-w-lg'>
            The ultimate air-gapped RAG platform. Connect your internal data to private LLMs without ever exposing sensitive knowledge to the cloud.
          </p>

          {/* Features */}
          <div className='space-y-6'>
            {FEATURES.map(f => (
              <div key={f.title} className='flex items-start gap-5 group'>
                <div className='w-11 h-11 bg-white/5 rounded-xl flex items-center justify-center shrink-0 text-xl border border-white/10 group-hover:bg-blue-600/20 group-hover:border-blue-500/30 transition-all'>
                  {f.icon}
                </div>
                <div>
                  <p className='text-sm font-bold text-white uppercase tracking-wide'>{f.title}</p>
                  <p className='text-[13px] text-slate-400 mt-1 leading-relaxed max-w-sm'>{f.desc}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Bottom — sectors */}
        <div className='relative z-10'>
          <p className='text-[10px] text-slate-500 mb-4 uppercase font-bold tracking-[0.2em]'>Industrial Strength Privacy</p>
          <div className='flex flex-wrap gap-2.5'>
            {SECTORS.map(s => (
              <span key={s} className='text-[10px] text-slate-400 bg-white/5 px-3 py-1.5 rounded-lg border border-white/10 font-bold uppercase tracking-widest'>
                {s}
              </span>
            ))}
          </div>
        </div>
      </div>

      {/* Right panel — login form */}
      <div className='flex-1 flex flex-col items-center justify-center p-8 relative'>
        <div className='absolute top-8 right-8'>
          <ThemeToggle />
        </div>
        
        <div className='w-full max-w-sm'>
          {/* Mobile logo */}
          <div className='flex items-center gap-3 mb-10 lg:hidden'>
            <div className='w-10 h-10 bg-blue-600 rounded-xl flex items-center justify-center shadow-lg'>
              <span className='text-white text-sm font-bold'>EI</span>
            </div>
            <span className='text-2xl font-bold text-app-text tracking-tight'>EnterpriseIQ</span>
          </div>

          <h3 className='text-3xl font-bold text-app-text mb-2 tracking-tight'>Secure Access</h3>
          <p className='text-app-muted text-sm mb-10'>Enter your organisational credentials to proceed.</p>

          {/* Status badge */}
          <div className='flex items-center gap-3 bg-green-500/10 border border-green-500/20 rounded-xl px-4 py-3 mb-8'>
            <span className='w-2.5 h-2.5 bg-green-500 rounded-full animate-ping shadow-[0_0_10px_rgba(34,197,94,0.5)]'></span>
            <span className='text-[11px] text-green-500 font-bold uppercase tracking-widest'>Node Status: Encrypted & Active</span>
          </div>

          <div className='space-y-4'>
            <div>
              <label className='text-[10px] font-bold text-app-muted mb-2 block uppercase tracking-widest'>Identity Endpoint</label>
              <input
                className='w-full bg-app-input border border-app-border rounded-xl px-4 py-3.5 text-sm text-app-text focus:outline-none focus:ring-4 focus:ring-blue-600/5 focus:border-blue-600/50 transition-all font-medium placeholder-app-muted/50'
                placeholder='id@organisation.inc'
                value={email}
                onChange={e => setEmail(e.target.value)}
                onKeyDown={handleKeyDown}
                autoFocus
              />
            </div>
            <div>
              <label className='text-[10px] font-bold text-app-muted mb-2 block uppercase tracking-widest'>Access Key</label>
              <input
                className='w-full bg-app-input border border-app-border rounded-xl px-4 py-3.5 text-sm text-app-text focus:outline-none focus:ring-4 focus:ring-blue-600/5 focus:border-blue-600/50 transition-all font-medium placeholder-app-muted/50'
                type='password'
                placeholder='••••••••••••'
                value={password}
                onChange={e => setPassword(e.target.value)}
                onKeyDown={handleKeyDown}
              />
            </div>
          </div>

          {error && (
            <div className='mt-5 flex items-center gap-3 text-red-500 bg-red-500/10 border border-red-500/20 rounded-xl px-4 py-3 animate-shake'>
              <span className='text-sm'>⚠️</span>
              <p className='text-xs font-bold uppercase tracking-wide'>{error}</p>
            </div>
          )}

          <button
            onClick={handleLogin}
            disabled={loading}
            className='w-full mt-8 bg-blue-600 text-white rounded-xl py-4 text-sm font-bold hover:bg-blue-700 disabled:opacity-50 transition-all shadow-xl shadow-blue-600/20 active:scale-[0.98]'
          >
            {loading ? 'AUTHENTICATING...' : 'AUTHORIZE ACCESS →'}
          </button>

          {/* Demo credentials */}
          <div className='mt-10 bg-app-input/50 border border-app-border rounded-2xl p-4'>
            <p className='text-[10px] font-bold text-app-muted mb-4 uppercase tracking-[0.2em] text-center'>Sandbox Identities</p>
            <div className='grid grid-cols-1 gap-2'>
              {[
                ['analyst@demo.com', 'lvl_1 analyst'],
                ['manager@demo.com', 'lvl_2 manager'],
                ['admin@demo.com', 'lvl_3 root'],
              ].map(([em, role]) => (
                <button
                  key={em}
                  onClick={() => { setEmail(em); setPassword('demo123') }}
                  className='w-full text-left flex items-center justify-between px-3 py-2 rounded-xl border border-transparent hover:border-app-border hover:bg-app-card transition-all group'
                >
                  <span className='text-[11px] text-app-text font-medium group-hover:text-blue-500'>{em}</span>
                  <span className='text-[9px] text-app-muted bg-app-input px-2 py-0.5 rounded-lg border border-app-border font-bold uppercase'>{role}</span>
                </button>
              ))}
            </div>
          </div>

          <p className='text-[10px] text-app-muted text-center mt-10 font-bold uppercase tracking-[0.3em]'>
            EnterpriseIQ Engine v1.0.4-stable
          </p>
        </div>
      </div>
    </div>
  )
}
