import './Marquee.css';
import Icon from './Icon.jsx';

/**
 * Endless horizontal ticker (e.g. the titles now showing). The list is rendered
 * twice so the CSS animation can loop seamlessly; the copy is hidden from
 * screen readers. Hovering pauses it.
 */
export default function Marquee({ items, speed = 40 }) {
  if (!items.length) return null;
  const row = (hidden) => (
    <ul className="marquee__row" aria-hidden={hidden || undefined}>
      {items.map((text, i) => (
        <li key={i}>
          <span>{text}</span>
          <Icon name="asterisk" className="marquee__sep" />
        </li>
      ))}
    </ul>
  );

  return (
    <div className="marquee" style={{ '--marquee-duration': `${speed}s` }}>
      <div className="marquee__track">
        {row(false)}
        {row(true)}
      </div>
    </div>
  );
}
