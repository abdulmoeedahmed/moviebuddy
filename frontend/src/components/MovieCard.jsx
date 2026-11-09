import { Link } from 'react-router-dom';
import Poster from './Poster.jsx';
import Button from './Button.jsx';
import { formatDuration, formatDate } from '../utils/format.js';
import './MovieCard.css';

/**
 * Card for one movie. Poster and title link to the movie's page.
 * The call-to-action depends on status:
 *   now_showing -> "Book Tickets"   (calls onBook)
 *   coming_soon -> "Notify Me"      (calls onNotify) + release date ribbon
 */
export default function MovieCard({ movie, onBook, onNotify }) {
  const isComingSoon = movie.status === 'coming_soon';
  const href = `/movies/${movie.slug}`;

  return (
    <article className="movie-card">
      <Link to={href} className="movie-card__media" tabIndex={-1} aria-hidden="true">
        <Poster movie={movie} />

        {movie.rating != null && (
          <span className="movie-card__rating">★ {Number(movie.rating).toFixed(1)}</span>
        )}
        <span className="movie-card__cert">{movie.certificate}</span>

        {isComingSoon && movie.releaseDate && (
          <span className="movie-card__ribbon">{formatDate(movie.releaseDate)}</span>
        )}
      </Link>

      <div className="movie-card__body">
        <h3 className="movie-card__title" title={movie.title}>
          <Link to={href}>{movie.title}</Link>
        </h3>
        <p className="movie-card__meta">
          {movie.genres.slice(0, 2).join(' • ')} · {formatDuration(movie.duration)}
          {movie.rating != null && <span className="sr-only">, rated {movie.rating} out of 10</span>}
        </p>

        {isComingSoon ? (
          <Button variant="secondary" size="sm" onClick={() => onNotify?.(movie)}>
            Notify Me
          </Button>
        ) : (
          <Button size="sm" onClick={() => onBook?.(movie)}>
            Book Tickets
          </Button>
        )}
      </div>
    </article>
  );
}
