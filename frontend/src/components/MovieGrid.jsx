import MovieCard from './MovieCard.jsx';
import './MovieGrid.css';

/**
 * Responsive grid of MovieCards. Shows an empty-state message when the list
 * is empty (e.g. no search results). `layout="row"` gives a horizontally
 * scrolling strip instead of a wrapping grid.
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
        <span aria-hidden="true">🎬</span>
        <p>{emptyMessage}</p>
      </div>
    );
  }

  return (
    <div className={`movie-grid movie-grid--${layout}`}>
      {movies.map((movie) => (
        <MovieCard key={movie.id} movie={movie} onBook={onBook} onNotify={onNotify} />
      ))}
    </div>
  );
}
