import { Link } from 'react-router-dom';

type ModuleCardProps = {
  id: string; // <--- Добавили id
  icon: string;
  title: string;
  text: string;
  soon?: boolean;
};

export function ModuleCard({ id, icon, title, text, soon = false }: ModuleCardProps) {
  return (
    // Оборачиваем статью в Link
    <Link to={`/modules#${id}`} className="module-card-link" style={{ textDecoration: 'none', color: 'inherit', display: 'block' }}>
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
    </Link>
  );
}