import Button from './Button.jsx';
import Poster from './Poster.jsx';
import { formatDuration } from '../utils/format.js';
import './HeroBanner.css';

/**
 * Large featured-movie banner at the top of the home page.
 * Background is built from the movie's colours; `children` renders below the
 * call-to-action buttons (the home page puts the search bar there).
 */
export default function HeroBanner({ movie, onBook, children }) {
  const [from, to] = movie.colors;

  return (
    <section
      className="hero"
      id="top"
      style={{ '--hero-from': from, '--hero-to': to }}
      aria-labelledby="hero-title"
    >
      <div className="hero__backdrop" aria-hidden="true" />

      <div className="hero__inner container">
        <div className="hero__content">
          <span className="hero__eyebrow">Featured · Now in cinemas</span>
          <h1 className="hero__title" id="hero-title">
            {movie.title}
          </h1>
          <p className="hero__tagline">{movie.tagline}</p>

          <ul className="hero__meta">
            {movie.rating != null && <li className="hero__rating">★ {movie.rating}/10</li>}
            <li>{movie.certificate}</li>
            <li>{formatDuration(movie.duration)}</li>
            <li>{movie.genres.join(', ')}</li>
          </ul>

          <p className="hero__synopsis">{movie.synopsis}</p>

          <div className="hero__actions">
            <Button size="lg" icon="🎟" onClick={() => onBook?.(movie)}>
              Book Tickets
            </Button>
            {movie.trailer ? (
              <Button size="lg" variant="secondary" icon="▶" href={movie.trailer} target="_blank" rel="noreferrer">
                Watch Trailer
              </Button>
            ) : (
              <Button size="lg" variant="secondary" icon="ℹ" to={`/movies/${movie.slug}`}>
                Details
              </Button>
            )}
          </div>

          {children && <div className="hero__extra">{children}</div>}
        </div>

        <div className="hero__poster">
          <Poster movie={movie} />
        </div>
      </div>
    </section>
  );
}
