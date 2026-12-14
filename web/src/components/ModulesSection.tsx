import { ModuleCard } from './ModuleCard'

const MODULES = [
  {
    id: 'moderation',
    icon: '🛡️',
    title: 'Модерация',
    text: 'Предупреждения через /warn и /warnings. История нарушений хранится в базе.',
  },
  {
    id: 'greetings',
    icon: '👋',
    title: 'Приветствие',
    text: 'Бот встречает новых участников в выбранном канале с настраиваемым текстом.',
  },
  {
    id: 'audit',
    icon: '📋',
    title: 'Журнал',
    text: 'Все изменения настроек и предупреждения — с датой, автором и деталями.',
  },
  {
    id: 'tickets',
    icon: '🎫',
    title: 'Тикеты',
    text: 'Система обращений к администрации сервера. Помогает не терять запросы и быстро отвечать.',
  },
]

export function ModulesSection() {
  return (
    <section className="landing__modules" id="modules">
      <div className="landing__features-head">
        <p className="landing__kicker">Модули</p>
        <h2>Что умеет бот</h2>
        <p className="landing__modules-lead">
          Модули включаются и настраиваются в дашборде для каждого сервера отдельно.
        </p>
      </div>

      <div className="landing__modules-grid">
        {MODULES.map((m) => (
          <ModuleCard key={m.id} {...m} />
        ))}
      </div>
    </section>
  )
}
