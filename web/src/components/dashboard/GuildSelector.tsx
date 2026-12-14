import type { Guild } from '../../api/client'

type GuildSelectorProps = {
  guilds: Guild[]
  value: string
  onChange: (id: string) => void
  disabled?: boolean
}

export function GuildSelector({
  guilds,
  value,
  onChange,
  disabled,
}: GuildSelectorProps) {
  const selected = guilds.find((guild) => String(guild.id) === value)

  return (
    <section className="guild-panel">
      <div className="guild-panel__head">
        <div>
          <p className="guild-panel__eyebrow">Discord</p>
          <h2>Сервер</h2>
        </div>
        {selected ? (
          <p className="guild-panel__active">{selected.name}</p>
        ) : null}
      </div>

      <label className="guild-panel__label" htmlFor="guild-select">
        Выбери Discord-сервер
      </label>
      <div className="guild-panel__select-wrap">
        <select
          id="guild-select"
          className="guild-panel__select"
          value={value}
          disabled={disabled || guilds.length === 0}
          onChange={(event) => onChange(event.target.value)}
        >
          {guilds.length === 0 ? (
            <option value="">Бот ещё не на одном сервере</option>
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
      </div>
    </section>
  )
}
