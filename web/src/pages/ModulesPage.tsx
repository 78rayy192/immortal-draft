import { useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';
import { ThemeToggle } from '../components/ThemeToggle';

const MODULE_DETAILS = [
  {
    id: 'moderation',
    title: 'Модерация',
    description: [
      'Выдача предупреждений (/warn) и просмотр истории (/warnings).',
      'Команды /kick, /ban, /unban и /clear для модераторов.',
      'Включение модерации и поиск предупреждений по ID участника.',
      'Просмотр полного журнала действий модераторов.',
    ],
  },
  {
    id: 'greetings',
    title: 'Приветствие',
    description: [
      'Настройка приветственного сообщения в отдельном канале.',
      'Упоминание участника на месте {user}.',
      'Предпросмотр сообщения до сохранения.',
      'Включение/выключение модуля в один клик.',
    ],
  },
  {
    id: 'audit',
    title: 'Журнал',
    description: [
      'Логирование всех изменений настроек сервера.',
      'История предупреждений и действий модераторов.',
      'Фильтрация событий по типу действия.',
      'Уведомления в выбранном канале Discord.',
    ],
  },
  {
    id: 'tickets',
    title: 'Тикеты',
    description: [
      'Создание приватных каналов для обращений.',
      'Выбор категории для новых каналов.',
      'Фильтр открытых и закрытых обращений.',
      'Закрытие тикета с сайта или из Discord с удалением канала.',
    ],
  },
];

export function ModulesPage() {
  const { hash } = useLocation();

  useEffect(() => {
    if (hash) {
      const element = document.getElementById(hash.slice(1));
      if (element) {
        element.scrollIntoView({ behavior: 'smooth' });
      }
    }
  }, [hash]);

  return (
    <div style={{ padding: '40px', maxWidth: '800px', margin: '0 auto', color: 'var(--text)' }}>
      <div className="landing__actions">
        <Link className="btn btn--ghost" to="/">На главную</Link>
        <ThemeToggle />
      </div>
      <h1 style={{ marginTop: '24px' }}>Модули Immortal Draft</h1>
      <p style={{ marginBottom: '40px' }}>Что умеет бот и что можно настроить на сайте</p>

      <div style={{ display: 'flex', flexDirection: 'column', gap: '40px' }}>
        {MODULE_DETAILS.map((mod) => (
          <div key={mod.id} id={mod.id} style={{ padding: '20px', border: '1px solid #333', borderRadius: '8px' }}>
            <h2 style={{ marginTop: 0 }}>{mod.title}</h2>
            <ul style={{ lineHeight: '1.6' }}>
              {mod.description.map((item, i) => (
                <li key={i}>{item}</li>
              ))}
            </ul>
            <Link to="/dashboard" style={{ display: 'inline-block', marginTop: '10px', color: 'var(--accent, #E10600)' }}>
              Открыть дашборд →
            </Link>
          </div>
        ))}
      </div>
    </div>
  );
}
