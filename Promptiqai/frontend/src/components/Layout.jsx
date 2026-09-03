import { useNavigate, useLocation } from 'react-router-dom'
import ThemeToggle from './ThemeToggle'
import { useChat } from '../context/ChatContext'

const NAV_GROUPS = [
  {
    label: null,
    items: [
      { path: '/dashboard', label: 'Dashboard', icon: '📊', roles: ['analyst','manager','admin'] },
      { path: '/chat',      label: 'Chat',      icon: '💬', roles: ['analyst','manager','admin'] },
      { path: '/history',   label: 'Audit Log', icon: '📜', roles: ['analyst','manager','admin'] },
    ],
  },
  {
    label: 'AI Platform',
    items: [
      { path: '/agents',     label: 'Agents',     icon: '🤖', roles: ['manager','admin'] },
      { path: '/workflows',  label: 'Workflows',  icon: '🔀', roles: ['manager','admin'] },
      { path: '/industries', label: 'Industries', icon: '🏢', roles: ['manager','admin'] },
      { path: '/insights',   label: 'Insights',   icon: '📈', roles: ['manager','admin'] },
      { path: '/upload',     label: 'Upload',     icon: '📤', roles: ['manager','admin'] },
    ],
  },
  {
    label: 'Administration',
    items: [
      { path: '/identity',   label: 'Identity',   icon: '👤', roles: ['admin'] },
      { path: '/operations', label: 'Operations', icon: '🩺', roles: ['admin','manager'] },
      { path: '/tenant',     label: 'Tenant',     icon: '🏬', roles: ['admin'] },
      { path: '/users',      label: 'Users',      icon: '👥', roles: ['admin'] },
      { path: '/settings',   label: 'Settings',   icon: '🛠️', roles: ['admin'] },
    ],
  },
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

  const visibleGroups = NAV_GROUPS
    .map(g => ({ ...g, items: g.items.filter(n => n.roles.includes(role)) }))
    .filter(g => g.items.length > 0)
  const flatNav = visibleGroups.flatMap(g => g.items)

  const NavButton = ({ n, compact }) => (
    <button
      onClick={() => navigate(n.path)}
      className={`relative flex items-center gap-2.5 rounded-lg font-medium transition-colors shrink-0 ${
        compact ? 'text-[10px] px-3 py-1.5 whitespace-nowrap' : 'w-full text-xs px-3 py-2'
      } ${
        location.pathname === n.path
          ? 'bg-blue-600 text-white shadow-md shadow-blue-600/20'
          : 'text-app-muted hover:text-app-text hover:bg-app-input'
      }`}
    >
      <span className={compact ? 'text-xs' : 'text-sm'}>{n.icon}</span>
      <span className={compact ? '' : 'truncate'}>{n.label}</span>
      {n.path === '/chat' && chatLoading && location.pathname !== '/chat' && (
        <span className='absolute top-1 right-1.5 w-2 h-2 bg-blue-500 rounded-full animate-ping'/>
      )}
    </button>
  )

  return (
    <div className='min-h-screen flex bg-app-bg text-app-text transition-colors duration-300'>

      {/* Global processing bar — visible on ALL pages when AI is thinking */}
      {chatLoading && (
        <div className='fixed top-0 left-0 w-full z-50 h-0.5 bg-app-border overflow-hidden'>
          <div className='h-full bg-blue-500 animate-pulse' style={{width:'100%', animation:'progress 1.5s ease-in-out infinite'}}/>
        </div>
      )}

      {/* Sidebar (desktop) */}
      <aside className='hidden md:flex md:w-64 shrink-0 flex-col bg-app-card border-r border-app-border h-screen sticky top-0'>
        <div className='flex items-center gap-2.5 px-5 h-16 border-b border-app-border shrink-0'>
          <div className='w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center shadow-lg shadow-blue-500/20 shrink-0'>
            <span className='text-white text-xs font-bold'>EI</span>
          </div>
          <div className='leading-tight min-w-0'>
            <p className='text-sm font-bold text-app-text truncate'>EnterpriseIQ</p>
            <p className='text-[10px] text-app-muted truncate'>Enterprise AI Platform</p>
          </div>
        </div>

        <nav className='flex-1 overflow-y-auto py-4 px-3 space-y-6'>
          {visibleGroups.map((g, gi) => (
            <div key={gi}>
              {g.label && (
                <p className='px-3 mb-1.5 text-[10px] font-bold text-app-muted uppercase tracking-widest'>{g.label}</p>
              )}
              <div className='space-y-0.5'>
                {g.items.map(n => <NavButton key={n.path} n={n} />)}
              </div>
            </div>
          ))}
        </nav>

        <div className='border-t border-app-border p-3 space-y-2.5 shrink-0'>
          {chatLoading && (
            <div className='flex items-center gap-1.5 text-[10px] font-bold text-blue-500 bg-blue-500/10 border border-blue-500/20 px-2.5 py-1.5 rounded-full justify-center'>
              <span className='flex gap-0.5'>
                {[0,1,2].map(i => (
                  <span key={i} className='w-1 h-1 bg-blue-500 rounded-full animate-bounce'
                    style={{animationDelay:`${i*150}ms`}}/>
                ))}
              </span>
              AI Processing
            </div>
          )}
          <div className='flex items-center justify-between px-1'>
            <span className='text-[10px] items-center gap-1 bg-green-500/10 text-green-500 px-2 py-0.5 rounded-full font-bold border border-green-500/20 inline-flex'>
              🔒 PRIVATE
            </span>
            <ThemeToggle />
          </div>
          <div className='flex items-center gap-2 pt-2.5 border-t border-app-border'>
            <div className='w-7 h-7 bg-blue-600/10 rounded-full flex items-center justify-center border border-blue-600/20 shrink-0'>
              <span className='text-blue-600 text-[10px] font-bold'>{email[0]?.toUpperCase()}</span>
            </div>
            <div className='flex-1 min-w-0'>
              <p className='text-[11px] font-bold text-app-text leading-tight truncate'>{email.split('@')[0]}</p>
              <p className='text-[10px] text-app-muted capitalize'>{role}</p>
            </div>
            <button
              onClick={handleLogout}
              className='text-[11px] font-medium text-app-muted hover:text-red-500 transition-colors shrink-0'
            >
              Exit
            </button>
          </div>
        </div>
      </aside>

      {/* Content column */}
      <div className='flex-1 flex flex-col min-w-0'>

        {/* Mobile top bar + horizontal nav */}
        <div className='md:hidden bg-app-card border-b border-app-border sticky top-0 z-20'>
          <div className='px-4 h-14 flex items-center gap-3'>
            <div className='w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center shrink-0'>
              <span className='text-white text-xs font-bold'>EI</span>
            </div>
            <span className='text-base font-bold text-app-text flex-1 truncate'>EnterpriseIQ</span>
            <ThemeToggle />
            <button onClick={handleLogout} className='text-[11px] font-medium text-app-muted hover:text-red-500 transition-colors'>
              Exit
            </button>
          </div>
          <div className='border-t border-app-border px-3 py-2 flex gap-1 overflow-x-auto no-scrollbar'>
            {flatNav.map(n => <NavButton key={n.path} n={n} compact />)}
          </div>
        </div>

        <main className='flex-1 min-w-0'>{children}</main>
      </div>
    </div>
  )
}
