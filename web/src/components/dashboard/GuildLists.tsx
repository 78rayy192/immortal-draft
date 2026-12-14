import { useCallback, useState } from 'react'
import {
  closeTicket,
  describeApiError,
  fetchAuditPage,
  fetchMembers,
  fetchTickets,
  fetchWarnings,
  type MemberRow,
  type TicketRow,
  type WarningRow,
} from '../../api/client'
import { ACTION_LABELS } from './AuditLog'
import { DataSection, formatWhen } from './DataSection'

const ACTIONS = [
  { value: '', label: 'Все действия' },
  { value: 'settings.updated', label: 'Настройки изменены' },
  { value: 'warning.created', label: 'Предупреждение' },
  { value: 'member.kicked', label: 'Кик' },
  { value: 'member.banned', label: 'Бан' },
  { value: 'member.unbanned', label: 'Разбан' },
  { value: 'messages.cleared', label: 'Очистка сообщений' },
  { value: 'ticket.opened', label: 'Тикет открыт' },
  { value: 'ticket.closed', label: 'Тикет закрыт' },
]

type GuildIdProps = {
  guildId: string
}

export function WarningsPanel({ guildId }: GuildIdProps) {
  const [draft, setDraft] = useState('')
  const [userId, setUserId] = useState('')

  const load = useCallback(
    (offset: number, limit: number) =>
      fetchWarnings(guildId, { offset, limit, userId: userId || undefined }),
    [guildId, userId],
  )

  return (
    <DataSection<WarningRow>
      guildId={guildId}
      title="Предупреждения"
      eyebrow="Модерация"
      emptyText="Предупреждений пока нет."
      filterKey={userId}
      load={load}
      rowKey={(row) => String(row.id)}
      toolbar={
        <form
          className="filters"
          onSubmit={(event) => {
            event.preventDefault()
            setUserId(draft.trim())
          }}
        >
          <label className="field filters__field">
            <span className="field__label">ID пользователя</span>
            <input
              className="field__input"
              value={draft}
              inputMode="numeric"
              placeholder="Точное совпадение, можно пустым"
              onChange={(event) => setDraft(event.target.value)}
            />
          </label>
          <button type="submit" className="btn btn--ghost btn--small">
            Найти
          </button>
        </form>
      }
      columns={[
        { key: 'user', label: 'Участник', render: (row) => row.user_name || row.user_id },
        { key: 'reason', label: 'Причина', render: (row) => row.reason },
        { key: 'mod', label: 'Модератор', render: (row) => row.moderator_id },
        { key: 'date', label: 'Дата', render: (row) => formatWhen(row.created_at) },
      ]}
    />
  )
}

export function MembersPanel({ guildId }: GuildIdProps) {
  const [draft, setDraft] = useState('')
  const [query, setQuery] = useState('')

  const load = useCallback(
    (offset: number, limit: number) =>
      fetchMembers(guildId, { offset, limit, q: query || undefined }),
    [guildId, query],
  )

  return (
    <DataSection<MemberRow>
      guildId={guildId}
      title="Участники"
      eyebrow="Сервер"
      emptyText="Участников пока нет."
      filterKey={query}
      load={load}
      rowKey={(row) => row.user_id}
      toolbar={
        <form
          className="filters"
          onSubmit={(event) => {
            event.preventDefault()
            setQuery(draft.trim())
          }}
        >
          <label className="field filters__field">
            <span className="field__label">Имя</span>
            <input
              className="field__input"
              value={draft}
              placeholder="Часть ника"
              onChange={(event) => setDraft(event.target.value)}
            />
          </label>
          <button type="submit" className="btn btn--ghost btn--small">
            Найти
          </button>
        </form>
      }
      columns={[
        { key: 'name', label: 'Имя', render: (row) => row.user_name },
        { key: 'id', label: 'ID', render: (row) => row.user_id },
        { key: 'joined', label: 'Вход', render: (row) => formatWhen(row.joined_at) },
        {
          key: 'warns',
          label: 'Предупреждения',
          render: (row) => String(row.warning_count ?? 0),
        },
      ]}
    />
  )
}

export function JournalPanel({ guildId }: GuildIdProps) {
  const [action, setAction] = useState('')

  const load = useCallback(
    (offset: number, limit: number) =>
      fetchAuditPage(guildId, { offset, limit, action: action || undefined }),
    [guildId, action],
  )

  return (
    <DataSection
      guildId={guildId}
      title="Журнал"
      eyebrow="История"
      emptyText="Записей пока нет."
      filterKey={action}
      load={load}
      rowKey={(row) => String(row.id)}
      toolbar={
        <label className="field filters__field">
          <span className="field__label">Тип действия</span>
          <select
            className="field__input"
            value={action}
            onChange={(event) => setAction(event.target.value)}
          >
            {ACTIONS.map((item) => (
              <option key={item.value || 'all'} value={item.value}>
                {item.label}
              </option>
            ))}
          </select>
        </label>
      }
      columns={[
        { key: 'date', label: 'Дата', render: (row) => formatWhen(row.created_at) },
        {
          key: 'action',
          label: 'Действие',
          render: (row) => ACTION_LABELS[row.action] ?? row.action,
        },
        { key: 'details', label: 'Детали', render: (row) => row.details },
        { key: 'actor', label: 'Кто', render: (row) => row.actor },
      ]}
    />
  )
}

export function TicketsPanel({ guildId }: GuildIdProps) {
  const [status, setStatus] = useState('')
  const [closingId, setClosingId] = useState<number | null>(null)
  const [closeError, setCloseError] = useState<string | null>(null)
  const [revision, setRevision] = useState(0)

  const load = useCallback(
    (offset: number, limit: number) =>
      fetchTickets(guildId, { offset, limit, status: status || undefined }),
    [guildId, status],
  )

  async function handleClose(ticketId: number) {
    setClosingId(ticketId)
    setCloseError(null)
    try {
      await closeTicket(guildId, ticketId)
      setRevision((value) => value + 1)
    } catch (error) {
      setCloseError(describeApiError(error))
    } finally {
      setClosingId(null)
    }
  }

  return (
    <div className="tickets-wrap">
      {closeError ? (
        <p className="data-section__empty data-section__empty--error">{closeError}</p>
      ) : null}
      <DataSection<TicketRow>
        guildId={guildId}
        title="Тикеты"
        eyebrow="Обращения"
        emptyText="Тикетов пока нет."
        filterKey={`${status}:${revision}`}
        load={load}
        rowKey={(row) => String(row.id)}
        toolbar={
          <label className="field filters__field">
            <span className="field__label">Статус</span>
            <select
              className="field__input"
              value={status}
              onChange={(event) => setStatus(event.target.value)}
            >
              <option value="">Все</option>
              <option value="open">Открытые</option>
              <option value="closed">Закрытые</option>
            </select>
          </label>
        }
        columns={[
          { key: 'subject', label: 'Тема', render: (row) => row.subject },
          {
            key: 'author',
            label: 'Автор',
            render: (row) => row.user_name || row.user_id,
          },
          {
            key: 'status',
            label: 'Статус',
            render: (row) => (row.status === 'open' ? 'Открыт' : 'Закрыт'),
          },
          { key: 'date', label: 'Дата', render: (row) => formatWhen(row.created_at) },
          {
            key: 'close',
            label: '',
            render: (row) =>
              row.status === 'open' ? (
                <button
                  type="button"
                  className={`btn btn--ghost btn--small${closingId === row.id ? ' is-busy' : ''}`}
                  disabled={closingId !== null}
                  onClick={() => void handleClose(row.id)}
                >
                  {closingId === row.id ? 'Закрываю…' : 'Закрыть'}
                </button>
              ) : (
                '—'
              ),
          },
        ]}
      />
    </div>
  )
}
