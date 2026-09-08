import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  ApiUnavailableError,
  MOCK_GUILDS,
  fetchBotStatus,
  fetchGuilds,
  fetchHealth,
  type Guild,
} from '../api/client'
import { GuildSelector } from '../components/dashboard/GuildSelector'
import { Sidebar } from '../components/dashboard/Sidebar'
import { StatusCard } from '../components/dashboard/StatusCard'

type LoadState = 'loading' | 'ready' | 'offline'

function isBotOnline(data: {
  online?: boolean
  status?: string
}): boolean {
  if (typeof data.online === 'boolean') return data.online
  if (typeof data.status === 'string') {
    return ['online', 'ok', 'ready', 'up'].includes(data.status.toLowerCase())
  }
  return false
}

export function DashboardPage() {
  const [section, setSection] = useState('overview')
  const [loadState, setLoadState] = useState<LoadState>('loading')
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [apiOk, setApiOk] = useState(false)
  const [botOnline, setBotOnline] = useState(false)
  const [botDetails, setBotDetails] = useState<string[]>([])
  const [guilds, setGuilds] = useState<Guild[]>([])
  const [guildSource, setGuildSource] = useState<'api' | 'mock'>('mock')
  const [selectedGuild, setSelectedGuild] = useState('')
  const [updatedAt, setUpdatedAt] = useState<string | null>(null)

  const load = useCallback(async () => {
    setLoadState('loading')
    setErrorMessage(null)

    try {
      const health = await fetchHealth()
      const status = await fetchBotStatus()

      let nextGuilds: Guild[] = []
      let nextSource: 'api' | 'mock' = 'mock'

      try {
        nextGuilds = await fetchGuilds()
        if (nextGuilds.length > 0) {
          nextSource = 'api'
        } else {
          nextGuilds = MOCK_GUILDS
        }
      } catch {
        nextGuilds = MOCK_GUILDS
        nextSource = 'mock'
      }

      const online = isBotOnline(status)
      const details: string[] = []

      if (status.last_heartbeat) {
        details.push(`Heartbeat: ${status.last_heartbeat}`)
      }
      if (typeof status.guild_count === 'number') {
        details.push(`Серверов: ${status.guild_count}`)
      }
      if (typeof status.latency_ms === 'number') {
        details.push(`Latency: ${status.latency_ms} ms`)
      }
      if (status.status && !status.online) {
        details.push(`status: ${status.status}`)
      }

      setApiOk(Boolean(health.ok))
      setBotOnline(online)
      setBotDetails(details)
      setGuilds(nextGuilds)
      setGuildSource(nextSource)
      setSelectedGuild((prev) => {
        if (prev && nextGuilds.some((g) => String(g.id) === prev)) return prev
        return nextGuilds[0] ? String(nextGuilds[0].id) : ''
      })
      setUpdatedAt(new Date().toLocaleTimeString('ru-RU'))
      setLoadState('ready')
    } catch (error) {
      setApiOk(false)
      setBotOnline(false)
      setBotDetails([])
      setGuilds(MOCK_GUILDS)
      setGuildSource('mock')
      setSelectedGuild(String(MOCK_GUILDS[0].id))
      setLoadState('offline')
      setErrorMessage(
        error instanceof ApiUnavailableError
          ? error.message
          : 'API недоступен',
      )
      setUpdatedAt(new Date().toLocaleTimeString('ru-RU'))
    }
  }, [])

  useEffect(() => {
    void load()
  }, [load])

  const apiTone =
    loadState === 'loading' ? 'loading' : apiOk ? 'ok' : 'bad'
  const botTone =
    loadState === 'loading'
      ? 'loading'
      : loadState === 'offline'
        ? 'bad'
        : botOnline
          ? 'ok'
          : 'bad'

  return (
    <div className="dashboard">
      <Sidebar active={section} onNavigate={setSection} />

      <div className="dashboard__main">
        <header className="dashboard__top">
          <div>
            <p className="dashboard__eyebrow">Frontend #2 · Влад</p>
            <h1>{section === 'settings' ? 'Настройки' : 'Обзор'}</h1>
          </div>
          <div className="dashboard__actions">
            <button type="button" className="btn btn--ghost" onClick={() => void load()}>
              Обновить
            </button>
            <Link className="btn btn--ghost" to="/">
              На лендинг
            </Link>
          </div>
        </header>

        {loadState === 'offline' ? (
          <div className="banner banner--error" role="alert">
            <strong>API недоступен</strong>
            <span>
              {errorMessage ?? 'Не удалось связаться с http://127.0.0.1:8000'}
              . Запусти API и нажми «Обновить» или F5.
            </span>
          </div>
        ) : null}

        {section === 'settings' ? (
          <section className="panel">
            <h2>Настройки</h2>
            <p className="muted">
              Заглушка на неделю 1. На неделе 2 здесь появятся toggle и save
              настроек гильдии.
            </p>
            <GuildSelector
              guilds={guilds}
              value={selectedGuild}
              onChange={setSelectedGuild}
              source={guildSource}
              disabled={loadState === 'loading'}
            />
          </section>
        ) : (
          <>
            <div className="status-grid">
              <StatusCard
                title="Статус API"
                tone={apiTone}
                label={
                  loadState === 'loading'
                    ? 'Запрос GET /api/health…'
                    : apiOk
                      ? 'GET /api/health → ok'
                      : 'GET /api/health не ответил'
                }
                details={
                  updatedAt
                    ? [`Обновлено: ${updatedAt}`, 'Эндпоинт: /api/health']
                    : ['Эндпоинт: /api/health']
                }
              />
              <StatusCard
                title="Статус бота"
                tone={botTone}
                label={
                  loadState === 'loading'
                    ? 'Запрос GET /api/status…'
                    : loadState === 'offline'
                      ? 'Нет данных — API недоступен'
                      : botOnline
                        ? 'Бот online'
                        : 'Бот offline'
                }
                details={
                  botDetails.length > 0
                    ? botDetails
                    : ['Эндпоинт: /api/status']
                }
              />
            </div>

            <GuildSelector
              guilds={guilds}
              value={selectedGuild}
              onChange={setSelectedGuild}
              source={guildSource}
              disabled={loadState === 'loading'}
            />
          </>
        )}
      </div>
    </div>
  )
}
