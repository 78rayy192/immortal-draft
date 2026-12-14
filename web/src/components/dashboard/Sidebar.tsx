import emblem from '../../assets/emblem.png'

type NavItem = {
  id: string
  label: string
}

const NAV: NavItem[] = [
  { id: 'overview', label: 'Обзор' },
  { id: 'settings', label: 'Настройки' },
  { id: 'warnings', label: 'Предупреждения' },
  { id: 'members', label: 'Участники' },
  { id: 'journal', label: 'Журнал' },
  { id: 'tickets', label: 'Тикеты' },
]

type SidebarProps = {
  active: string
  onNavigate: (id: string) => void
}

export function Sidebar({ active, onNavigate }: SidebarProps) {
  return (
    <aside className="sidebar">
      <div className="sidebar__brand">
        <img className="sidebar__mark" src={emblem} alt="" />
        <div>
          <p className="sidebar__title">Immortal Draft</p>
          <p className="sidebar__subtitle">Control panel</p>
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
              <span className="sidebar__link-label">{item.label}</span>
            </button>
          )
        })}
      </nav>

      <div className="sidebar__foot">
        <p>Local</p>
      </div>
    </aside>
  )
}
