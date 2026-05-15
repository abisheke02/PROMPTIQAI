import { useEffect } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { ChatProvider } from './context/ChatContext'
import Login     from './pages/Login'
import Chat      from './pages/Chat'
import History   from './pages/History'
import Dashboard from './pages/Dashboard'
import Upload    from './pages/Upload'
import Users     from './pages/Users'
import Settings  from './pages/Settings'
import Insights  from './pages/Insights'

function ProtectedRoute({ children, roles }) {
  const token = localStorage.getItem('token')
  const role  = localStorage.getItem('role')
  if (!token) return <Navigate to='/' replace />
  if (roles && !roles.includes(role)) return <Navigate to='/dashboard' replace />
  return children
}

export default function App() {
  useEffect(() => {
    const savedTheme = localStorage.getItem('theme') || 'light'
    document.documentElement.setAttribute('data-theme', savedTheme)
  }, [])

  return (
    <BrowserRouter>
      <ChatProvider>
        <Routes>
          <Route path='/'          element={<Login />} />
          <Route path='/dashboard' element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
          <Route path='/chat'      element={<ProtectedRoute><Chat /></ProtectedRoute>} />
          <Route path='/history'   element={<ProtectedRoute><History /></ProtectedRoute>} />
          <Route path='/insights'  element={<ProtectedRoute roles={['manager','admin']}><Insights /></ProtectedRoute>} />
          <Route path='/upload'    element={<ProtectedRoute roles={['manager','admin']}><Upload /></ProtectedRoute>} />
          <Route path='/users'     element={<ProtectedRoute roles={['admin']}><Users /></ProtectedRoute>} />
          <Route path='/settings'  element={<ProtectedRoute roles={['admin']}><Settings /></ProtectedRoute>} />
        </Routes>
      </ChatProvider>
    </BrowserRouter>
  )
}
