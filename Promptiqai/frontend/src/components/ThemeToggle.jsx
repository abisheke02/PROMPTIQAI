import { useState, useEffect } from 'react'

export default function ThemeToggle() {
  const [theme, setTheme] = useState(localStorage.getItem('theme') || 'light')

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme)
    localStorage.setItem('theme', theme)
  }, [theme])

  const themes = [
    { id: 'light', icon: '☀️', label: 'Light' },
    { id: 'dark', icon: '🌙', label: 'Dark' },
    { id: 'night', icon: '🌑', label: 'Night' }
  ]

  return (
    <div className='flex items-center gap-1 bg-app-input p-1 rounded-lg border border-app-border'>
      {themes.map(t => (
        <button
          key={t.id}
          onClick={() => setTheme(t.id)}
          title={t.label}
          className={`w-8 h-8 flex items-center justify-center rounded-md transition-all ${
            theme === t.id 
              ? 'bg-blue-600 text-white shadow-sm' 
              : 'text-app-muted hover:bg-app-bg'
          }`}
        >
          <span className='text-sm'>{t.icon}</span>
        </button>
      ))}
    </div>
  )
}
