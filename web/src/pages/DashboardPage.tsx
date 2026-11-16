import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  describeApiError,
  fetchBotStatus,
  fetchGuilds,
  fetchHealth,
  type Guild,
} from '../api/client'
import { GuildSelector } from '../components/dashboard/GuildSelector'
import { GuildSettingsPanel } from '../components/dashboard/GuildSettingsPanel'
import { Sidebar } from '../components/dashboard/Sidebar'
import { StatusCard } from '../components/dashboard/StatusCard'

type LoadState = 'loading' | 'ready' | 'offline'

const AUTO_REFRESH_MS = 20_000

const DEMO_GUILD: Guild = {
  id: 'demo-guild-1',
  name: 'Demo Guild',
  member_count: 42,
}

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

function formatHeartbeat(value: string) {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
  })
}

export function DashboardPage() {
  const [section, setSection] = useState('overview')
  const [loadState, setLoadState] = useState<LoadState>('loading')
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [apiOk, setApiOk] = useState(false)
  const [botOnline, setBotOnline] = useState(false)
  const [botDetails, setBotDetails] = useState<string[]>([])
  const [guilds, setGuilds] = useState<Guild[]>([])
  const [selectedGuild, setSelectedGuild] = useState('')
  const [updatedAt, setUpdatedAt] = useState<string | null>(null)

  const load = useCallback(async (silent = false) => {
    if (!silent) {
      setLoadState('loading')
      setErrorMessage(null)
    }

    try {
      const health = await fetchHealth()
      const status = await fetchBotStatus()

      let nextGuilds: Guild[] = []
      try {
        nextGuilds = await fetchGuilds()
      } catch {
        nextGuilds = []
      }

      const online = isBotOnline(status)
      const details: string[] = []

      if (status.last_heartbeat) {
        details.push(`Heartbeat: ${formatHeartbeat(status.last_heartbeat)}`)
      }
      if (typeof status.guild_count === 'number') {
        details.push(`Серверов: ${status.guild_count}`)
      }
      if (typeof status.latency_ms === 'number') {
        details.push(`Latency: ${Math.round(status.latency_ms)} ms`)
      }
      if (status.status && !status.online) {
        details.push(`status: ${status.status}`)
      }

      setApiOk(Boolean(health.ok))
      setBotOnline(online)
      setBotDetails(details)
      setGuilds(nextGuilds)
      setSelectedGuild((prev) => {
        if (prev && nextGuilds.some((g) => String(g.id) === prev)) return prev
        return nextGuilds[0] ? String(nextGuilds[0].id) : ''
      })
      setUpdatedAt(new Date().toLocaleTimeString('ru-RU'))
      setErrorMessage(null)
      setLoadState('ready')
    } catch (error) {
      setApiOk(false)
      setBotOnline(false)
      setBotDetails([])
      // Без API всё равно показываем демо-сервер, чтобы форма настроек была видна
      setGuilds([DEMO_GUILD])
      setSelectedGuild(String(DEMO_GUILD.id))
      setLoadState('offline')
      setErrorMessage(describeApiError(error))
      setUpdatedAt(new Date().toLocaleTimeString('ru-RU'))
    }
  }, [])

  useEffect(() => {
    void load()
    const timer = window.setInterval(() => void load(true), AUTO_REFRESH_MS)
    return () => window.clearInterval(timer)
  }, [load])

  const selectedGuildName = guilds.find((g) => String(g.id) === selectedGuild)?.name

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
      <div className="dashboard__glow" aria-hidden />
      <Sidebar active={section} onNavigate={setSection} />

      <div className="dashboard__main">
        <header className="dashboard__top">
          <div className="dashboard__heading">
            <p className="dashboard__kicker">Immortal Draft</p>
            <h1>{section === 'settings' ? 'Настройки' : 'Обзор'}</h1>
            <p className="dashboard__lead">
              {section === 'settings'
                ? 'Модули и параметры сервера. Каждое изменение попадает в журнал.'
                : 'Живой статус API и Discord-бота. Обновляется каждые 20 секунд.'}
            </p>
          </div>
          <div className="dashboard__actions">
            <button
              type="button"
              className={`btn btn--ghost${loadState === 'loading' ? ' is-busy' : ''}`}
              onClick={() => void load()}
              disabled={loadState === 'loading'}
            >
              Обновить
            </button>
            <Link
              className="btn btn--ghost"
              to="/"
              onClick={() => setSection('overview')}
            >
              На главную
            </Link>
          </div>
        </header>

        {loadState === 'offline' ? (
          <div className="banner banner--error" role="alert">
            <strong>API недоступен</strong>
            <span>
              {errorMessage ?? 'Не удалось связаться с http://127.0.0.1:8000'}.
              Запусти API и нажми «Обновить» или F5.
            </span>
          </div>
        ) : null}

        {section === 'settings' ? (
          <section className="panel reveal">
            <GuildSelector
              guilds={guilds}
              value={selectedGuild}
              onChange={setSelectedGuild}
              disabled={loadState === 'loading'}
            />
            <GuildSettingsPanel
              key={selectedGuild || 'empty'}
              guildId={selectedGuild}
              guildName={selectedGuildName}
            />
          </section>
        ) : (
          <div className="dashboard__stack">
            <div className="status-grid">
              <div className="reveal reveal--1">
                <StatusCard
                  title="Статус API"
                  tone={apiTone}
                  label={
                    loadState === 'loading'
                      ? 'Проверяем /api/health…'
                      : apiOk
                        ? 'Сервис отвечает'
                        : 'Сервис не отвечает'
                  }
                  details={
                    updatedAt
                      ? [`Обновлено: ${updatedAt}`, 'Эндпоинт: /api/health']
                      : ['Эндпоинт: /api/health']
                  }
                />
              </div>
              <div className="reveal reveal--2">
                <StatusCard
                  title="Статус бота"
                  tone={botTone}
                  label={
                    loadState === 'loading'
                      ? 'Проверяем /api/status…'
                      : loadState === 'offline'
                        ? 'Нет данных — API недоступен'
                        : botOnline
                          ? 'Бот в сети'
                          : 'Бот не в сети'
                  }
                  details={
                    botDetails.length > 0
                      ? botDetails
                      : ['Эндпоинт: /api/status']
                  }
                />
              </div>
            </div>

            <div className="reveal reveal--3">
              <GuildSelector
                guilds={guilds}
                value={selectedGuild}
                onChange={setSelectedGuild}
                disabled={loadState === 'loading' || loadState === 'offline'}
              />
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
