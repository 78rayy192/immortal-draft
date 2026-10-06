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
  const hasInvite = Boolean(INVITE_URL)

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
        <a
          className={`btn btn--accent${hasInvite ? '' : ' is-disabled'}`}
          href={INVITE_URL || undefined}
          aria-disabled={!hasInvite}
          onClick={(e) => {
            if (!hasInvite) e.preventDefault()
          }}
        >
          Пригласить бота
        </a>
        {!hasInvite && (
          <p className="landing__connect-hint">
            Ссылка на приглашение появится позже
          </p>
        )}
      </div>
    </section>
  )
}