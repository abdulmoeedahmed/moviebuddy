import { useId } from 'react';
import './Navbar.css';

/** MovieBuddy's logo mark: a small orange film reel that turns, its tape running
 *  off the bottom. Used by the navbar and the waitlist page (styles in Navbar.css). */
export default function BrandReel() {
  const id = `reel-${useId().replace(/:/g, '')}`;
  return (
    <svg className="navbar__reel" viewBox="0 0 46 30" aria-hidden="true">
      <defs>
        <mask id={id}>
          <rect width="46" height="30" fill="#fff" />
          {[0, 1, 2, 3, 4].map((k) => (
            <circle
              key={k}
              cx={(13 + Math.cos((k * 2 * Math.PI) / 5 - Math.PI / 2) * 6.6).toFixed(2)}
              cy={(13 + Math.sin((k * 2 * Math.PI) / 5 - Math.PI / 2) * 6.6).toFixed(2)}
              r="2.9"
              fill="#000"
            />
          ))}
          <circle cx="13" cy="13" r="1.4" fill="#000" />
        </mask>
      </defs>
      {/* tape: leaves the reel at the bottom and runs right, with sprocket holes */}
      <path className="navbar__tape" d="M13 23.5 H44 V29.5 H13 Z" />
      {[17, 22, 27, 32, 37, 42].map((x) => (
        <rect key={x} className="navbar__sprocket" x={x} y="25.4" width="2.2" height="2.2" rx="0.4" />
      ))}
      <g className="navbar__reel-spin">
        <circle cx="13" cy="13" r="12" fill="currentColor" mask={`url(#${id})`} />
        <circle cx="13" cy="13" r="10.6" fill="none" stroke="rgba(0,0,0,.28)" strokeWidth="0.8" />
      </g>
    </svg>
  );
}
