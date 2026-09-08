import { Link } from 'react-router-dom'

/** Временная заглушка главной — лендинг делает Мадина. */
export function HomePage() {
  return (
    <main className="home-stub">
      <p className="home-stub__brand">Immortal Draft</p>
      <h1>Сайт поднят</h1>
      <p className="muted">
        Лендинг — зона Мадины. Дашборд Влада уже доступен по ссылке ниже.
      </p>
      <Link className="btn btn--accent" to="/dashboard">
        Дашборд
      </Link>
    </main>
  )
}
