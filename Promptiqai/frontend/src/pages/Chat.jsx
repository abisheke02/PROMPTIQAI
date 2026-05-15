import { useState, useRef, useEffect } from 'react'
import Layout from '../components/Layout'
import { useChat } from '../context/ChatContext'

const DEPARTMENTS = [
  { value: '', label: 'All Departments', icon: '🏦' },
  { value: 'retail_banking',  label: 'Retail Banking',  icon: '💳' },
  { value: 'compliance',      label: 'Compliance',       icon: '📋' },
  { value: 'risk_management', label: 'Risk Management',  icon: '🛡️' },
]

const SUGGESTED = [
  { q: 'What is the minimum credit score for loan approval?',           dept: 'retail_banking' },
  { q: 'What is the AML escalation procedure?',                         dept: 'compliance' },
  { q: 'What are the collateral requirements for high-risk clients?',   dept: 'risk_management' },
  { q: 'What are the Fixed Deposit interest rates for senior citizens?', dept: 'retail_banking' },
]

function ConfidenceBadge({ verdict }) {
  if (!verdict) return null
  const c = verdict.confidence ?? 75
  const color = c >= 80 ? 'text-green-500 border-green-500/30 bg-green-500/5'
              : c >= 50 ? 'text-yellow-500 border-yellow-500/30 bg-yellow-500/5'
              :           'text-red-500 border-red-500/30 bg-red-500/5'
  return (
    <div className={`inline-flex items-center gap-1.5 text-[10px] font-bold px-2 py-0.5 rounded-full border ${color}`}>
      <span>{c >= 80 ? '✓' : c >= 50 ? '~' : '!'}</span>
      <span>Confidence {c}%</span>
      {verdict.flag && <span className='text-orange-400 ml-1'>· Review recommended</span>}
    </div>
  )
}

function formatAnswer(text) {
  const lines = text.split('\n')
  const elements = []
  let bulletBuffer = []
  let key = 0
  const flushBullets = () => {
    if (bulletBuffer.length > 0) {
      elements.push(
        <ul key={key++} className='list-disc list-inside space-y-1 my-2 text-app-text'>
          {bulletBuffer.map((b, i) => <li key={i} className='text-sm leading-relaxed'>{b}</li>)}
        </ul>
      )
      bulletBuffer = []
    }
  }
  for (const line of lines) {
    const trimmed = line.trim()
    if (trimmed.startsWith('* ') || trimmed.startsWith('- ')) {
      bulletBuffer.push(trimmed.slice(2))
    } else {
      flushBullets()
      if (trimmed === '') elements.push(<div key={key++} className='h-2' />)
      else elements.push(<p key={key++} className='text-sm text-app-text leading-relaxed'>{trimmed}</p>)
    }
  }
  flushBullets()
  return elements
}

export default function Chat() {
  // All state comes from global context — survives tab switching
  const { history, loading, dept, setDept, askQuestion, clearChat } = useChat()
  const [question, setQuestion] = useState('')
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [history, loading])

  const handleAsk = (overrideQ, overrideDept) => {
    const q = overrideQ || question
    if (!q.trim() || loading) return
    setQuestion('')
    askQuestion(q, overrideDept)
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && (e.ctrlKey || e.metaKey)) handleAsk()
  }

  const activeDept = DEPARTMENTS.find(d => d.value === dept)

  return (
    <Layout title='AI Copilot'>
      <div className='flex flex-col h-[calc(100vh-56px)] overflow-hidden bg-app-bg'>

        {/* Department filter */}
        <div className='bg-app-card border-b border-app-border z-10'>
          <div className='max-w-4xl mx-auto px-6 py-2 flex items-center gap-2 overflow-x-auto no-scrollbar'>
            {DEPARTMENTS.map(d => (
              <button
                key={d.value}
                onClick={() => setDept(d.value)}
                className={`flex items-center gap-1.5 text-[10px] px-3 py-1.5 rounded-lg border font-bold uppercase whitespace-nowrap transition-all ${
                  dept === d.value
                    ? 'bg-blue-600 text-white border-blue-600 shadow-md shadow-blue-600/20'
                    : 'bg-app-input text-app-muted border-app-border hover:bg-app-bg'
                }`}
              >
                <span>{d.icon}</span>{d.label}
              </button>
            ))}
            <div className='ml-auto flex items-center gap-2 shrink-0'>
              {dept && <span className='text-[10px] font-bold text-blue-500 bg-blue-500/10 border border-blue-500/20 px-3 py-1.5 rounded-lg uppercase hidden sm:block'>🔍 Filtered</span>}
              {history.length > 0 && (
                <button
                  onClick={clearChat}
                  disabled={loading}
                  className='text-[10px] font-bold text-app-muted hover:text-red-500 border border-app-border px-3 py-1.5 rounded-lg transition-colors disabled:opacity-40'
                >
                  ✕ Clear
                </button>
              )}
            </div>
          </div>
        </div>

        {/* Messages */}
        <div className='flex-1 overflow-y-auto px-6 py-8 space-y-8'>
          <div className='max-w-4xl mx-auto'>

            {history.length === 0 && (
              <div className='text-center py-20 animate-in fade-in zoom-in-95 duration-500'>
                <div className='w-16 h-16 bg-blue-500/10 rounded-2xl flex items-center justify-center mx-auto mb-6 border border-blue-500/20'>
                  <span className='text-blue-600 text-2xl font-bold'>PQ</span>
                </div>
                <h2 className='text-xl font-bold text-app-text mb-2'>Ask your internal knowledge base</h2>
                <p className='text-sm text-app-muted mb-1 max-w-sm mx-auto'>Powered by Llama3 — answers continue even when you switch tabs</p>
                <p className='text-[10px] text-app-muted mb-8 font-bold uppercase tracking-widest'>Multi-turn memory · Re-ranked results · LLM judge</p>
                <div className='grid grid-cols-1 sm:grid-cols-2 gap-3 max-w-xl mx-auto'>
                  {SUGGESTED.map(s => (
                    <button
                      key={s.q}
                      onClick={() => handleAsk(s.q, s.dept)}
                      className='text-xs text-app-text bg-app-card border border-app-border px-4 py-3 rounded-xl hover:border-blue-500 transition-all text-left flex items-start gap-3 group shadow-sm'
                    >
                      <span className='text-lg grayscale group-hover:grayscale-0 transition-all'>
                        {DEPARTMENTS.find(d => d.value === s.dept)?.icon}
                      </span>
                      <span className='font-medium'>{s.q}</span>
                    </button>
                  ))}
                </div>
              </div>
            )}

            {history.map((entry) => (
              <div key={entry.id} className='space-y-4 mb-8 last:mb-0'>
                {/* Question bubble */}
                <div className='flex justify-end'>
                  <div className='flex flex-col items-end gap-1.5 max-w-[80%]'>
                    {entry.dept && (
                      <span className='text-[10px] text-blue-500 font-bold uppercase tracking-wider'>
                        {DEPARTMENTS.find(d => d.value === entry.dept)?.icon} {DEPARTMENTS.find(d => d.value === entry.dept)?.label}
                      </span>
                    )}
                    <div className='bg-blue-600 text-white rounded-2xl rounded-tr-sm px-5 py-3.5 text-sm leading-relaxed shadow-lg shadow-blue-600/10 font-medium'>
                      {entry.question}
                    </div>
                  </div>
                </div>

                {/* Answer card */}
                {(entry.answer || (loading && entry === history[history.length - 1])) && (
                  <div className='bg-app-card border border-app-border rounded-2xl rounded-tl-sm p-6 shadow-sm max-w-[92%] md:max-w-3xl animate-in slide-in-from-left-2 duration-300'>
                    {entry.answer ? (
                      <>
                        <div className='space-y-1'>{formatAnswer(entry.answer)}</div>

                        {/* Sources */}
                        {entry.sources.length > 0 && (
                          <div className='mt-5 pt-4 border-t border-app-border'>
                            <p className='text-[10px] font-bold text-app-muted mb-2 uppercase tracking-widest flex items-center gap-2'>
                              <span className='w-1.5 h-1.5 bg-blue-500 rounded-full'/> Verified Sources
                            </p>
                            <div className='flex flex-wrap gap-2'>
                              {entry.sources.map((s, i) => (
                                <span key={i} className='text-[10px] bg-app-input text-app-text px-3 py-1 rounded-lg border border-app-border font-bold flex items-center gap-1.5'>
                                  📄 {s.doc_id.length > 18 ? s.doc_id.slice(0, 18) + '…' : s.doc_id}
                                  {s.score && <span className='text-app-muted opacity-60'>· {Math.round(s.score * 100)}%</span>}
                                </span>
                              ))}
                            </div>
                          </div>
                        )}

                        {/* Tool + confidence */}
                        <div className='mt-3 flex items-center gap-2 flex-wrap'>
                          {entry.tool && (
                            <span className='text-[10px] font-bold px-2 py-0.5 rounded-full border bg-app-input text-app-muted border-app-border'>
                              {entry.tool === 'rag' ? '📄 RAG' : entry.tool === 'databricks' ? '🔷 Databricks' : entry.tool === 'stats' ? '📊 Stats' : `⚡ ${entry.tool}`}
                            </span>
                          )}
                          {entry.verdict && <ConfidenceBadge verdict={entry.verdict} />}
                        </div>
                      </>
                    ) : (
                      <div className='flex items-center gap-3 text-app-muted text-sm font-medium'>
                        <span className='flex gap-1.5'>
                          {[0,1,2].map(i => <span key={i} className='w-1.5 h-1.5 bg-blue-500 rounded-full animate-bounce' style={{animationDelay:`${i*150}ms`}}/>)}
                        </span>
                        Searching knowledge graph… you can browse other pages — this will keep running
                      </div>
                    )}
                  </div>
                )}
              </div>
            ))}
            <div ref={bottomRef} className='h-4' />
          </div>
        </div>

        {/* Input */}
        <div className='bg-app-card border-t border-app-border p-4 shadow-2xl'>
          <div className='max-w-4xl mx-auto'>
            <div className='flex gap-3 items-end bg-app-input border border-app-border rounded-2xl p-3 focus-within:border-blue-500/50 focus-within:ring-4 focus-within:ring-blue-500/5 transition-all shadow-inner'>
              <textarea
                className='flex-1 text-sm text-app-text resize-none outline-none bg-transparent placeholder-app-muted max-h-32 min-h-[44px] py-2'
                placeholder={loading ? 'AI is processing — you can still type the next question…' : `Ask ${activeDept?.label || 'knowledge graph'}… (Ctrl+Enter to submit)`}
                value={question}
                onChange={e => setQuestion(e.target.value)}
                onKeyDown={handleKeyDown}
              />
              <button
                onClick={() => handleAsk()}
                disabled={loading || !question.trim()}
                className='bg-blue-600 text-white px-6 py-2.5 rounded-xl text-sm font-bold hover:bg-blue-700 disabled:opacity-40 transition-all shadow-lg shadow-blue-600/20 shrink-0 mb-1'
              >
                {loading ? '…' : 'Ask'}
              </button>
            </div>
            <p className='text-[10px] text-app-muted mt-2 text-center font-bold uppercase tracking-widest'>
              Qwen3 · RAG + Re-ranking · LLM Judge · Runs in background across all tabs
            </p>
          </div>
        </div>
      </div>
    </Layout>
  )
}
