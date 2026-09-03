import { useEffect } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { ChatProvider } from './context/ChatContext'
import Landing   from './pages/Landing'
import Login     from './pages/Login'
import Chat      from './pages/Chat'
import History   from './pages/History'
import Dashboard from './pages/Dashboard'
import Upload    from './pages/Upload'
import Users     from './pages/Users'
import Settings  from './pages/Settings'
import Insights  from './pages/Insights'
import Agents    from './pages/Agents'
import Workflows from './pages/Workflows'
import Industries from './pages/Industries'
import Identity  from './pages/Identity'
import Operations from './pages/Operations'
import TenantSettings from './pages/TenantSettings'

function ProtectedRoute({ children, roles }) {
  const token = localStorage.getItem('token')
  const role  = localStorage.getItem('role')
  if (!token) return <Navigate to='/login' replace />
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
          <Route path='/'          element={<Landing />} />
          <Route path='/login'     element={<Login />} />
          <Route path='/dashboard' element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
          <Route path='/chat'      element={<ProtectedRoute><Chat /></ProtectedRoute>} />
          <Route path='/history'   element={<ProtectedRoute><History /></ProtectedRoute>} />
          <Route path='/insights'  element={<ProtectedRoute roles={['manager','admin']}><Insights /></ProtectedRoute>} />
          <Route path='/agents'    element={<ProtectedRoute roles={['manager','admin']}><Agents /></ProtectedRoute>} />
          <Route path='/workflows' element={<ProtectedRoute roles={['manager','admin']}><Workflows /></ProtectedRoute>} />
          <Route path='/industries' element={<ProtectedRoute roles={['manager','admin']}><Industries /></ProtectedRoute>} />
          <Route path='/upload'    element={<ProtectedRoute roles={['manager','admin']}><Upload /></ProtectedRoute>} />
          <Route path='/identity'  element={<ProtectedRoute roles={['admin']}><Identity /></ProtectedRoute>} />
          <Route path='/operations' element={<ProtectedRoute roles={['admin','manager']}><Operations /></ProtectedRoute>} />
          <Route path='/tenant'    element={<ProtectedRoute roles={['admin']}><TenantSettings /></ProtectedRoute>} />
          <Route path='/users'     element={<ProtectedRoute roles={['admin']}><Users /></ProtectedRoute>} />
          <Route path='/settings'  element={<ProtectedRoute roles={['admin']}><Settings /></ProtectedRoute>} />
        </Routes>
      </ChatProvider>
    </BrowserRouter>
  )
}
