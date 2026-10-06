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
  const data = await request<AuditEntry[] | { items: AuditEntry[] }>(
    `/api/guilds/${encodeURIComponent(guildId)}/audit?limit=${limit}`,
  )
  return Array.isArray(data) ? data : (data.items ?? [])
}

const FIELD_LABELS: Record<string, string> = {
  moderation_enabled: 'Модерация',
  welcome_enabled: 'Приветствие',
  welcome_channel_id: 'Канал приветствия',
  welcome_message: 'Текст приветствия',
  log_channel_id: 'Канал логов',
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
