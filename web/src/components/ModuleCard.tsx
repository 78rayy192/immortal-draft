type ModuleCardProps = {
  icon: string
  title: string
  text: string
  soon?: boolean
}

export function ModuleCard({ icon, title, text, soon = false }: ModuleCardProps) {
  return (
    <article className={`module-card${soon ? ' module-card--soon' : ''}`}>
      <span className="module-card__icon" aria-hidden>
        {icon}
      </span>
      <div className="module-card__body">
        <h3 className="module-card__title">
          {title}
          {soon && <span className="module-card__badge">скоро</span>}
        </h3>
        <p className="module-card__text">{text}</p>
      </div>
    </article>
  )
}