import type { AuditEntry } from '../../api/client'

type AuditLogProps = {
  entries: AuditEntry[]
  state: 'idle' | 'loading' | 'ready' | 'error'
  error: string | null
  onRetry: () => void
  onOpenAll?: () => void
}

export const ACTION_LABELS: Record<string, string> = {
  'settings.updated': 'Настройки изменены',
  'warning.created': 'Предупреждение',
  'member.kicked': 'Кик',
  'member.banned': 'Бан',
  'member.unbanned': 'Разбан',
  'messages.cleared': 'Очистка сообщений',
  'ticket.opened': 'Тикет открыт',
  'ticket.closed': 'Тикет закрыт',
}

function formatDate(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function AuditLog({ entries, state, error, onRetry, onOpenAll }: AuditLogProps) {
  return (
    <section className="guild-panel audit">
      <div className="guild-panel__head">
        <div>
          <p className="guild-panel__eyebrow">Журнал</p>
          <h2>Последние изменения</h2>
        </div>
        <div className="audit__actions">
          {onOpenAll ? (
            <button type="button" className="btn btn--ghost btn--small" onClick={onOpenAll}>
              Весь журнал
            </button>
          ) : null}
          <button
            type="button"
            className={`btn btn--ghost btn--small${state === 'loading' ? ' is-busy' : ''}`}
            onClick={onRetry}
            disabled={state === 'loading'}
          >
            Обновить
          </button>
        </div>
      </div>

      {state === 'error' ? (
        <p className="audit__empty audit__empty--error">{error}</p>
      ) : state === 'loading' && entries.length === 0 ? (
        <p className="audit__empty">Загружаем журнал…</p>
      ) : entries.length === 0 ? (
        <p className="audit__empty">Изменений пока нет.</p>
      ) : (
        <ol className="audit__list">
          {entries.map((entry) => (
            <li key={entry.id} className="audit__item">
              <span
                className={`audit__badge audit__badge--${entry.action.split('.')[0]}`}
              >
                {ACTION_LABELS[entry.action] ?? entry.action}
              </span>
              <span className="audit__details">{entry.details}</span>
              <span className="audit__meta">
                {entry.actor} · {formatDate(entry.created_at)}
              </span>
            </li>
          ))}
        </ol>
      )}
    </section>
  )
}
