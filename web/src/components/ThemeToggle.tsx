import { useState } from 'react'

type Theme = 'light' | 'dark'

export function ThemeToggle() {
  const [theme, setTheme] = useState<Theme>(() =>
    document.documentElement.dataset.theme === 'light' ? 'light' : 'dark',
  )

  function toggle() {
    const next = theme === 'dark' ? 'light' : 'dark'
    document.documentElement.dataset.theme = next
    localStorage.setItem('id-theme', next)
    setTheme(next)
  }

  return (
    <button onClick={toggle} className="btn btn--ghost" type="button" aria-label="Сменить тему">
      {theme === 'dark' ? 'Светлая' : 'Тёмная'}
    </button>
  )
}
