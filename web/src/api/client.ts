const API_BASE = import.meta.env.VITE_API_URL ?? ''

export type HealthResponse = {
  ok: boolean
}

export type BotStatusResponse = {
  online?: boolean
  status?: string
  last_heartbeat?: string | null
  guild_count?: number
  latency_ms?: number | null
}

export type Guild = {
  id: string | number
  name: string
  member_count?: number
}

export type GuildsResponse = Guild[] | { guilds: Guild[] }

export type GuildSettings = {
  guild_id: string
  moderation_enabled: boolean
  welcome_enabled: boolean
  welcome_channel_id: string | null
  welcome_message: string
  log_channel_id: string | null
  tickets_enabled?: boolean
  ticket_category_id?: string | null
  updated_at: string | null
}

export type GuildSettingsInput = Omit<GuildSettings, 'guild_id' | 'updated_at'>

export type AuditEntry = {
  id: number
  action: string
  details: string
  actor: string
  created_at: string
}

export type WarningRow = {
  id: number
  guild_id: string
  user_id: string
  user_name: string
  moderator_id: string
  reason: string
  created_at: string | null
}

export type MemberRow = {
  user_id: string
  user_name: string
  joined_at: string | null
  warning_count: number
}

export type TicketRow = {
  id: number
  guild_id: string
  user_id: string
  user_name: string
  subject: string
  status: 'open' | 'closed' | string
  channel_id: string | null
  created_at: string | null
  closed_at: string | null
  closed_by: string | null
}

export type Page<T> = {
  items: T[]
  total: number
  limit: number
  offset: number
  totalKnown: boolean
}

export type AuthConfig = {
  required: boolean
  login_url: string | null
}

export type Me = {
  id: string
  username: string
  avatar: string | null
}

export class ApiUnavailableError extends Error {
  constructor(message = 'API недоступен') {
    super(message)
    this.name = 'ApiUnavailableError'
  }
}

export class ApiError extends Error {
  status: number
  detail: unknown

  constructor(status: number, detail: unknown) {
    super(`API ответил ${status}`)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

type RequestOptions = {
  method?: 'GET' | 'PUT' | 'POST'
  body?: unknown
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body } = options
  let response: Response

  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      credentials: 'include',
      headers: {
        Accept: 'application/json',
        ...(body !== undefined ? { 'Content-Type': 'application/json' } : {}),
      },
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  } catch {
    throw new ApiUnavailableError()
  }

  if (!response.ok) {
    let detail: unknown = null
    try {
      detail = ((await response.json()) as { detail?: unknown }).detail ?? null
    } catch {
      detail = null
    }
    throw new ApiError(response.status, detail)
  }

  return (await response.json()) as T
}

export function fetchHealth() {
  return request<HealthResponse>('/api/health')
}

export function fetchBotStatus() {
  return request<BotStatusResponse>('/api/status')
}

export async function fetchGuilds(): Promise<Guild[]> {
  const data = await request<GuildsResponse>('/api/guilds')
  return Array.isArray(data) ? data : (data.guilds ?? [])
}

export function fetchSettings(guildId: string) {
  return request<GuildSettings>(
    `/api/guilds/${encodeURIComponent(guildId)}/settings`,
  )
}

export function saveSettings(guildId: string, input: GuildSettingsInput) {
  return request<GuildSettings>(
    `/api/guilds/${encodeURIComponent(guildId)}/settings`,
    { method: 'PUT', body: input },
  )
}

export async function fetchAudit(guildId: string, limit = 20): Promise<AuditEntry[]> {
  const page = await fetchAuditPage(guildId, { limit, offset: 0 })
  return page.items
}

type ListQuery = {
  limit?: number
  offset?: number
  userId?: string
  q?: string
  action?: string
  status?: string
}

function asPage<T>(
  data: T[] | { items?: T[]; total?: number; limit?: number; offset?: number },
  limit: number,
  offset: number,
): Page<T> {
  if (Array.isArray(data)) {
    return {
      items: data,
      total: offset + data.length,
      limit,
      offset,
      totalKnown: data.length < limit,
    }
  }
  const items = data.items ?? []
  const totalKnown = typeof data.total === 'number'
  return {
    items,
    total: totalKnown ? data.total! : offset + items.length,
    limit: data.limit ?? limit,
    offset: data.offset ?? offset,
    totalKnown,
  }
}

function listQuery(guildId: string, path: string, query: ListQuery) {
  const params = new URLSearchParams()
  params.set('limit', String(query.limit ?? 20))
  params.set('offset', String(query.offset ?? 0))
  if (query.userId) params.set('user_id', query.userId)
  if (query.q) params.set('q', query.q)
  if (query.action) params.set('action', query.action)
  if (query.status) params.set('status', query.status)
  return `/api/guilds/${encodeURIComponent(guildId)}/${path}?${params.toString()}`
}

export async function fetchAuditPage(
  guildId: string,
  query: ListQuery = {},
): Promise<Page<AuditEntry>> {
  const limit = query.limit ?? 20
  const offset = query.offset ?? 0
  const data = await request<AuditEntry[] | Page<AuditEntry>>(
    listQuery(guildId, 'audit', query),
  )
  return asPage(data, limit, offset)
}

export async function fetchWarnings(
  guildId: string,
  query: ListQuery = {},
): Promise<Page<WarningRow>> {
  const limit = query.limit ?? 20
  const offset = query.offset ?? 0
  const data = await request<WarningRow[] | Page<WarningRow>>(
    listQuery(guildId, 'warnings', query),
  )
  return asPage(data, limit, offset)
}

export async function fetchMembers(
  guildId: string,
  query: ListQuery = {},
): Promise<Page<MemberRow>> {
  const limit = query.limit ?? 20
  const offset = query.offset ?? 0
  const data = await request<MemberRow[] | Page<MemberRow>>(
    listQuery(guildId, 'members', query),
  )
  return asPage(data, limit, offset)
}

export async function fetchTickets(
  guildId: string,
  query: ListQuery = {},
): Promise<Page<TicketRow>> {
  const limit = query.limit ?? 20
  const offset = query.offset ?? 0
  const data = await request<TicketRow[] | Page<TicketRow>>(
    listQuery(guildId, 'tickets', query),
  )
  return asPage(data, limit, offset)
}

export function closeTicket(guildId: string, ticketId: number) {
  return request<TicketRow>(
    `/api/guilds/${encodeURIComponent(guildId)}/tickets/${ticketId}/close`,
    { method: 'POST' },
  )
}

export async function fetchAuthConfig(): Promise<AuthConfig> {
  try {
    return await request<AuthConfig>('/api/auth/config')
  } catch (error) {
    if (error instanceof ApiError && (error.status === 404 || error.status === 401)) {
      return { required: false, login_url: null }
    }
    throw error
  }
}

export async function fetchMe(): Promise<Me | null> {
  try {
    return await request<Me>('/api/me')
  } catch (error) {
    if (error instanceof ApiError && error.status === 401) return null
    throw error
  }
}

export function logout() {
  return request<{ ok?: boolean } | Record<string, never>>('/api/auth/logout', {
    method: 'POST',
  })
}

const FIELD_LABELS: Record<string, string> = {
  moderation_enabled: 'Модерация',
  welcome_enabled: 'Приветствие',
  welcome_channel_id: 'Канал приветствия',
  welcome_message: 'Текст приветствия',
  log_channel_id: 'Канал логов',
  tickets_enabled: 'Тикеты',
  ticket_category_id: 'Категория тикетов',
}

export function describeApiError(error: unknown): string {
  if (error instanceof ApiUnavailableError) {
    return 'API недоступен — проверь, что сервер запущен'
  }
  if (!(error instanceof ApiError)) {
    return 'Неизвестная ошибка'
  }

  if (error.status >= 502 && error.status <= 504) {
    return 'API недоступен — проверь, что сервер запущен'
  }

  if (error.status === 401) {
    return 'Нужен вход через Discord'
  }

  if (error.status === 404) {
    return error.detail === 'Guild not found'
      ? 'Сервер не найден в базе API'
      : 'Этот роут ещё не реализован на API (404)'
  }

  if (error.status === 422 && Array.isArray(error.detail)) {
    const lines = error.detail.map((item: { loc?: unknown[]; msg?: string }) => {
      const field = String(item.loc?.[item.loc.length - 1] ?? '')
      return `${FIELD_LABELS[field] ?? field}: ${item.msg ?? 'неверное значение'}`
    })
    return `Проверь поля — ${lines.join('; ')}`
  }

  if (typeof error.detail === 'string') {
    return `${error.message}: ${error.detail}`
  }

  return error.message
}
