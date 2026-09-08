type NavItem = {
  id: string
  label: string
}

const NAV: NavItem[] = [
  { id: 'overview', label: 'Обзор' },
  { id: 'settings', label: 'Настройки' },
]

type SidebarProps = {
  active: string
  onNavigate: (id: string) => void
}

export function Sidebar({ active, onNavigate }: SidebarProps) {
  return (
    <aside className="sidebar">
      <div className="sidebar__brand">
        <span className="sidebar__mark" aria-hidden />
        <div>
          <p className="sidebar__title">Immortal Draft</p>
          <p className="sidebar__subtitle">Dashboard</p>
        </div>
      </div>

      <nav className="sidebar__nav" aria-label="Навигация дашборда">
        {NAV.map((item) => {
          const isActive = active === item.id
          return (
            <button
              key={item.id}
              type="button"
              className={`sidebar__link${isActive ? ' is-active' : ''}`}
              onClick={() => onNavigate(item.id)}
            >
              <span>{item.label}</span>
            </button>
          )
        })}
      </nav>
    </aside>
  )
}
