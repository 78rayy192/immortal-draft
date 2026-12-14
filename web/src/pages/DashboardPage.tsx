import { useCallback, useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  ApiError,
  describeApiError,
  fetchAuthConfig,
  fetchBotStatus,
  fetchGuilds,
  fetchHealth,
  fetchMe,
  logout,
  type AuthConfig,
  type Guild,
  type Me,
} from '../api/client'
import { ThemeToggle } from '../components/ThemeToggle'
import { GuildSelector } from '../components/dashboard/GuildSelector'
import { GuildSettingsPanel } from '../components/dashboard/GuildSettingsPanel'
import {
  JournalPanel,
  MembersPanel,
  TicketsPanel,
  WarningsPanel,
} from '../components/dashboard/GuildLists'
import { Sidebar } from '../components/dashboard/Sidebar'
import { StatusCard } from '../components/dashboard/StatusCard'

type LoadState = 'loading' | 'ready' | 'offline' | 'auth'
type Section = 'overview' | 'settings' | 'warnings' | 'members' | 'journal' | 'tickets'

const AUTO_REFRESH_MS = 20_000

const DEMO_GUILD: Guild = {
  id: 'demo-guild-1',
  name: 'Demo Guild',
  member_count: 42,
}

const SECTION_COPY: Record<Section, { title: string; lead: string }> = {
  overview: {
    title: 'Обзор',
    lead: 'Живой статус API и Discord-бота. Обновляется каждые 20 секунд.',
  },
  settings: {
    title: 'Настройки',
    lead: 'Модули и параметры сервера. Каждое изменение попадает в журнал.',
  },
  warnings: {
    title: 'Предупреждения',
    lead: 'Список предупреждений выбранного сервера.',
  },
  members: {
    title: 'Участники',
    lead: 'Кто на сервере и сколько у него предупреждений.',
  },
  journal: {
    title: 'Журнал',
    lead: 'Изменения настроек, модерация и тикеты.',
  },
  tickets: {
    title: 'Тикеты',
    lead: 'Открытые обращения. Закрытие с сайта убирает канал в Discord.',
  },
}

function isSection(value: string): value is Section {
  return value in SECTION_COPY
}

function isBotOnline(data: { online?: boolean; status?: string }): boolean {
  if (typeof data.online === 'boolean') return data.online
  if (typeof data.status === 'string') {
    return ['online', 'ok', 'ready', 'up'].includes(data.status.toLowerCase())
  }
  return false
}

function isLoginError(error: unknown) {
  return error instanceof ApiError && error.status === 401
}

export function DashboardPage() {
  const navigate = useNavigate()
  const [section, setSection] = useState<Section>('overview')
  const [loadState, setLoadState] = useState<LoadState>('loading')
  const [errorMessage, setErrorMessage] = useState<string | null>(null)
  const [apiOk, setApiOk] = useState(false)
  const [botOnline, setBotOnline] = useState(false)
  const [botKnown, setBotKnown] = useState(false)
  const [botDetails, setBotDetails] = useState<string[]>([])
  const [guilds, setGuilds] = useState<Guild[]>([])
  const [selectedGuild, setSelectedGuild] = useState('')
  const [updatedAt, setUpdatedAt] = useState<string | null>(null)
  const [authConfig, setAuthConfig] = useState<AuthConfig>({
    required: false,
    login_url: null,
  })
  const [me, setMe] = useState<Me | null>(null)

  const load = useCallback(async () => {
    let healthOk = false
    try {
      const health = await fetchHealth()
      healthOk = Boolean(health.ok)
      setApiOk(healthOk)
    } catch (error) {
      setApiOk(false)
      setBotOnline(false)
      setBotKnown(false)
      setBotDetails([])
      setGuilds([DEMO_GUILD])
      setSelectedGuild(String(DEMO_GUILD.id))
      setUpdatedAt(new Date().toLocaleTimeString('ru-RU'))
      if (isLoginError(error)) {
        setLoadState('auth')
        setGuilds([])
        setSelectedGuild('')
        setMe(null)
        setErrorMessage(describeApiError(error))
        return
      }
      setLoadState('offline')
      setErrorMessage(describeApiError(error))
      return
    }

    try {
      const status = await fetchBotStatus()
      const details: string[] = []
      if (status.last_heartbeat) {
        details.push(`Heartbeat: ${new Date(status.last_heartbeat).toLocaleString('ru-RU')}`)
      }
      if (typeof status.latency_ms === 'number') {
        details.push(`Задержка: ${Math.round(status.latency_ms)} ms`)
      }
      if (typeof status.guild_count === 'number') {
        details.push(`Серверов: ${status.guild_count}`)
      }
      setBotOnline(isBotOnline(status))
      setBotKnown(true)
      setBotDetails(details)
    } catch (error) {
      setBotOnline(false)
      setBotKnown(true)
      setBotDetails([
        isLoginError(error) ? 'Нужен вход через Discord' : 'Задержка: —',
      ])
    }

    try {
      const nextGuilds = await fetchGuilds()
      setGuilds(nextGuilds)
      setSelectedGuild((prev) => {
        if (prev && nextGuilds.some((guild) => String(guild.id) === prev)) return prev
        return nextGuilds[0] ? String(nextGuilds[0].id) : ''
      })
    } catch (error) {
      if (isLoginError(error)) {
        setLoadState('auth')
        setGuilds([])
        setSelectedGuild('')
        setMe(null)
        setErrorMessage(describeApiError(error))
        setUpdatedAt(new Date().toLocaleTimeString('ru-RU'))
        return
      }
      setGuilds([])
      setSelectedGuild('')
    }

    setErrorMessage(null)
    setLoadState(healthOk ? 'ready' : 'offline')
    setUpdatedAt(new Date().toLocaleTimeString('ru-RU'))
  }, [])

  useEffect(() => {
    const initial = window.setTimeout(load, 0)
    const timer = window.setInterval(load, AUTO_REFRESH_MS)
    return () => {
      window.clearTimeout(initial)
      window.clearInterval(timer)
    }
  }, [load])

  useEffect(() => {
    let cancelled = false
    void (async () => {
      try {
        const config = await fetchAuthConfig()
        if (cancelled) return
        setAuthConfig(config)
        if (!config.required) {
          setMe(null)
          return
        }
        setMe(await fetchMe())
      } catch {
        if (!cancelled) setAuthConfig({ required: false, login_url: null })
      }
    })()
    return () => {
      cancelled = true
    }
  }, [])

  async function handleLogout() {
    try {
      await logout()
    } catch (error) {
      if (!isLoginError(error)) {
        setErrorMessage(describeApiError(error))
        return
      }
    }
    setMe(null)
    navigate('/')
  }

  const selectedGuildName = guilds.find((guild) => String(guild.id) === selectedGuild)?.name
  const copy = SECTION_COPY[section]

  const apiTone = loadState === 'loading' ? 'loading' : apiOk ? 'ok' : 'bad'
  const botTone =
    loadState === 'loading' ? 'loading' : !botKnown || !botOnline ? 'bad' : 'ok'

  return (
    <div className="dashboard">
      <div className="dashboard__glow" aria-hidden />
      <Sidebar
        active={section}
        onNavigate={(id) => {
          if (isSection(id)) setSection(id)
        }}
      />

      <div className="dashboard__main">
        <header className="dashboard__top">
          <div className="dashboard__heading">
            <p className="dashboard__kicker">Immortal Draft</p>
            <h1>{copy.title}</h1>
            <p className="dashboard__lead">{copy.lead}</p>
          </div>
          <div className="dashboard__actions">
            <ThemeToggle />
            {authConfig.required && me ? (
              <>
                <span className="dashboard__user">{me.username}</span>
                <button type="button" className="btn btn--ghost" onClick={() => void handleLogout()}>
                  Выйти
                </button>
              </>
            ) : null}
            {authConfig.required && !me && authConfig.login_url ? (
              <a className="btn btn--accent" href={authConfig.login_url}>
                Войти через Discord
              </a>
            ) : null}
            <button
              type="button"
              className={`btn btn--ghost${loadState === 'loading' ? ' is-busy' : ''}`}
              onClick={() => {
                setLoadState('loading')
                setErrorMessage(null)
                void load()
              }}
              disabled={loadState === 'loading'}
            >
              Обновить
            </button>
            <Link className="btn btn--ghost" to="/" onClick={() => setSection('overview')}>
              На главную
            </Link>
          </div>
        </header>

        {loadState === 'ready' && errorMessage ? (
          <div className="banner banner--error" role="alert">{errorMessage}</div>
        ) : null}

        {loadState === 'offline' ? (
          <div className="banner banner--error" role="alert">
            <strong>API недоступен</strong>
            <span>
              {errorMessage ?? 'Не удалось связаться с http://127.0.0.1:8000'}. Запусти API и
              нажми «Обновить» или F5.
            </span>
          </div>
        ) : null}

        {loadState === 'auth' ? (
          <div className="banner banner--error" role="alert">
            <strong>Нужен вход через Discord</strong>
            <span>{errorMessage ?? 'Сессия не найдена.'}</span>
          </div>
        ) : null}

        {section !== 'overview' ? (
          <section className="panel reveal">
            <GuildSelector
              guilds={guilds}
              value={selectedGuild}
              onChange={setSelectedGuild}
              disabled={loadState === 'loading'}
            />
            {section === 'settings' ? (
              <GuildSettingsPanel
                key={selectedGuild || 'empty'}
                guildId={selectedGuild}
                guildName={selectedGuildName}
                onOpenJournal={() => setSection('journal')}
              />
            ) : null}
            {section === 'warnings' ? <WarningsPanel guildId={selectedGuild} /> : null}
            {section === 'members' ? <MembersPanel guildId={selectedGuild} /> : null}
            {section === 'journal' ? <JournalPanel guildId={selectedGuild} /> : null}
            {section === 'tickets' ? <TicketsPanel guildId={selectedGuild} /> : null}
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
                      ? 'Проверяем…'
                      : apiOk
                        ? 'Сервис отвечает'
                        : 'Сервис не отвечает'
                  }
                  details={updatedAt ? [`Обновлено: ${updatedAt}`] : []}
                />
              </div>
              <div className="reveal reveal--2">
                <StatusCard
                  title="Статус бота"
                  tone={botTone}
                  label={
                    loadState === 'loading'
                      ? 'Проверяем…'
                      : loadState === 'offline'
                        ? 'Нет данных — API недоступен'
                        : botOnline
                          ? 'Бот в сети'
                          : 'Бот не в сети'
                  }
                  details={
                    updatedAt
                      ? [`Обновлено: ${updatedAt}`, ...botDetails]
                      : botDetails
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
