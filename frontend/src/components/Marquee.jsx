import './Marquee.css';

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
          <ReelMark />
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

/** Circle as an SVG path (two arcs), so holes can be cut out with even-odd fill. */
const circle = (cx, cy, r) =>
  `M${cx - r} ${cy}a${r} ${r} 0 1 0 ${2 * r} 0a${r} ${r} 0 1 0 ${-2 * r} 0Z`;

// A solid film reel (five holes and the spindle), same shape as the logo's reel
const REEL = [
  circle(12, 12, 11.5),
  ...[0, 1, 2, 3, 4].map((k) => {
    const a = (k * 2 * Math.PI) / 5 - Math.PI / 2;
    return circle(+(12 + Math.cos(a) * 6.4).toFixed(2), +(12 + Math.sin(a) * 6.4).toFixed(2), 2.8);
  }),
  circle(12, 12, 1.3),
].join('');

/** Separator between titles: a small orange film reel. */
function ReelMark() {
  return (
    <svg className="marquee__sep" viewBox="0 0 24 24" aria-hidden="true">
      <path d={REEL} fill="currentColor" fillRule="evenodd" />
    </svg>
  );
}
