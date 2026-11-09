import './Poster.css';

/**
 * Movie poster. Uses movie.poster (an image URL) when available,
 * otherwise draws a stylised gradient poster from movie.colors so the UI
 * looks complete without any image assets. The backend can later supply URLs.
 */
export default function Poster({ movie, className = '' }) {
  const [from, to] = movie.colors ?? ['#333', '#111'];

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

  return (
    <div
      className={`poster ${className}`}
      style={{ background: `linear-gradient(160deg, ${from} 0%, ${to} 100%)` }}
      role="img"
      aria-label={`${movie.title} poster`}
    >
      <span className="poster__glow" />
      <span className="poster__title">{movie.title}</span>
      <span className="poster__director">{movie.director}</span>
    </div>
  );
}
