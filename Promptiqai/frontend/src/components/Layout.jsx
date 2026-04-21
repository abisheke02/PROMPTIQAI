import { useState } from 'react'
import { useNavigate, useLocation } from 'react-router-dom'
import ThemeToggle from './ThemeToggle'

const NAV = [
  { path: '/dashboard', label: 'Dashboard', icon: '▪', roles: ['analyst','manager','admin'] },
  { path: '/chat',      label: 'Chat',      icon: '▪', roles: ['analyst','manager','admin'] },
  { path: '/history',   label: 'Audit Log', icon: '▪', roles: ['analyst','manager','admin'] },
  { path: '/upload',    label: 'Upload',    icon: '▪', roles: ['manager','admin'] },
  { path: '/users',     label: 'Users',     icon: '▪', roles: ['admin'] },
  { path: '/settings',  label: 'Settings',  icon: '▪', roles: ['admin'] },
]

export default function Layout({ children, title }) {
  const navigate     = useNavigate()
  const location     = useLocation()
  const email        = localStorage.getItem('email') || ''
  const role         = localStorage.getItem('role')  || ''
  const [menuOpen, setMenuOpen] = useState(false)

  const handleLogout = () => {
    localStorage.clear()
    navigate('/')
  }

  const visibleNav = NAV.filter(n => n.roles.includes(role))

  return (
    <div className='min-h-screen bg-app-bg text-app-text transition-colors duration-300'>
      {/* Top bar */}
      <div className='bg-app-card border-b border-app-border shadow-sm sticky top-0 z-20'>
        <div className='max-w-screen-xl mx-auto px-4 h-14 flex items-center gap-3'>

          {/* Logo — shrink-0 so it never collapses */}
          <div className='flex items-center gap-2 shrink-0'>
            <div className='w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center shadow-lg shadow-blue-500/20'>
              <span className='text-white text-xs font-bold'>PQ</span>
            </div>
            <span className='text-base font-bold text-app-text hidden sm:block'>PromptIQ</span>
            {title && <span className='text-xs text-app-muted hidden lg:block'>{title}</span>}
          </div>

          {/* Nav — takes remaining space, scrollable on overflow */}
          <nav className='flex-1 flex items-center gap-0.5 overflow-x-auto no-scrollbar'>
            {visibleNav.map(n => (
              <button
                key={n.path}
                onClick={() => navigate(n.path)}
                className={`whitespace-nowrap text-xs px-3 py-1.5 rounded-lg font-medium transition-colors shrink-0 ${
                  location.pathname === n.path
                    ? 'bg-blue-600 text-white shadow-md shadow-blue-600/20'
                    : 'text-app-muted hover:text-app-text hover:bg-app-input'
                }`}
              >
                {n.label}
              </button>
            ))}
          </nav>

          {/* Right side — shrink-0 so nav never covers it */}
          <div className='flex items-center gap-2 shrink-0'>
            <span className='hidden lg:inline-flex text-[10px] items-center gap-1 bg-green-500/10 text-green-500 px-2 py-0.5 rounded-full font-bold border border-green-500/20 whitespace-nowrap'>
              🔒 PRIVATE
            </span>
            <ThemeToggle />

            {/* Avatar + info */}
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

        {/* Mobile nav row — scrollable */}
        <div className='md:hidden border-t border-app-border px-3 py-2 flex gap-1 overflow-x-auto no-scrollbar'>
          {visibleNav.map(n => (
            <button
              key={n.path}
              onClick={() => navigate(n.path)}
              className={`text-[10px] px-3 py-1.5 rounded-lg font-bold whitespace-nowrap transition-colors shrink-0 ${
                location.pathname === n.path
                  ? 'bg-blue-600 text-white'
                  : 'text-app-muted hover:text-app-text bg-app-input'
              }`}
            >
              {n.label}
            </button>
          ))}
        </div>
      </div>

      <main>{children}</main>
    </div>
  )
}
