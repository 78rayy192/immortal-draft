import type { Guild } from '../../api/client'

type GuildSelectorProps = {
  guilds: Guild[]
  value: string
  onChange: (id: string) => void
  source: 'api' | 'mock'
  disabled?: boolean
}

export function GuildSelector({
  guilds,
  value,
  onChange,
  source,
  disabled,
}: GuildSelectorProps) {
  return (
    <section className="guild-panel">
      <div className="guild-panel__head">
        <h2>Сервер</h2>
        <span className="guild-panel__source">
          {source === 'api' ? 'данные из API' : 'мок-данные'}
        </span>
      </div>

      <label className="guild-panel__label" htmlFor="guild-select">
        Выбери Discord-сервер
      </label>
      <select
        id="guild-select"
        className="guild-panel__select"
        value={value}
        disabled={disabled || guilds.length === 0}
        onChange={(event) => onChange(event.target.value)}
      >
        {guilds.length === 0 ? (
          <option value="">Нет серверов</option>
        ) : (
          guilds.map((guild) => (
            <option key={String(guild.id)} value={String(guild.id)}>
              {guild.name}
              {typeof guild.member_count === 'number'
                ? ` · ${guild.member_count} уч.`
                : ''}
            </option>
          ))
        )}
      </select>
    </section>
  )
}
