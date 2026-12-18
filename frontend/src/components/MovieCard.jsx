import { Link } from 'react-router-dom';
import Poster from './Poster.jsx';
import { formatDuration, formatDate } from '../utils/format.js';
import './MovieCard.css';

/**
 * Gallery card: poster, then a centred uppercase title and a small meta line,
 * like the inspiration's "NOTES ON VISION · 12 IMAGES".
 * Hover: the poster zooms slightly and an orange "Book tickets" bar slides up.
 * Coming-soon films show their release date and a "Notify me" link instead, unless a
 * cinema has opened advance booking: then it looks like any film on sale (genres, runtime,
 * "Book tickets"), with only a small "Advance booking" tag.
 */
export default function MovieCard({ movie, onNotify }) {
  const isComingSoon = movie.status === 'coming_soon';
  const advance = isComingSoon && movie.advanceCinemas?.length > 0;   // bookable ahead somewhere
  const href = `/movies/${movie.slug}`;

  return (
    <article className="movie-card">
      <Link to={href} className="movie-card__media" aria-label={`${movie.title} - details and showtimes`}>
        <Poster movie={movie} />
        <span className="movie-card__cert">{movie.certificate}</span>
        {advance && <span className="movie-card__advance">Advance booking</span>}
        <span className="movie-card__hover" aria-hidden="true">
          {isComingSoon && !advance ? 'View details' : 'Book tickets'} <span>→</span>
        </span>
      </Link>

      <div className="movie-card__body">
        <h3 className="movie-card__title">
          <Link to={href}>{movie.title}</Link>
        </h3>
        <p className="movie-card__meta">
          {isComingSoon && !advance && movie.releaseDate
            ? `In cinemas ${formatDate(movie.releaseDate)}`
            : `${movie.genres.slice(0, 2).join(' / ')} · ${formatDuration(movie.duration)}`}
        </p>
        {isComingSoon && !advance && onNotify && (
          <button type="button" className="movie-card__notify" onClick={() => onNotify(movie)}>
            Notify me
          </button>
        )}
      </div>
    </article>
  );
}
