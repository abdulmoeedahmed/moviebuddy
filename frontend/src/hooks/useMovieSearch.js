import { useMemo } from 'react';

/**
 * Filters a list of movies by a free-text query and an optional genre.
 * The query matches title, genres, cast, director and language (case-insensitive).
 * Kept as a hook so any page (Home, Search, Cinema listings) can reuse it.
 */
export default function useMovieSearch(movies, query, genre = 'All') {
  return useMemo(() => {
    const q = query.trim().toLowerCase();

    return movies.filter((movie) => {
      if (genre !== 'All' && !movie.genres.includes(genre)) return false;
      if (!q) return true;

      const haystack = [
        movie.title,
        movie.director,
        movie.language,
        ...movie.genres,
        ...movie.cast,
      ]
        .join(' ')
        .toLowerCase();

      return haystack.includes(q);
    });
  }, [movies, query, genre]);
}
