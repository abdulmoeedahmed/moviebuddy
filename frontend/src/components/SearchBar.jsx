import { useId } from 'react';
import './SearchBar.css';

/**
 * Controlled search input. The parent owns the value (so results can be
 * computed anywhere); this component only renders and reports changes.
 * Press Escape or the ✕ button to clear.
 */
export default function SearchBar({
  value,
  onChange,
  placeholder = 'Search movies, actors, genres…',
  autoFocus = false,
}) {
  const id = useId();

  return (
    <div className="search-bar" role="search">
      <label htmlFor={id} className="sr-only">
        Search movies
      </label>
      <svg className="search-bar__icon" viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="11" cy="11" r="7" />
        <path d="m20 20-3.5-3.5" />
      </svg>
      <input
        id={id}
        type="search"
        className="search-bar__input"
        value={value}
        placeholder={placeholder}
        autoComplete="off"
        autoFocus={autoFocus}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => e.key === 'Escape' && onChange('')}
      />
      {value && (
        <button
          type="button"
          className="search-bar__clear"
          onClick={() => onChange('')}
          aria-label="Clear search"
        >
          ✕
        </button>
      )}
    </div>
  );
}
