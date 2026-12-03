const INVITE_URL = import.meta.env.VITE_BOT_INVITE_URL as string | undefined

const STEPS = [
  {
    n: '1',
    title: 'Пригласите бота',
    text: 'Нажмите кнопку ниже и выберите сервер, где хотите использовать Immortal Draft.',
  },
  {
    n: '2',
    title: 'Выберите сервер',
    text: 'После добавления бота сервер появится в селекторе на дашборде автоматически.',
  },
  {
    n: '3',
    title: 'Настройте модули',
    text: 'Включите нужные модули, задайте каналы и текст приветствия — сохраните.',
  },
]

export function HowToConnect() {
  return (
    <section className="landing__connect" id="connect">
      <div className="landing__features-head">
        <p className="landing__kicker">Подключение</p>
        <h2>Как подключить бота</h2>
      </div>

      <ol className="landing__steps">
        {STEPS.map((s) => (
          <li key={s.n} className="landing__step">
            <span className="landing__step-num" aria-hidden>
              {s.n}
            </span>
            <div>
              <h3 className="landing__step-title">{s.title}</h3>
              <p className="landing__step-text">{s.text}</p>
            </div>
          </li>
        ))}
      </ol>

      <div className="landing__connect-cta">
        {INVITE_URL ? (
          // Если ссылка есть — показываем активную кнопку
          <a
            className="btn btn--accent"
            href={INVITE_URL}
            target="_blank"
            rel="noreferrer"
          >
            Пригласить бота
          </a>
        ) : (
          // Если ссылки нет — показываем неактивную кнопку и подпись
          <>
            <button className="btn btn--accent is-disabled" disabled>
              Пригласить бота
            </button>
            <span className="landing__connect-hint">
              Ссылка появится, когда тимлид добавит её в web/.env
            </span>
          </>
        )}
      </div>
    </section>
  )
}