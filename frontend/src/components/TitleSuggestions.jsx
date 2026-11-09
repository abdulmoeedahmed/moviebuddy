import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { moviesApi } from '../api/moviebuddy.js';
import './TitleSuggestions.css';

/**
 * "Jump to" links under the search box, from GET /movies/suggest
 * (a binary search over the backend's sorted title index).
 * Waits 200 ms after typing stops and cancels outdated requests.
 */
export default function TitleSuggestions({ query }) {
  const [items, setItems] = useState([]);

  useEffect(() => {
    const q = query.trim();
    if (!q) {
      setItems([]);
      return undefined;
    }
    const controller = new AbortController();
    const timer = setTimeout(() => {
      moviesApi
        .suggest(q, 5, controller.signal)
        .then(setItems)
        .catch((err) => err.name !== 'AbortError' && setItems([]));
    }, 200);
    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query]);

  if (!items.length) return null;
  return (
    <nav className="title-suggest" aria-label="Matching titles">
      <span>Jump to:</span>
      {items.map((m) => (
        <Link key={m.slug} to={`/movies/${m.slug}`} className="title-suggest__chip">
          {m.title}
        </Link>
      ))}
    </nav>
  );
}
