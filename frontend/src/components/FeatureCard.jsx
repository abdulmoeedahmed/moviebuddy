import Reveal from './Reveal.jsx';
import './FeatureCard.css';

/** Numbered feature row: hairline, small orange number, title and text. */
export default function FeatureCard({ number, title, children }) {
  return (
    <Reveal className="feature-card" delay={(number - 1) * 90}>
      <span className="feature-card__number" aria-hidden="true">
        ({String(number).padStart(2, '0')})
      </span>
      <h3 className="feature-card__title">{title}</h3>
      <p className="feature-card__text">{children}</p>
    </Reveal>
  );
}
