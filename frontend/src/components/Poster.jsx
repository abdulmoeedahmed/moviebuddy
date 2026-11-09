import { useState } from 'react';
import './Poster.css';

/**
 * Movie poster. Uses movie.poster (an image URL) when available; otherwise
 * draws a typographic poster in the site's orange/grey palette. Each movie gets
 * one of three layouts (picked from its slug) so the gallery has variety.
 */
export default function Poster({ movie, className = '' }) {
  const [orange, grey] = movie.colors ?? ['#ff5b1f', '#18181a'];
  const [loaded, setLoaded] = useState(false);
  const [failed, setFailed] = useState(false);

  // Real poster: fades in once loaded; falls back to the drawn poster if the
  // image can't be fetched.
  if (movie.poster && !failed) {
    return (
      <img
        className={`poster poster--image ${loaded ? 'is-loaded' : ''} ${className}`}
        src={movie.poster}
        alt={`${movie.title} poster`}
        loading="lazy"
        decoding="async"
        onLoad={() => setLoaded(true)}
        onError={() => setFailed(true)}
      />
    );
  }

  // Title logo only (no poster released yet): dark poster, logo centred
  if (movie.logo) {
    return (
      <div className={`poster poster--logo ${className}`} role="img" aria-label={`${movie.title} poster`}>
        <span className="poster__grain" aria-hidden="true" />
        <span className="poster__year" aria-hidden="true">
          {movie.releaseDate ? movie.releaseDate.slice(0, 4) : ''}
        </span>
        <img className="poster__logo" src={movie.logo} alt="" loading="lazy" decoding="async" />
        <span className="poster__soon" aria-hidden="true">Coming soon</span>
      </div>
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
