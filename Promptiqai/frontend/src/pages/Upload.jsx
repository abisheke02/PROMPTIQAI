import { useState, useRef } from 'react'
import Layout from '../components/Layout'

const DEPARTMENTS = [
  { value: 'general',         label: 'General' },
  { value: 'retail_banking',  label: 'Retail Banking' },
  { value: 'compliance',      label: 'Compliance' },
  { value: 'risk_management', label: 'Risk Management' },
  { value: 'hr',              label: 'HR' },
  { value: 'legal',           label: 'Legal' },
  { value: 'finance',         label: 'Finance' },
]

const DOC_TYPES = [
  { value: 'policy',    label: 'Policy' },
  { value: 'procedure', label: 'SOP' },
  { value: 'guideline', label: 'Guideline' },
  { value: 'report',    label: 'Report' },
  { value: 'other',     label: 'Other' },
]

const STATUS_ICON = { idle: '⏳', uploading: '⬆', done: '✓', error: '✗' }
const STATUS_COLOR = {
  idle:      'text-app-muted',
  uploading: 'text-blue-400',
  done:      'text-green-500',
  error:     'text-red-500',
}
const STATUS_BG = {
  idle:      'bg-app-card border-app-border',
  uploading: 'bg-blue-500/5 border-blue-500/30',
  done:      'bg-green-500/5 border-green-500/20',
  error:     'bg-red-500/5 border-red-500/20',
}

function formatBytes(b) {
  if (b < 1024) return `${b} B`
  if (b < 1024 * 1024) return `${(b / 1024).toFixed(1)} KB`
  return `${(b / (1024 * 1024)).toFixed(1)} MB`
}

export default function Upload() {
  // Each queue item: { id, file, department, docType, status, chunks, error }
  const [queue, setQueue]       = useState([])
  const [dragOver, setDragOver] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [globalDept, setGlobalDept] = useState('general')
  const [globalType, setGlobalType] = useState('policy')
  const inputRef = useRef()
  const idRef    = useRef(0)

  const addFiles = (incoming) => {
    const valid = Array.from(incoming).filter(f =>
      f.name.endsWith('.pdf') || f.name.endsWith('.txt') || f.name.endsWith('.md')
    )
    setQueue(prev => [
      ...prev,
      ...valid.map(file => ({
        id: ++idRef.current,
        file,
        department: globalDept,
        docType: globalType,
        status: 'idle',
        chunks: null,
        error: null,
      }))
    ])
  }

  const updateItem = (id, patch) =>
    setQueue(prev => prev.map(item => item.id === id ? { ...item, ...patch } : item))

  const removeItem = (id) =>
    setQueue(prev => prev.filter(item => item.id !== id))

  const clearAll  = () => setQueue([])
  const clearDone = () => setQueue(prev => prev.filter(i => i.status !== 'done'))

  const applyGlobalSettings = () =>
    setQueue(prev => prev.map(item =>
      item.status === 'idle' ? { ...item, department: globalDept, docType: globalType } : item
    ))

  const handleDrop = (e) => {
    e.preventDefault()
    setDragOver(false)
    addFiles(e.dataTransfer.files)
  }

  const uploadAll = async () => {
    const pending = queue.filter(i => i.status === 'idle')
    if (!pending.length) return
    setUploading(true)
    const token = localStorage.getItem('token')

    for (const item of pending) {
      updateItem(item.id, { status: 'uploading' })
      const form = new FormData()
      form.append('file', item.file)
      form.append('department', item.department)
      form.append('doc_type', item.docType)
      try {
        const res  = await fetch('http://localhost:8000/upload', {
          method: 'POST',
          headers: { Authorization: `Bearer ${token}` },
          body: form,
        })
        const data = await res.json()
        if (res.ok) {
          updateItem(item.id, { status: 'done', chunks: data.chunks_indexed })
        } else {
          updateItem(item.id, { status: 'error', error: data.detail || 'Upload failed' })
        }
      } catch {
        updateItem(item.id, { status: 'error', error: 'Network error' })
      }
    }
    setUploading(false)
  }

  const idleCount     = queue.filter(i => i.status === 'idle').length
  const uploadingItem = queue.find(i => i.status === 'uploading')
  const doneCount     = queue.filter(i => i.status === 'done').length
  const errorCount    = queue.filter(i => i.status === 'error').length

  return (
    <Layout title='Bulk Upload'>
      <div className='max-w-4xl mx-auto px-6 py-8'>

        {/* Header */}
        <div className='mb-8 flex items-start justify-between'>
          <div>
            <h1 className='text-2xl font-bold text-app-text'>Bulk Document Upload</h1>
            <p className='text-sm text-app-muted mt-1'>
              Upload multiple PDFs, TXT or MD files — each is chunked, embedded, and indexed into Elasticsearch.
            </p>
          </div>
          {queue.length > 0 && (
            <div className='flex items-center gap-2 text-[11px] font-bold'>
              <span className='text-green-500'>{doneCount} done</span>
              {errorCount > 0 && <span className='text-red-500'>{errorCount} failed</span>}
              <span className='text-app-muted'>{idleCount} pending</span>
            </div>
          )}
        </div>

        {/* Global settings + apply */}
        <div className='bg-app-card border border-app-border rounded-2xl p-5 mb-5'>
          <p className='text-[10px] font-bold text-app-muted uppercase tracking-widest mb-4'>
            Default Settings — applied to newly added files
          </p>
          <div className='grid grid-cols-2 gap-4'>
            <div>
              <label className='text-[10px] font-bold text-app-muted uppercase tracking-widest mb-2 block'>Department</label>
              <select
                value={globalDept}
                onChange={e => setGlobalDept(e.target.value)}
                className='w-full bg-app-input border border-app-border rounded-xl px-4 py-2.5 text-sm text-app-text focus:outline-none focus:ring-4 focus:ring-blue-600/5 focus:border-blue-600/50'
              >
                {DEPARTMENTS.map(d => <option key={d.value} value={d.value}>{d.label}</option>)}
              </select>
            </div>
            <div>
              <label className='text-[10px] font-bold text-app-muted uppercase tracking-widest mb-2 block'>Document Type</label>
              <select
                value={globalType}
                onChange={e => setGlobalType(e.target.value)}
                className='w-full bg-app-input border border-app-border rounded-xl px-4 py-2.5 text-sm text-app-text focus:outline-none focus:ring-4 focus:ring-blue-600/5 focus:border-blue-600/50'
              >
                {DOC_TYPES.map(d => <option key={d.value} value={d.value}>{d.label}</option>)}
              </select>
            </div>
          </div>
          {queue.some(i => i.status === 'idle') && (
            <button
              onClick={applyGlobalSettings}
              className='mt-3 text-[11px] font-bold text-blue-500 hover:text-blue-400 transition-colors'
            >
              ↺ Apply to all pending files
            </button>
          )}
        </div>

        {/* Drop zone */}
        <div
          onDragOver={e => { e.preventDefault(); setDragOver(true) }}
          onDragLeave={() => setDragOver(false)}
          onDrop={handleDrop}
          onClick={() => inputRef.current?.click()}
          className={`border-2 border-dashed rounded-2xl p-10 text-center cursor-pointer transition-all mb-5 ${
            dragOver
              ? 'border-blue-500 bg-blue-500/5 scale-[1.01]'
              : 'border-app-border bg-app-card hover:border-blue-500/50 hover:bg-app-input/30'
          }`}
        >
          <input
            ref={inputRef}
            type='file'
            multiple
            accept='.pdf,.txt,.md'
            className='hidden'
            onChange={e => addFiles(e.target.files)}
          />
          <div className='text-5xl mb-3 select-none'>📂</div>
          <p className='text-sm font-bold text-app-text'>Drop files here or click to browse</p>
          <p className='text-xs text-app-muted mt-1'>PDF, TXT, MD — unlimited files at once</p>
        </div>

        {/* File queue */}
        {queue.length > 0 && (
          <div className='bg-app-card border border-app-border rounded-2xl overflow-hidden mb-5'>
            {/* Queue header */}
            <div className='px-5 py-3 border-b border-app-border bg-app-input flex items-center justify-between'>
              <p className='text-[10px] font-bold text-app-muted uppercase tracking-widest'>
                {queue.length} file{queue.length !== 1 ? 's' : ''} in queue
              </p>
              <div className='flex items-center gap-3'>
                {doneCount > 0 && (
                  <button onClick={clearDone} className='text-[10px] text-green-500 hover:text-green-400 font-bold transition-colors'>
                    CLEAR DONE ({doneCount})
                  </button>
                )}
                <button onClick={clearAll} className='text-[10px] text-app-muted hover:text-red-500 font-bold transition-colors'>
                  CLEAR ALL
                </button>
              </div>
            </div>

            {/* File rows */}
            <div className='divide-y divide-app-border/50 max-h-[420px] overflow-y-auto'>
              {queue.map(item => (
                <div
                  key={item.id}
                  className={`flex items-center gap-3 px-5 py-3 border-l-2 transition-all ${STATUS_BG[item.status]}`}
                >
                  {/* Status icon */}
                  <div className={`text-lg w-6 text-center shrink-0 ${STATUS_COLOR[item.status]} ${item.status === 'uploading' ? 'animate-pulse' : ''}`}>
                    {STATUS_ICON[item.status]}
                  </div>

                  {/* File info */}
                  <div className='flex-1 min-w-0'>
                    <p className='text-sm font-bold text-app-text truncate'>{item.file.name}</p>
                    <div className='flex items-center gap-2 mt-0.5'>
                      <span className='text-[10px] text-app-muted'>{formatBytes(item.file.size)}</span>
                      {item.status === 'done' && (
                        <span className='text-[10px] text-green-500 font-bold'>{item.chunks} chunks indexed</span>
                      )}
                      {item.status === 'error' && (
                        <span className='text-[10px] text-red-400'>{item.error}</span>
                      )}
                      {item.status === 'uploading' && (
                        <span className='text-[10px] text-blue-400 font-bold animate-pulse'>Indexing…</span>
                      )}
                    </div>
                  </div>

                  {/* Per-file department & type (only editable when idle) */}
                  {item.status === 'idle' && (
                    <div className='flex items-center gap-2 shrink-0'>
                      <select
                        value={item.department}
                        onChange={e => updateItem(item.id, { department: e.target.value })}
                        className='text-[10px] bg-app-input border border-app-border rounded-lg px-2 py-1 text-app-text focus:outline-none'
                      >
                        {DEPARTMENTS.map(d => <option key={d.value} value={d.value}>{d.label}</option>)}
                      </select>
                      <select
                        value={item.docType}
                        onChange={e => updateItem(item.id, { docType: e.target.value })}
                        className='text-[10px] bg-app-input border border-app-border rounded-lg px-2 py-1 text-app-text focus:outline-none'
                      >
                        {DOC_TYPES.map(d => <option key={d.value} value={d.value}>{d.label}</option>)}
                      </select>
                    </div>
                  )}

                  {/* Tag chips for done/error */}
                  {(item.status === 'done' || item.status === 'error') && (
                    <div className='flex items-center gap-1 shrink-0'>
                      <span className='text-[9px] bg-app-input border border-app-border text-app-muted px-2 py-0.5 rounded-lg font-bold uppercase'>
                        {DEPARTMENTS.find(d => d.value === item.department)?.label}
                      </span>
                      <span className='text-[9px] bg-app-input border border-app-border text-app-muted px-2 py-0.5 rounded-lg font-bold uppercase'>
                        {DOC_TYPES.find(d => d.value === item.docType)?.label}
                      </span>
                    </div>
                  )}

                  {/* Remove button */}
                  {item.status !== 'uploading' && (
                    <button
                      onClick={() => removeItem(item.id)}
                      className='text-app-muted hover:text-red-500 text-sm transition-colors ml-1 shrink-0'
                    >
                      ✕
                    </button>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Progress summary bar */}
        {(uploading || doneCount > 0) && queue.length > 0 && (
          <div className='mb-4'>
            <div className='flex items-center justify-between mb-1'>
              <span className='text-[10px] font-bold text-app-muted uppercase tracking-widest'>
                {uploading ? `Uploading — ${uploadingItem?.file.name || '…'}` : 'Upload Complete'}
              </span>
              <span className='text-[10px] font-bold text-app-muted'>{doneCount}/{queue.length}</span>
            </div>
            <div className='h-1.5 bg-app-input rounded-full overflow-hidden'>
              <div
                className='h-full bg-blue-600 rounded-full transition-all duration-500'
                style={{ width: `${(doneCount / queue.length) * 100}%` }}
              />
            </div>
          </div>
        )}

        {/* Upload button */}
        <button
          onClick={uploadAll}
          disabled={uploading || idleCount === 0}
          className='w-full bg-blue-600 text-white rounded-xl py-4 text-sm font-bold hover:bg-blue-700 disabled:opacity-40 disabled:cursor-not-allowed transition-all shadow-xl shadow-blue-600/20 active:scale-[0.99]'
        >
          {uploading ? (
            <span className='flex items-center justify-center gap-3'>
              <span className='flex gap-1'>
                {[0,1,2].map(i => (
                  <span key={i} className='w-1.5 h-1.5 bg-white rounded-full animate-bounce' style={{ animationDelay: `${i * 150}ms` }} />
                ))}
              </span>
              Indexing {idleCount + 1} of {queue.length} documents…
            </span>
          ) : idleCount > 0
            ? `⬆ Upload & Index ${idleCount} File${idleCount !== 1 ? 's' : ''}`
            : queue.length === 0
              ? 'Add Files to Upload'
              : '✓ All Files Indexed'
          }
        </button>

        {/* Empty state hint */}
        {queue.length === 0 && (
          <p className='text-center text-xs text-app-muted mt-6'>
            Supports unlimited files. Each file is independently chunked and embedded via Ollama nomic-embed-text.
          </p>
        )}
      </div>
    </Layout>
  )
}
