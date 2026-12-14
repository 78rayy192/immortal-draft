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

export function formatWhen(value: string | null | undefined) {
  if (!value) return '—'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}
