import { useEffect, useState } from 'react';

type Theme = 'light' | 'dark';

export function ThemeToggle() {
  // Инициализация: читаем из localStorage, по умолчанию 'dark' (как в ТЗ)
  const [theme, setTheme] = useState<Theme>(() => {
    const saved = localStorage.getItem('id-theme');
    return (saved as Theme) || 'dark';
  });

  // Применяем тему к HTML-тегу при каждом изменении
  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme);
    localStorage.setItem('id-theme', theme);
  }, [theme]);

  const toggleTheme = () => {
    setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'));
  };

  return (
    <button onClick={toggleTheme} className="toggle" type="button">
      {theme === 'dark' ? '🌞 Светлая' : '🌙 Тёмная'}
    </button>
  );
}