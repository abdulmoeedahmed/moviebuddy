import './SectionHeader.css';

/**
 * Title row used at the top of each home-page section.
 * `action` is an optional element (link/button) shown on the right.
 */
export default function SectionHeader({ title, subtitle, action, id }) {
  return (
    <header className="section-header">
      <div>
        <h2 className="section-header__title" id={id}>
          {title}
        </h2>
        {subtitle && <p className="section-header__subtitle">{subtitle}</p>}
      </div>
      {action && <div className="section-header__action">{action}</div>}
    </header>
  );
}
