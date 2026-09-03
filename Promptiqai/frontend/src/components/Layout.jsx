import { useNavigate, useLocation } from 'react-router-dom'
import ThemeToggle from './ThemeToggle'
import { useChat } from '../context/ChatContext'

const NAV = [
  { path: '/dashboard', label: 'Dashboard', roles: ['analyst','manager','admin'] },
  { path: '/chat',      label: 'Chat',      roles: ['analyst','manager','admin'] },
  { path: '/agents',    label: 'Agents',    roles: ['manager','admin'] },
  { path: '/workflows', label: 'Workflows', roles: ['manager','admin'] },
  { path: '/industries', label: 'Industries', roles: ['manager','admin'] },
  { path: '/history',   label: 'Audit Log', roles: ['analyst','manager','admin'] },
  { path: '/insights',  label: 'Insights',  roles: ['manager','admin'] },
  { path: '/identity',  label: 'Identity',  roles: ['admin'] },
  { path: '/operations', label: 'Operations', roles: ['admin','manager'] },
  { path: '/tenant',    label: 'Tenant',    roles: ['admin'] },
  { path: '/upload',    label: 'Upload',    roles: ['manager','admin'] },
  { path: '/users',     label: 'Users',     roles: ['admin'] },
  { path: '/settings',  label: 'Settings',  roles: ['admin'] },
]

export default function Layout({ children }) {
  const navigate = useNavigate()
  const location = useLocation()
  const email    = localStorage.getItem('email') || ''
  const role     = localStorage.getItem('role')  || ''

  // Chat loading state — safe to call even outside chat page
  let chatLoading = false
  try { chatLoading = useChat().loading } catch {}

  const handleLogout = () => {
    localStorage.clear()
    navigate('/login')
  }

  const visibleNav = NAV.filter(n => n.roles.includes(role))

  return (
    <div className='min-h-screen bg-app-bg text-app-text transition-colors duration-300'>

      {/* Global processing bar — visible on ALL pages when AI is thinking */}
      {chatLoading && (
        <div className='fixed top-0 left-0 w-full z-50 h-0.5 bg-app-border overflow-hidden'>
          <div className='h-full bg-blue-500 animate-pulse' style={{width:'100%', animation:'progress 1.5s ease-in-out infinite'}}/>
        </div>
      )}

      {/* Top bar */}
      <div className='bg-app-card border-b border-app-border shadow-sm sticky top-0 z-20'>
        <div className='max-w-screen-xl mx-auto px-4 h-14 flex items-center gap-3'>

          {/* Logo */}
          <div className='flex items-center gap-2 shrink-0'>
            <div className='w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center shadow-lg shadow-blue-500/20'>
              <span className='text-white text-xs font-bold'>EI</span>
            </div>
            <span className='text-base font-bold text-app-text hidden sm:block'>EnterpriseIQ</span>
          </div>

          {/* Nav */}
          <nav className='flex-1 flex items-center gap-0.5 overflow-x-auto no-scrollbar'>
            {visibleNav.map(n => (
              <button
                key={n.path}
                onClick={() => navigate(n.path)}
                className={`relative whitespace-nowrap text-xs px-3 py-1.5 rounded-lg font-medium transition-colors shrink-0 ${
                  location.pathname === n.path
                    ? 'bg-blue-600 text-white shadow-md shadow-blue-600/20'
                    : 'text-app-muted hover:text-app-text hover:bg-app-input'
                }`}
              >
                {n.label}
                {/* Pulsing dot on Chat tab when AI is processing */}
                {n.path === '/chat' && chatLoading && location.pathname !== '/chat' && (
                  <span className='absolute -top-0.5 -right-0.5 w-2 h-2 bg-blue-500 rounded-full animate-ping'/>
                )}
              </button>
            ))}
          </nav>

          {/* Right side */}
          <div className='flex items-center gap-2 shrink-0'>
            {/* AI processing badge — visible on all pages */}
            {chatLoading && (
              <div className='hidden sm:flex items-center gap-1.5 text-[10px] font-bold text-blue-500 bg-blue-500/10 border border-blue-500/20 px-2.5 py-1 rounded-full'>
                <span className='flex gap-0.5'>
                  {[0,1,2].map(i => (
                    <span key={i} className='w-1 h-1 bg-blue-500 rounded-full animate-bounce'
                      style={{animationDelay:`${i*150}ms`}}/>
                  ))}
                </span>
                AI Processing
              </div>
            )}

            <span className='hidden lg:inline-flex text-[10px] items-center gap-1 bg-green-500/10 text-green-500 px-2 py-0.5 rounded-full font-bold border border-green-500/20 whitespace-nowrap'>
              🔒 PRIVATE
            </span>
            <ThemeToggle />

            {/* Avatar */}
            <div className='flex items-center gap-2 pl-2 border-l border-app-border'>
              <div className='w-7 h-7 bg-blue-600/10 rounded-full flex items-center justify-center border border-blue-600/20 shrink-0'>
                <span className='text-blue-600 text-[10px] font-bold'>{email[0]?.toUpperCase()}</span>
              </div>
              <div className='hidden md:block'>
                <p className='text-[11px] font-bold text-app-text leading-tight'>{email.split('@')[0]}</p>
                <p className='text-[10px] text-app-muted capitalize'>{role}</p>
              </div>
              <button
                onClick={handleLogout}
                className='text-[11px] font-medium text-app-muted hover:text-red-500 transition-colors ml-1'
              >
                Exit
              </button>
            </div>
          </div>
        </div>

        {/* Mobile nav */}
        <div className='md:hidden border-t border-app-border px-3 py-2 flex gap-1 overflow-x-auto no-scrollbar'>
          {visibleNav.map(n => (
            <button
              key={n.path}
              onClick={() => navigate(n.path)}
              className={`relative text-[10px] px-3 py-1.5 rounded-lg font-bold whitespace-nowrap transition-colors shrink-0 ${
                location.pathname === n.path
                  ? 'bg-blue-600 text-white'
                  : 'text-app-muted hover:text-app-text bg-app-input'
              }`}
            >
              {n.label}
              {n.path === '/chat' && chatLoading && location.pathname !== '/chat' && (
                <span className='absolute -top-0.5 -right-0.5 w-2 h-2 bg-blue-500 rounded-full animate-ping'/>
              )}
            </button>
          ))}
        </div>
      </div>

      <main>{children}</main>
    </div>
  )
}
