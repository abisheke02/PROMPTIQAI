import { useNavigate } from 'react-router-dom'
import ThemeToggle from './ThemeToggle'

export default function Layout({ children, title, showSecondaryActions = true }) {
  const navigate = useNavigate()
  const email = localStorage.getItem('email') || ''
  const role = localStorage.getItem('role') || ''

  const handleLogout = () => {
    localStorage.clear()
    navigate('/')
  }

  return (
    <div className='min-h-screen bg-app-bg text-app-text transition-colors duration-300'>
      {/* Header */}
      <div className='bg-app-card border-b border-app-border shadow-sm sticky top-0 z-20 transition-colors duration-300'>
        <div className='max-w-6xl mx-auto px-6 py-3 flex justify-between items-center'>
          <div className='flex items-center gap-3'>
            <div className='w-8 h-8 bg-blue-600 rounded-lg flex items-center justify-center shrink-0 shadow-lg shadow-blue-500/20'>
              <span className='text-white text-xs font-bold'>PQ</span>
            </div>
            <div>
              <span className='text-lg font-bold text-app-text'>PromptIQ</span>
              {title && <span className='ml-2 text-xs text-app-muted'>{title}</span>}
            </div>
          </div>

          <div className='flex items-center gap-4'>
            <div className='hidden md:flex items-center gap-2 pr-4 border-r border-app-border'>
              <span className='text-[10px] bg-green-500/10 text-green-500 px-2 py-0.5 rounded-full font-bold border border-green-500/20'>
                🔒 PRIVATE
              </span>
              <ThemeToggle />
            </div>

            <div className='flex items-center gap-3'>
              {showSecondaryActions && (
                <>
                   <button
                    onClick={() => navigate('/dashboard')}
                    className='text-xs text-app-muted hover:text-app-text px-3 py-1.5 rounded-lg border border-app-border hover:bg-app-bg transition-colors'
                  >
                    Dashboard
                  </button>
                  <button
                    onClick={() => navigate('/chat')}
                    className='text-xs bg-blue-600 text-white px-4 py-1.5 rounded-lg font-medium hover:bg-blue-700 transition-colors shadow-md shadow-blue-600/20'
                  >
                    Chat →
                  </button>
                  <button
                    onClick={() => navigate('/history')}
                    className='text-xs text-app-muted hover:text-app-text px-3 py-1.5 rounded-lg border border-app-border hover:bg-app-bg transition-colors'
                  >
                    Audit Log
                  </button>
                </>
              )}
              
              <div className='flex items-center gap-2 pl-1'>
                <div className='w-8 h-8 bg-blue-600/10 rounded-full flex items-center justify-center border border-blue-600/20'>
                  <span className='text-blue-600 text-xs font-bold'>{email[0]?.toUpperCase()}</span>
                </div>
                <div className='hidden sm:block text-right'>
                  <p className='text-[11px] font-bold text-app-text leading-tight'>{email.split('@')[0]}</p>
                  <p className='text-[10px] text-app-muted capitalize'>{role}</p>
                </div>
                <button 
                  onClick={handleLogout} 
                  className='text-[11px] font-medium text-app-muted hover:text-red-500 transition-colors ml-2'
                >
                  Exit
                </button>
              </div>
            </div>
          </div>
        </div>
      </div>

      <main>
        {children}
      </main>
    </div>
  )
}
