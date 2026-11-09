import { useCallback, useEffect, useRef, useState } from 'react';
import MovieCard from './MovieCard.jsx';
import Reveal from './Reveal.jsx';
import './MovieGrid.css';

/**
 * Movies as either:
 *   layout="row"  - a horizontal gallery strip with round prev/next buttons
 *                   (scroll, swipe or use the arrows)
 *   layout="grid" - a wrapping grid (used for search results)
 * Shows an empty-state message when the list is empty.
 */
export default function MovieGrid({
  movies,
  onBook,
  onNotify,
  layout = 'grid',
  emptyMessage = 'No movies found.',
}) {
  if (movies.length === 0) {
    return (
      <div className="movie-grid__empty" role="status">
        <p>{emptyMessage}</p>
      </div>
    );
  }

  if (layout === 'row') {
    return <Carousel movies={movies} onBook={onBook} onNotify={onNotify} />;
  }

  return (
    <div className="movie-grid">
      {movies.map((movie, i) => (
        <Reveal key={movie.id} delay={(i % 5) * 70}>
          <MovieCard movie={movie} onBook={onBook} onNotify={onNotify} />
        </Reveal>
      ))}
    </div>
  );
}

function Carousel({ movies, onBook, onNotify }) {
  const track = useRef(null);
  const [edges, setEdges] = useState({ start: true, end: false });

  const update = useCallback(() => {
    const el = track.current;
    if (!el) return;
    setEdges({
      start: el.scrollLeft <= 4,
      end: el.scrollLeft + el.clientWidth >= el.scrollWidth - 4,
    });
  }, []);

  useEffect(() => {
    update();
    window.addEventListener('resize', update);
    return () => window.removeEventListener('resize', update);
  }, [update, movies.length]);

  const scroll = (dir) => {
    const el = track.current;
    if (!el) return;
    el.scrollBy({ left: dir * el.clientWidth * 0.8, behavior: 'smooth' });
  };

  return (
    <div className="carousel">
      <div className="carousel__track" ref={track} onScroll={update}>
        {movies.map((movie, i) => (
          <Reveal key={movie.id} className="carousel__item" delay={Math.min(i, 5) * 80}>
            <MovieCard movie={movie} onBook={onBook} onNotify={onNotify} />
          </Reveal>
        ))}
      </div>
      <div className="carousel__controls">
        <span className="carousel__count">
          {String(movies.length).padStart(2, '0')} {movies.length === 1 ? 'film' : 'films'}
        </span>
        <div className="carousel__buttons">
          <button type="button" className="round-btn" onClick={() => scroll(-1)} disabled={edges.start} aria-label="Previous">
            ←
          </button>
          <button type="button" className="round-btn" onClick={() => scroll(1)} disabled={edges.end} aria-label="Next">
            →
          </button>
        </div>
      </div>
    </div>
  );
}
