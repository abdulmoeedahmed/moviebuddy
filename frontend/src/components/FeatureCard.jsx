import './FeatureCard.css';

/** Small icon + title + text card, used in the "Why MovieBuddy" section. */
export default function FeatureCard({ icon, title, children }) {
  return (
    <div className="feature-card">
      <span className="feature-card__icon" aria-hidden="true">
        {icon}
      </span>
      <h3 className="feature-card__title">{title}</h3>
      <p className="feature-card__text">{children}</p>
    </div>
  );
}
