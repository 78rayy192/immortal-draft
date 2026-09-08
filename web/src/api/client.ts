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

export class ApiUnavailableError extends Error {
  constructor(message = 'API недоступен') {
    super(message)
    this.name = 'ApiUnavailableError'
  }
}

async function request<T>(path: string): Promise<T> {
  let response: Response

  try {
    response = await fetch(`${API_BASE}${path}`, {
      headers: { Accept: 'application/json' },
    })
  } catch {
    throw new ApiUnavailableError()
  }

  if (!response.ok) {
    throw new ApiUnavailableError(`API ответил ${response.status}`)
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

export const MOCK_GUILDS: Guild[] = [
  { id: 'demo-1', name: 'Demo Guild', member_count: 42 },
  { id: 'demo-2', name: 'Immortal Test Server', member_count: 128 },
]
