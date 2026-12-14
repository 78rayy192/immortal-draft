import { Link } from 'react-router-dom'
import { ModulesSection } from '../components/ModulesSection'
import { HowToConnect } from '../components/HowToConnect'
import { ThemeToggle } from '../components/ThemeToggle' // 1. Добавили импорт

const FEATURES = [
  {
    title: 'Статусы в реальном времени',
    text: 'Дашборд показывает, живы ли API и Discord-бот — без догадок.',
  },
  {
    title: 'Управление сервером',
    // 2. Убрали "на следующих неделях"
    text: 'Настройка модулей, модерация и журнал действий в удобном дашборде.',
  },
  {
    title: 'Discord-бот',
    text: 'Быстрые slash-команды вроде /ping и heartbeat в API.',
  },
  {
    title: 'Один стек на команду',
    text: 'Сайт, API и бот связаны по HTTP — каждый делает свою зону.',
  },
]

export function LandingPage() {
  return (
    <div className="landing">
      <div className="landing__glow" aria-hidden />

      <header className="landing__header">
        <Link className="landing__brand" to="/">
          <span className="landing__mark" aria-hidden />
          <span>Immortal Draft</span>
        </Link>
        {/* 3. Оборачиваем кнопки в контейнер для выравнивания */}
        <div style={{ display: 'flex', gap: '16px', alignItems: 'center' }}>
          <ThemeToggle /> {/* <--- 4. Вставили переключатель темы */}
          <Link className="btn btn--ghost" to="/dashboard">
            Дашборд
          </Link>
        </div>
      </header>

      <section className="landing__hero">
        <p className="landing__kicker">Discord · API · Dashboard</p>
        <h1 className="landing__title">Immortal Draft</h1>
        <p className="landing__lead">
          {/* 5. Переписали текст hero */}
          Готовая платформа для Discord-сервера: сайт, API и бот в одной связке.
          Модерация, приветствие, журнал и тикеты — всё в одном месте.
        </p>
        <div className="landing__cta">
          <Link className="btn btn--accent" to="/dashboard">
            Открыть дашборд
          </Link>
          <a className="btn btn--ghost" href="#features">
            Узнать возможности
          </a>
        </div>
      </section>

      <section className="landing__features" id="features">
        <div className="landing__features-head">
          <p className="landing__kicker">Возможности</p>
          {/* 6. Заменили заголовок */}
          <h2>Что умеет бот</h2> 
        </div>
        <div className="landing__grid">
          {FEATURES.map((item) => (
            <article key={item.title} className="landing__card">
              <h3>{item.title}</h3>
              <p>{item.text}</p>
            </article>
          ))}
        </div>
      </section>

      <ModulesSection />
      
      <HowToConnect />

      <footer className="landing__footer">
        <p>© {new Date().getFullYear()} Immortal Draft</p>
        {/* 7. Убрали "Неделя 1" */}
      </footer>
    </div>
  )
}