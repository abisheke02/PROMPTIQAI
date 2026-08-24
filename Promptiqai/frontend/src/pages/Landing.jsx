import { useNavigate } from 'react-router-dom'
import ThemeToggle from '../components/ThemeToggle'

const FEATURES = [
  { icon: '🔒', title: 'Zero Data Egress', desc: 'Ollama, Elasticsearch, and PostgreSQL all run on your own infrastructure — no query, document, or answer ever calls out to OpenAI or any external API. Built for RBI, SEBI, and HIPAA-regulated environments where customer data legally cannot leave the network.' },
  { icon: '🧠', title: 'Private LLM, Not a Custom-Trained One', desc: "Llama3 runs locally via Ollama, completely unmodified — no fine-tuning, no GPU required. It answers only from the document chunks retrieved for that specific question (RAG), so knowledge stays current the moment a document is re-indexed, with no retraining cost." },
  { icon: '📂', title: 'Your Data Sources', desc: 'Live-synced from Databricks SQL Warehouses, uploaded PDFs, and pluggable connectors (Jira, HRMS, and more) — every source feeds the same Elasticsearch vector index behind one unified search.' },
  { icon: '📋', title: 'Full Audit Trail', desc: 'Every question, the documents retrieved, the user who asked, and the exact timestamp are written to PostgreSQL — permanently — and exportable as CSV for compliance review.' },
]

const PIPELINE = [
  { step: '01', title: 'Ingest', detail: 'Documents arrive from Databricks tables, PDF uploads, or connectors — chunked into ~400-word passages.' },
  { step: '02', title: 'Embed & Index', detail: 'Each chunk is embedded with nomic-embed-text and stored in Elasticsearch as a 768-dim vector, tagged by department and doc type.' },
  { step: '03', title: 'Retrieve', detail: 'A question is embedded the same way, then Elasticsearch KNN finds the closest-matching chunks by cosine similarity.' },
  { step: '04', title: 'Generate', detail: 'Llama3 (via Ollama) reads only those retrieved chunks and writes an answer — grounded in your documents, with sources cited.' },
  { step: '05', title: 'Log', detail: 'The question, retrieved doc IDs, user, and timestamp are written to PostgreSQL for a permanent, exportable audit trail.' },
]

const PROBLEMS = [
  { problem: 'Customer data goes to OpenAI servers', why: 'Regulatory violation (RBI, SEBI, HIPAA)' },
  { problem: "General AI doesn't know your policies", why: 'Hallucinated answers, wrong procedures' },
  { problem: 'No audit trail', why: "Can't prove who asked what" },
]

const SECTORS = ['Banking', 'Legal', 'Government', 'Healthcare', 'Insurance']

export default function Landing() {
  const navigate = useNavigate()

  return (
    <div className='min-h-screen bg-app-bg text-app-text transition-colors duration-300'>

      {/* Top nav */}
      <header className='sticky top-0 z-20 backdrop-blur-md bg-app-bg/80 border-b border-app-border'>
        <div className='max-w-6xl mx-auto px-6 py-4 flex items-center justify-between'>
          <div className='flex items-center gap-3'>
            <div className='w-9 h-9 bg-blue-600 rounded-xl flex items-center justify-center shadow-lg shadow-blue-600/30'>
              <span className='text-white text-sm font-bold'>EI</span>
            </div>
            <span className='text-lg font-bold tracking-tight'>EnterpriseIQ</span>
            <span className='text-[10px] bg-blue-500/10 text-blue-500 px-2.5 py-1 rounded-lg border border-blue-500/20 font-bold uppercase tracking-wider'>Enterprise</span>
          </div>
          <div className='flex items-center gap-4'>
            <ThemeToggle />
            <button
              onClick={() => navigate('/login')}
              className='bg-blue-600 text-white rounded-xl px-5 py-2.5 text-sm font-bold hover:bg-blue-700 transition-all shadow-lg shadow-blue-600/20 active:scale-[0.98]'
            >
              Sign In →
            </button>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className='max-w-6xl mx-auto px-6 pt-20 pb-16 text-center'>
        <div className='inline-flex items-center gap-3 bg-green-500/10 border border-green-500/20 rounded-xl px-4 py-2 mb-8'>
          <span className='w-2 h-2 bg-green-500 rounded-full animate-ping shadow-[0_0_10px_rgba(34,197,94,0.5)]'></span>
          <span className='text-[11px] text-green-500 font-bold uppercase tracking-widest'>Zero Data Leaves Your Network</span>
        </div>
        <h1 className='text-5xl md:text-6xl font-bold leading-tight tracking-tight mb-6'>
          Intelligence that stays<br />
          <span className='text-blue-500'>Inside Your Perimeter</span>
        </h1>
        <p className='text-app-muted text-lg max-w-2xl mx-auto mb-10 leading-relaxed'>
          A private AI assistant for your organisation. Ask a question in plain English,
          get a direct answer grounded in your internal documents — fully air-gapped, fully cited.
        </p>
        <div className='flex items-center justify-center gap-4'>
          <button
            onClick={() => navigate('/login')}
            className='bg-blue-600 text-white rounded-xl px-8 py-4 text-sm font-bold hover:bg-blue-700 transition-all shadow-xl shadow-blue-600/20 active:scale-[0.98]'
          >
            Sign In to Console →
          </button>
        </div>
      </section>

      {/* Problem / solution */}
      <section className='max-w-4xl mx-auto px-6 pb-20'>
        <p className='text-[10px] font-bold text-app-muted mb-6 uppercase tracking-[0.2em] text-center'>Why banks, hospitals & legal teams can't just use ChatGPT</p>
        <div className='bg-app-card border border-app-border rounded-2xl overflow-hidden'>
          {PROBLEMS.map((p, i) => (
            <div
              key={p.problem}
              className={`flex flex-col sm:flex-row sm:items-center justify-between gap-1 px-6 py-4 ${i !== PROBLEMS.length - 1 ? 'border-b border-app-border' : ''}`}
            >
              <span className='text-sm font-bold text-app-text'>{p.problem}</span>
              <span className='text-xs text-app-muted'>{p.why}</span>
            </div>
          ))}
        </div>
        <p className='text-center text-sm font-bold text-blue-500 mt-6'>EnterpriseIQ solves all three.</p>
      </section>

      {/* How it works */}
      <section className='max-w-4xl mx-auto px-6 pb-20'>
        <p className='text-[10px] font-bold text-app-muted mb-6 uppercase tracking-[0.2em] text-center'>How It Works — Not Fine-Tuning, RAG</p>
        <div className='space-y-3'>
          {PIPELINE.map(p => (
            <div key={p.step} className='flex items-start gap-4 bg-app-card border border-app-border rounded-2xl p-5'>
              <span className='text-xl font-bold text-blue-500/40 shrink-0 w-9'>{p.step}</span>
              <div>
                <p className='text-sm font-bold text-app-text mb-1'>{p.title}</p>
                <p className='text-[13px] text-app-muted leading-relaxed'>{p.detail}</p>
              </div>
            </div>
          ))}
        </div>
        <p className='text-center text-[13px] text-app-muted mt-6 max-w-xl mx-auto leading-relaxed'>
          The model's weights never change. Update your documents and the system's knowledge updates instantly — no retraining, no GPU, no downtime.
        </p>
      </section>

      {/* Features */}
      <section className='max-w-6xl mx-auto px-6 pb-20'>
        <div className='grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5'>
          {FEATURES.map(f => (
            <div key={f.title} className='bg-app-card border border-app-border rounded-2xl p-6 hover:border-blue-500/30 transition-all group'>
              <div className='w-11 h-11 bg-blue-600/10 rounded-xl flex items-center justify-center text-xl mb-4 border border-blue-500/20 group-hover:bg-blue-600/20 transition-all'>
                {f.icon}
              </div>
              <p className='text-sm font-bold text-app-text uppercase tracking-wide mb-2'>{f.title}</p>
              <p className='text-[13px] text-app-muted leading-relaxed'>{f.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Sectors */}
      <section className='max-w-6xl mx-auto px-6 pb-24 text-center'>
        <p className='text-[10px] text-app-muted mb-5 uppercase font-bold tracking-[0.2em]'>Industrial Strength Privacy — Suitable For</p>
        <div className='flex flex-wrap items-center justify-center gap-2.5'>
          {SECTORS.map(s => (
            <span key={s} className='text-[11px] text-app-muted bg-app-card px-4 py-2 rounded-lg border border-app-border font-bold uppercase tracking-widest'>
              {s}
            </span>
          ))}
        </div>
      </section>

      <footer className='border-t border-app-border py-8 text-center'>
        <p className='text-[10px] text-app-muted font-bold uppercase tracking-[0.3em]'>EnterpriseIQ Engine v1.0.4-stable</p>
      </footer>
    </div>
  )
}
