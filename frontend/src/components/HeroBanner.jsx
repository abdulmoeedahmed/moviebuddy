import { useRef } from 'react';
import { Link } from 'react-router-dom';
import Button from './Button.jsx';
import Poster from './Poster.jsx';
import { formatDuration } from '../utils/format.js';
import './HeroBanner.css';

/**
 * Home hero, in the style of an editorial portfolio:
 *   - huge thin uppercase headline whose lines slide up into view
 *   - a fanned stack of the top posters behind the text, drifting with the pointer
 *   - a slim meta row along the bottom
 * `children` renders under the call-to-action (the home page puts search there).
 */
export default function HeroBanner({ movies, onBook, children }) {
  const ref = useRef(null);
  // Films with a real poster go first (stable sort keeps the release order otherwise)
  const ranked = [...movies].sort((a, b) => Boolean(b.poster) - Boolean(a.poster));
  const featured = ranked[0];
  const stack = ranked.slice(0, 3).reverse(); // the featured poster ends up on top

  // Subtle parallax: the poster stack drifts a few pixels toward the pointer.
  const onPointerMove = (e) => {
    const el = ref.current;
    if (!el || e.pointerType !== 'mouse') return;
    const r = el.getBoundingClientRect();
    el.style.setProperty('--mx', ((e.clientX - r.left) / r.width - 0.5).toFixed(3));
    el.style.setProperty('--my', ((e.clientY - r.top) / r.height - 0.5).toFixed(3));
  };

  return (
    <section className="hero" id="top" ref={ref} onPointerMove={onPointerMove} aria-labelledby="hero-title">
      <div className="hero__stack" aria-hidden="true">
        {stack.map((m, i) => (
          <div key={m.slug} className={`hero__card hero__card--${stack.length - 1 - i}`}>
            <Poster movie={m} />
          </div>
        ))}
      </div>

      <div className="hero__inner container">
        <h1 className="hero__title" id="hero-title">
          <span className="hero__line"><span>Now showing</span></span>
          <span className="hero__line hero__line--indent"><span>in Karachi</span></span>
        </h1>

        {featured && (
          <div className="hero__featured">
            <p className="eyebrow">
              <span className="hero__dot" aria-hidden="true" /> Featured this week
            </p>
            <p className="hero__featured-title">
              <Link to={`/movies/${featured.slug}`}>{featured.title}</Link>
            </p>
            <p className="hero__featured-meta">
              {featured.language} · {formatDuration(featured.duration)} · {featured.genres.join(' / ')}
            </p>
            <div className="hero__actions">
              <Button onClick={() => onBook?.(featured)} icon="→">Book tickets</Button>
              <Button variant="secondary" to="/cinemas">Find a cinema</Button>
            </div>
          </div>
        )}

        {children && <div className="hero__extra">{children}</div>}
      </div>

      <div className="hero__meta container" aria-hidden="true">
        <span>MovieBuddy</span>
        <span>Cinema tickets for Karachi</span>
        <span>©{new Date().getFullYear()}</span>
      </div>
    </section>
  );
}
