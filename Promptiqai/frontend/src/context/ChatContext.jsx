import { createContext, useContext, useState, useRef, useCallback } from 'react'

const ChatContext = createContext(null)

function makeSessionId() {
  return 'sess_' + Math.random().toString(36).slice(2) + Date.now()
}

export function ChatProvider({ children }) {
  const [history,  setHistory]  = useState([])
  const [loading,  setLoading]  = useState(false)
  const [dept,     setDept]     = useState('')
  const sessionId  = useRef(makeSessionId())
  const readerRef  = useRef(null)   // keep stream alive across unmounts

  const clearChat = useCallback(() => {
    setHistory([])
    setLoading(false)
    sessionId.current = makeSessionId()
  }, [])

  const askQuestion = useCallback(async (question, overrideDept) => {
    const q = question.trim()
    const d = overrideDept !== undefined ? overrideDept : dept
    if (!q || loading) return

    setLoading(true)
    const entry = {
      question: q, dept: d, answer: '',
      sources: [], verdict: null, tool: null,
      id: Date.now(),
    }
    setHistory(prev => [...prev, entry])

    const token = localStorage.getItem('token')
    const body  = { question: q, session_id: sessionId.current, use_agent: false }
    if (d) body.department = d

    try {
      const response = await fetch('http://localhost:8010/query', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${token}` },
        body: JSON.stringify(body),
      })

      const reader  = response.body.getReader()
      readerRef.current = reader          // store ref so it survives navigation
      const decoder = new TextDecoder()
      let metaParsed  = false
      let accumulated = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) {
          if (accumulated && !accumulated.includes('__judge__')) {
            setHistory(prev => prev.map(e =>
              e.id === entry.id ? { ...e, answer: e.answer + accumulated } : e
            ))
          }
          break
        }

        accumulated += decoder.decode(value, { stream: true })

        // Parse sources metadata from the very first line
        if (!metaParsed) {
          const nlIdx = accumulated.indexOf('\n')
          if (nlIdx === -1) continue  // haven't got the full first line yet — wait
          const metaStr = accumulated.slice(0, nlIdx)
          accumulated   = accumulated.slice(nlIdx + 1)  // keep tokens AFTER the meta line
          try {
            const meta = JSON.parse(metaStr)
            if (meta.sources) {
              setHistory(prev => prev.map(e => e.id === entry.id
                ? { ...e, sources: meta.sources, tool: meta.tool || 'rag' } : e))
              metaParsed = true
            }
          } catch {}
          // Do NOT continue — fall through so any tokens in this same chunk get rendered
        }

        // Nothing left in this chunk after stripping meta
        if (!accumulated) continue

        // Check for judge result embedded in the stream
        const judgeIdx = accumulated.indexOf('\n{"__judge__"')
        if (judgeIdx !== -1) {
          const tokens   = accumulated.slice(0, judgeIdx)
          const judgeStr = accumulated.slice(judgeIdx + 1)
          if (tokens) {
            setHistory(prev => prev.map(e =>
              e.id === entry.id ? { ...e, answer: e.answer + tokens } : e
            ))
          }
          try {
            const judgeData = JSON.parse(judgeStr)
            setHistory(prev => prev.map(e =>
              e.id === entry.id ? { ...e, verdict: judgeData.__judge__ } : e
            ))
          } catch {}
          accumulated = ''
          continue
        }

        // Flush answer tokens — skip whitespace-only keepalive pings
        const flushed = accumulated.replace(/ +$/, '')
        if (flushed) {
          setHistory(prev => prev.map(e =>
            e.id === entry.id ? { ...e, answer: e.answer + flushed } : e
          ))
        }
        accumulated = ''
      }
    } catch {
      setHistory(prev => prev.map(e =>
        e.id === entry.id
          ? { ...e, answer: '[Connection error — check if server is running]' }
          : e
      ))
    }

    setLoading(false)
    readerRef.current = null
  }, [dept, loading])

  return (
    <ChatContext.Provider value={{ history, loading, dept, setDept, askQuestion, clearChat, sessionId }}>
      {children}
    </ChatContext.Provider>
  )
}

export function useChat() {
  const ctx = useContext(ChatContext)
  if (!ctx) throw new Error('useChat must be used inside ChatProvider')
  return ctx
}
