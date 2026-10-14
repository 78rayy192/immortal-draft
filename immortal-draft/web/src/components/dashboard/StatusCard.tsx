type StatusTone = 'ok' | 'bad' | 'unknown' | 'loading'

type StatusCardProps = {
  title: string
  tone: StatusTone
  label: string
  details?: string[]
}

const TONE_TEXT: Record<StatusTone, string> = {
  ok: 'Online',
  bad: 'Offline',
  unknown: 'Unknown',
  loading: 'Loading',
}

export function StatusCard({ title, tone, label, details = [] }: StatusCardProps) {
  return (
    <article className={`status-card status-card--${tone}`}>
      <header className="status-card__head">
        <div className="status-card__title-row">
          <span className={`status-card__dot status-card__dot--${tone}`} aria-hidden />
          <h2>{title}</h2>
        </div>
        <span className="status-card__pill">{TONE_TEXT[tone]}</span>
      </header>
      <p className="status-card__label">{label}</p>
      {details.length > 0 ? (
        <dl className="status-card__meta">
          {details.map((line) => {
            const [key, ...rest] = line.split(': ')
            const value = rest.length ? rest.join(': ') : null
            return (
              <div key={line} className="status-card__meta-row">
                <dt>{value ? key : 'info'}</dt>
                <dd>{value ?? key}</dd>
              </div>
            )
          })}
        </dl>
      ) : null}
    </article>
  )
}
