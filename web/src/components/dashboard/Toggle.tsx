type ToggleProps = {
  id: string
  label: string
  description?: string
  checked: boolean
  disabled?: boolean
  onChange: (checked: boolean) => void
}

export function Toggle({
  id,
  label,
  description,
  checked,
  disabled,
  onChange,
}: ToggleProps) {
  return (
    <label className={`toggle${disabled ? ' is-disabled' : ''}`} htmlFor={id}>
      <span className="toggle__text">
        <span className="toggle__label">{label}</span>
        {description ? (
          <span className="toggle__description">{description}</span>
        ) : null}
      </span>
      <input
        id={id}
        type="checkbox"
        role="switch"
        className="toggle__input"
        checked={checked}
        disabled={disabled}
        onChange={(event) => onChange(event.target.checked)}
      />
      <span className="toggle__track" aria-hidden>
        <span className="toggle__thumb" />
      </span>
    </label>
  )
}
