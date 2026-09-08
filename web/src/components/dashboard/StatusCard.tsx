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
  loading: 'Loading…',
}

export function StatusCard({ title, tone, label, details = [] }: StatusCardProps) {
  return (
    <article className={`status-card status-card--${tone}`}>
      <header className="status-card__head">
        <h2>{title}</h2>
        <span className="status-card__pill">{TONE_TEXT[tone]}</span>
      </header>
      <p className="status-card__label">{label}</p>
      {details.length > 0 ? (
        <ul className="status-card__details">
          {details.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      ) : null}
    </article>
  )
}
