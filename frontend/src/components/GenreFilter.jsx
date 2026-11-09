import './GenreFilter.css';

/**
 * Horizontally scrollable row of genre "chips". Includes an "All" chip.
 * Controlled: parent passes the selected genre and receives changes.
 */
export default function GenreFilter({ genres, selected, onSelect }) {
  const options = ['All', ...genres];

  return (
    <div className="genre-filter" role="group" aria-label="Filter by genre">
      {options.map((genre) => (
        <button
          key={genre}
          type="button"
          className={`genre-chip ${selected === genre ? 'is-active' : ''}`}
          aria-pressed={selected === genre}
          onClick={() => onSelect(genre)}
        >
          {genre}
        </button>
      ))}
    </div>
  );
}
