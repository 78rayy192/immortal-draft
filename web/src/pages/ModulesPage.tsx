import { useEffect } from 'react';
import { Link, useLocation } from 'react-router-dom';

// Данные для страницы. Текст можно подредактировать под себя.
const MODULE_DETAILS = [
  {
    id: 'moderation',
    title: 'Модерация',
    description: [
      'Выдача предупреждений (/warn) и просмотр истории (/warnings).',
      'Автоматические муты при достижении лимита нарушений.',
      'Настройка прав доступа для модераторов на сайте.',
      'Просмотр полного журнала действий модераторов.',
    ],
  },
  {
    id: 'greetings',
    title: 'Приветствие',
    description: [
      'Настройка приветственного сообщения в отдельном канале.',
      'Подстановка имени пользователя (@username) в текст.',
      'Возможность прикрепить картинку или GIF к приветствию.',
      'Включение/выключение модуля в один клик.',
    ],
  },
  {
    id: 'audit',
    title: 'Журнал',
    description: [
      'Логирование всех изменений настроек сервера.',
      'История выдачи и снятия предупреждений.',
      'Фильтрация событий по типу и пользователю.',
      'Экспорт логов для отчетности.',
    ],
  },
  {
    id: 'tickets',
    title: 'Тикеты',
    description: [
      'Создание приватных каналов для обращений.',
      'Назначение ответственных за тикеты.',
      'Уведомления администрации о новых запросах.',
      'Автоматическое закрытие неактивных тикетов.',
    ],
  },
];

export function ModulesPage() {
  const { hash } = useLocation();

  // Хук для прокрутки к нужному блоку при переходе по ссылке (например, /modules#moderation)
  useEffect(() => {
    if (hash) {
      const element = document.querySelector(hash);
      if (element) {
        element.scrollIntoView({ behavior: 'smooth' });
      }
    }
  }, [hash]);

  return (
    <div style={{ padding: '40px', maxWidth: '800px', margin: '0 auto', color: 'var(--text)' }}>
      <h1>Модули Immortal Draft</h1>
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