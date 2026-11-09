import './Poster.css';

/**
 * Movie poster. Uses movie.poster (an image URL) when available; otherwise
 * draws a typographic poster in the site's orange/grey palette. Each movie gets
 * one of three layouts (picked from its slug) so the gallery has variety.
 */
export default function Poster({ movie, className = '' }) {
  const [orange, grey] = movie.colors ?? ['#ff5b1f', '#18181a'];

  if (movie.poster) {
    return (
      <img
        className={`poster poster--image ${className}`}
        src={movie.poster}
        alt={`${movie.title} poster`}
        loading="lazy"
      />
    );
  }

  let hash = 0;
  for (const ch of movie.slug ?? movie.title) hash = (hash * 31 + ch.charCodeAt(0)) >>> 0;
  const variant = hash % 3; // 0: orange field, 1: grey with orange disc, 2: split

  return (
    <div
      className={`poster poster--v${variant} ${className}`}
      style={{ '--p-orange': orange, '--p-grey': grey }}
      role="img"
      aria-label={`${movie.title} poster`}
    >
      <span className="poster__shape" aria-hidden="true" />
      <span className="poster__grain" aria-hidden="true" />
      <span className="poster__year" aria-hidden="true">
        {movie.releaseDate ? movie.releaseDate.slice(0, 4) : ''}
      </span>
      <span className="poster__title">{movie.title}</span>
      {movie.director && <span className="poster__director">{movie.director}</span>}
    </div>
  );
}
