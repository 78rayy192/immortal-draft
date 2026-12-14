import { useCallback, useEffect, useMemo, useState } from 'react'
import {
  describeApiError,
  fetchAudit,
  fetchSettings,
  saveSettings,
  type AuditEntry,
  type GuildSettings,
  type GuildSettingsInput,
} from '../../api/client'
import { AuditLog } from './AuditLog'
import { Toggle } from './Toggle'

const WELCOME_MAX = 500
const CHANNEL_ID_PATTERN = /^\d{17,20}$/

type Draft = {
  moderation_enabled: boolean
  welcome_enabled: boolean
  welcome_channel_id: string
  welcome_message: string
  log_channel_id: string
  tickets_enabled: boolean
  ticket_category_id: string
}

const DEFAULT_DRAFT: Draft = {
  moderation_enabled: false,
  welcome_enabled: false,
  welcome_channel_id: '',
  welcome_message: 'Добро пожаловать на сервер, {user}!',
  log_channel_id: '',
  tickets_enabled: false,
  ticket_category_id: '',
}

function defaultSettings(guildId: string): GuildSettings {
  return {
    guild_id: guildId,
    moderation_enabled: false,
    welcome_enabled: false,
    welcome_channel_id: null,
    welcome_message: DEFAULT_DRAFT.welcome_message,
    log_channel_id: null,
    updated_at: null,
  }
}

type Notice = { tone: 'ok' | 'bad'; text: string } | null

type LoadState = 'idle' | 'loading' | 'ready' | 'error'

function toDraft(settings: GuildSettings): Draft {
  return {
    moderation_enabled: settings.moderation_enabled,
    welcome_enabled: settings.welcome_enabled,
    welcome_channel_id: settings.welcome_channel_id ?? '',
    welcome_message: settings.welcome_message,
    log_channel_id: settings.log_channel_id ?? '',
    tickets_enabled: settings.tickets_enabled ?? false,
    ticket_category_id: settings.ticket_category_id ?? '',
  }
}

function toInput(draft: Draft, includeTickets: boolean): GuildSettingsInput {
  const input: GuildSettingsInput = {
    moderation_enabled: draft.moderation_enabled,
    welcome_enabled: draft.welcome_enabled,
    welcome_channel_id: draft.welcome_channel_id.trim() || null,
    welcome_message: draft.welcome_message.trim(),
    log_channel_id: draft.log_channel_id.trim() || null,
  }
  if (includeTickets) {
    input.tickets_enabled = draft.tickets_enabled
    input.ticket_category_id = draft.ticket_category_id.trim() || null
  }
  return input
}

function validate(draft: Draft) {
  const errors: Partial<Record<keyof Draft, string>> = {}
  const message = draft.welcome_message.trim()

  if (message.length === 0) {
    errors.welcome_message = 'Текст не может быть пустым'
  } else if (message.length > WELCOME_MAX) {
    errors.welcome_message = `Максимум ${WELCOME_MAX} символов`
  }

  for (const field of ['welcome_channel_id', 'log_channel_id', 'ticket_category_id'] as const) {
    const value = draft[field].trim()
    if (value && !CHANNEL_ID_PATTERN.test(value)) {
      errors[field] = 'ID канала — 17–20 цифр'
    }
  }

  return errors
}

function formatUpdatedAt(value: string | null) {
  if (!value) return 'ещё не сохранялись'
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return date.toLocaleString('ru-RU', {
    day: '2-digit',
    month: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
  })
}

type GuildSettingsPanelProps = {
  guildId: string
  guildName?: string
  onOpenJournal?: () => void
}

export function GuildSettingsPanel({
  guildId,
  guildName,
  onOpenJournal,
}: GuildSettingsPanelProps) {
  const [loadState, setLoadState] = useState<LoadState>('loading')
  const [loadError, setLoadError] = useState<string | null>(null)
  const [saved, setSaved] = useState<GuildSettings | null>(null)
  const [draft, setDraft] = useState<Draft | null>(null)
  const [saving, setSaving] = useState(false)
  const [notice, setNotice] = useState<Notice>(null)

  const [audit, setAudit] = useState<AuditEntry[]>([])
  const [auditState, setAuditState] = useState<LoadState>('loading')
  const [auditError, setAuditError] = useState<string | null>(null)

  const loadAudit = useCallback(async () => {
    if (!guildId) return
    try {
      setAudit(await fetchAudit(guildId, 5))
      setAuditState('ready')
    } catch (error) {
      setAudit([])
      setAuditError(describeApiError(error))
      setAuditState('error')
    }
  }, [guildId])

  const loadSettings = useCallback(async () => {
    if (!guildId) return
    try {
      const settings = await fetchSettings(guildId)
      setSaved(settings)
      setDraft(toDraft(settings))
      setLoadState('ready')
    } catch (error) {
      // Без API всё равно показываем форму (превью / локально без бэкенда)
      const fallback = defaultSettings(guildId)
      setSaved(fallback)
      setDraft(toDraft(fallback))
      setLoadError(describeApiError(error))
      setLoadState('error')
    }
  }, [guildId])

  useEffect(() => {
    if (!guildId) return
    const initial = window.setTimeout(() => {
      void loadSettings()
      void loadAudit()
    }, 0)
    return () => window.clearTimeout(initial)
  }, [guildId, loadSettings, loadAudit])

  useEffect(() => {
    if (!notice) return
    const timer = window.setTimeout(() => setNotice(null), 4000)
    return () => window.clearTimeout(timer)
  }, [notice])

  const errors = useMemo(() => (draft ? validate(draft) : {}), [draft])
  const hasErrors = Object.keys(errors).length > 0

  const ticketsSupported = saved != null && 'tickets_enabled' in saved

  const dirty = useMemo(() => {
    if (!draft || !saved) return false
    return (
      JSON.stringify(toInput(draft, ticketsSupported)) !==
      JSON.stringify(toInput(toDraft(saved), ticketsSupported))
    )
  }, [draft, saved, ticketsSupported])

  function update<K extends keyof Draft>(field: K, value: Draft[K]) {
    setDraft((prev) => (prev ? { ...prev, [field]: value } : prev))
  }

  async function handleSave() {
    if (!draft || !dirty || hasErrors) return
    setSaving(true)
    setNotice(null)
    try {
      const next = await saveSettings(guildId, toInput(draft, ticketsSupported))
      setSaved(next)
      setDraft(toDraft(next))
      setNotice({ tone: 'ok', text: 'Сохранено' })
      setAuditState('loading')
      void loadAudit()
    } catch (error) {
      setNotice({ tone: 'bad', text: `Не удалось сохранить. ${describeApiError(error)}` })
    } finally {
      setSaving(false)
    }
  }

  function handleReset() {
    if (saved) setDraft(toDraft(saved))
    setNotice(null)
  }

  if (!guildId) {
    return (
      <section className="guild-panel settings">
        <p className="settings__placeholder">
          Выбери сервер, чтобы открыть его настройки.
        </p>
      </section>
    )
  }

  const welcomeLength = draft?.welcome_message.trim().length ?? 0
  const preview = draft?.welcome_message.replaceAll('{user}', '@Новичок') ?? ''

  return (
    <div className="settings-layout">
      <form
        className="guild-panel settings"
        onSubmit={(event) => {
          event.preventDefault()
          void handleSave()
        }}
      >
        <div className="guild-panel__head">
          <div>
            <p className="guild-panel__eyebrow">Гильдия</p>
            <h2>{guildName ?? 'Настройки сервера'}</h2>
          </div>
          {saved ? (
            <p className="guild-panel__active">
              Сохранено: {formatUpdatedAt(saved.updated_at)}
            </p>
          ) : null}
        </div>

        {loadState === 'loading' && !draft ? (
          <p className="settings__placeholder">Загружаем настройки…</p>
        ) : null}

        {loadState === 'error' ? (
          <div className="banner banner--error" role="alert">
            <strong>API пока недоступен</strong>
            <span>
              {loadError}. Форму можно посмотреть; сохранение заработает, когда
              Даниил/Герман поднимут роуты.
            </span>
            <div>
              <button
                type="button"
                className="btn btn--ghost btn--small"
                onClick={() => {
                  setLoadState('loading')
                  setLoadError(null)
                  void loadSettings()
                }}
              >
                Повторить
              </button>
            </div>
          </div>
        ) : null}

        {draft ? (
          <>
            <fieldset className="settings__group" disabled={saving}>
              <legend className="settings__legend">Модули</legend>
              <Toggle
                id="moderation-enabled"
                label="Модерация"
                description="Команды /warn и /warnings в Discord"
                checked={draft.moderation_enabled}
                onChange={(value) => update('moderation_enabled', value)}
              />
              <Toggle
                id="welcome-enabled"
                label="Приветствие"
                description="Сообщение новым участникам сервера"
                checked={draft.welcome_enabled}
                onChange={(value) => update('welcome_enabled', value)}
              />
              <Toggle
                id="tickets-enabled"
                label="Тикеты"
                description="Кнопка открытия тикета в Discord"
                checked={draft.tickets_enabled}
                disabled={!ticketsSupported || saving}
                onChange={(value) => update('tickets_enabled', value)}
              />
            </fieldset>

            <fieldset className="settings__group" disabled={saving || !ticketsSupported}>
              <legend className="settings__legend">Тикеты</legend>
              <div className={`field${errors.ticket_category_id ? ' has-error' : ''}`}>
                <label className="field__label" htmlFor="ticket-category">
                  ID категории тикетов
                </label>
                <input
                  id="ticket-category"
                  className="field__input"
                  inputMode="numeric"
                  placeholder="Можно оставить пустым"
                  value={draft.ticket_category_id}
                  onChange={(event) => update('ticket_category_id', event.target.value)}
                />
                <p className="field__hint">
                  {errors.ticket_category_id ??
                    (ticketsSupported
                      ? 'Новые тикеты создаются в этой категории'
                      : 'API ещё не отдаёт поля тикетов — переключатель включится после обновления настроек')}
                </p>
              </div>
            </fieldset>

            <fieldset className="settings__group" disabled={saving}>
              <legend className="settings__legend">Приветствие</legend>

              <div className={`field${errors.welcome_message ? ' has-error' : ''}`}>
                <div className="field__row">
                  <label className="field__label" htmlFor="welcome-message">
                    Текст приветствия
                  </label>
                  <span
                    className={`field__counter${welcomeLength > WELCOME_MAX ? ' is-over' : ''}`}
                  >
                    {welcomeLength}/{WELCOME_MAX}
                  </span>
                </div>
                <textarea
                  id="welcome-message"
                  className="field__input field__input--area"
                  rows={3}
                  value={draft.welcome_message}
                  onChange={(event) => update('welcome_message', event.target.value)}
                />
                <p className="field__hint">
                  {errors.welcome_message ?? (
                    <>
                      <code>{'{user}'}</code> заменится на упоминание участника
                    </>
                  )}
                </p>
                {preview.trim() ? (
                  <div className="settings__preview">
                    <span className="settings__preview-label">Предпросмотр</span>
                    <p>{preview}</p>
                  </div>
                ) : null}
              </div>

              <div className={`field${errors.welcome_channel_id ? ' has-error' : ''}`}>
                <label className="field__label" htmlFor="welcome-channel">
                  ID канала приветствия
                </label>
                <input
                  id="welcome-channel"
                  className="field__input"
                  inputMode="numeric"
                  placeholder="Например, 1234567890123456789"
                  value={draft.welcome_channel_id}
                  onChange={(event) => update('welcome_channel_id', event.target.value)}
                />
                <p className="field__hint">
                  {errors.welcome_channel_id ??
                    'Discord → ПКМ по каналу → «Копировать ID канала»'}
                </p>
              </div>
            </fieldset>

            <fieldset className="settings__group" disabled={saving}>
              <legend className="settings__legend">Логи</legend>
              <div className={`field${errors.log_channel_id ? ' has-error' : ''}`}>
                <label className="field__label" htmlFor="log-channel">
                  ID канала логов
                </label>
                <input
                  id="log-channel"
                  className="field__input"
                  inputMode="numeric"
                  placeholder="Можно оставить пустым"
                  value={draft.log_channel_id}
                  onChange={(event) => update('log_channel_id', event.target.value)}
                />
                <p className="field__hint">
                  {errors.log_channel_id ?? 'Сюда бот будет писать действия модерации'}
                </p>
              </div>
            </fieldset>

            <div className="settings__footer">
              {notice ? (
                <p
                  className={`settings__notice settings__notice--${notice.tone}`}
                  role="status"
                >
                  {notice.text}
                </p>
              ) : dirty ? (
                <p className="settings__notice">Есть несохранённые изменения</p>
              ) : (
                <span />
              )}
              <div className="settings__buttons">
                <button
                  type="button"
                  className="btn btn--ghost"
                  onClick={handleReset}
                  disabled={!dirty || saving}
                >
                  Сбросить
                </button>
                <button
                  type="submit"
                  className={`btn btn--accent${saving ? ' is-busy' : ''}`}
                  disabled={!dirty || hasErrors || saving}
                >
                  {saving ? 'Сохраняю…' : 'Сохранить'}
                </button>
              </div>
            </div>
          </>
        ) : null}
      </form>

      <AuditLog
        entries={audit}
        state={auditState}
        error={auditError}
        onRetry={() => {
          setAuditState('loading')
          setAuditError(null)
          void loadAudit()
        }}
        onOpenAll={onOpenJournal}
      />
    </div>
  )
}
