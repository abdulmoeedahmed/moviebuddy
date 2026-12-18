import { useCallback, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import HeroBanner from '../components/HeroBanner.jsx';
import SearchBar from '../components/SearchBar.jsx';
import GenreFilter from '../components/GenreFilter.jsx';
import SectionHeader from '../components/SectionHeader.jsx';
import MovieGrid from '../components/MovieGrid.jsx';
import FeatureCard from '../components/FeatureCard.jsx';
import Founders from '../components/Founders.jsx';
import Toast from '../components/Toast.jsx';
import TitleSuggestions from '../components/TitleSuggestions.jsx';
import Marquee from '../components/Marquee.jsx';
import LoadingState, { ErrorState } from '../components/LoadingState.jsx';
import useApi from '../hooks/useApi.js';
import useMovieSearch from '../hooks/useMovieSearch.js';
import useDebounce from '../hooks/useDebounce.js';
import { moviesApi } from '../api/moviebuddy.js';
import './Home.css';

/**
 * Home page.
 *   - Listings:  GET /movies (now showing + coming soon) and GET /movies/genres
 *   - Search:    GET /movies?q=…&genre=… on the server (title, director, cast, genres),
 *                sent 300 ms after typing stops; stale responses are ignored
 *   - Genre chips on the listings filter the already-loaded list instantly
 *   Hero (with search) -> Search results OR (Now Showing + Coming Soon) -> Features
 */
export default function Home() {
  const [query, setQuery] = useState('');
  const [genre, setGenre] = useState('All');
  const [toast, setToast] = useState('');
  const navigate = useNavigate();

  const { data, error, loading, reload } = useApi(async () => {
    const [page, genres] = await Promise.all([
      moviesApi.list({ page_size: 100, sort: '-rating' }),
      moviesApi.genres(),
    ]);
    return { movies: page.items, genres };
  }, []);

  const movies = data?.movies ?? [];
  const nowShowing = useMemo(() => movies.filter((m) => m.status === 'now_showing'), [movies]);
  // coming soon, but some cinemas already sell them: their own section (hidden when empty)
  const byRelease = (a, b) => a.releaseDate.localeCompare(b.releaseDate);
  const advance = useMemo(
    () => movies.filter((m) => m.status === 'coming_soon' && m.advanceCinemas.length > 0).sort(byRelease),
    [movies]
  );
  const comingSoon = useMemo(
    () => movies.filter((m) => m.status === 'coming_soon' && m.advanceCinemas.length === 0).sort(byRelease),
    [movies]
  );
  const shift = advance.length > 0 ? 1 : 0;   // section numbers after it move up by one

  const debouncedQuery = useDebounce(query.trim(), 300);
  const isSearching = query.trim().length > 0;
  const search = useApi(
    () =>
      debouncedQuery
        ? moviesApi.list({ q: debouncedQuery, genre: genre === 'All' ? '' : genre, page_size: 50, sort: '-rating' })
        : Promise.resolve(null),
    [debouncedQuery, genre]
  );
  const searchPending = isSearching && (search.loading || debouncedQuery !== query.trim());
  const searchResults = search.data?.items ?? [];
  const filteredNowShowing = useMovieSearch(nowShowing, '', genre);

  const handleBook = useCallback((movie) => navigate(`/movies/${movie.slug}`), [navigate]);
  const handleNotify = useCallback(
    (movie) => setToast({ icon: 'bell', text: `We'll let you know when “${movie.title}” opens for booking.` }),
    []
  );
  const closeToast = useCallback(() => setToast(''), []);

  if (loading && !data) {
    return (
      <div className="container page-top">
        <LoadingState label="Loading movies…" />
      </div>
    );
  }
  if (error && !data) {
    return (
      <div className="container page-top">
        <ErrorState title="Couldn't load movies" error={error} onRetry={reload} />
      </div>
    );
  }

  return (
    <>
      <HeroBanner>
        <SearchBar value={query} onChange={setQuery} />
        <TitleSuggestions query={query} />
      </HeroBanner>

      <Marquee items={nowShowing.map((m) => m.title)} />

      <div className="home container">
        <div className="home__filters">
          <GenreFilter genres={data.genres} selected={genre} onSelect={setGenre} />
        </div>

        {isSearching ? (
          <section className="home__section" aria-labelledby="results-title">
            <SectionHeader
              id="results-title"
              index={1}
              title="Search"
              subtitle={
                searchPending
                  ? 'Searching…'
                  : `${search.data?.total ?? 0} ${search.data?.total === 1 ? 'movie' : 'movies'} matching “${query.trim()}”${
                      genre !== 'All' ? ` in ${genre}` : ''
                    }`
              }
            />
            {search.error ? (
              <ErrorState title="Search failed" error={search.error} onRetry={search.reload} />
            ) : searchPending && !search.data ? (
              <LoadingState label="Searching…" />
            ) : (
              <MovieGrid
                movies={searchResults}
                onBook={handleBook}
                onNotify={handleNotify}
                emptyMessage="No movies match your search. Try a different title, actor, director or genre."
              />
            )}
          </section>
        ) : (
          <>
            <section className="home__section" id="now-showing" aria-labelledby="now-title">
              <SectionHeader
                id="now-title"
                index={1}
                title="Now Showing"
                subtitle={
                  genre === 'All'
                    ? 'In Karachi cinemas this week'
                    : `${genre} movies playing now`
                }
              />
              <MovieGrid
                movies={filteredNowShowing}
                layout="row"
                onBook={handleBook}
                emptyMessage={`No ${genre === 'All' ? '' : genre + ' '}movies are showing right now.`}
              />
            </section>

            {advance.length > 0 && (
              <section className="home__section" id="advance-booking" aria-labelledby="advance-title">
                <SectionHeader
                  id="advance-title"
                  index={2}
                  title="Advance Booking"
                  subtitle="Not out yet, but you can book now"
                />
                <MovieGrid movies={advance} layout="row" onBook={handleBook} />
              </section>
            )}

            <section className="home__section" id="coming-soon" aria-labelledby="soon-title">
              <SectionHeader
                id="soon-title"
                index={2 + shift}
                title="Coming Soon"
                subtitle="Get notified when bookings open"
              />
              <MovieGrid
                movies={comingSoon}
                layout="row"
                onNotify={handleNotify}
                emptyMessage="No upcoming releases announced yet."
              />
            </section>
          </>
        )}

        <section className="home__section" id="features" aria-labelledby="features-title">
          <SectionHeader id="features-title" index={3 + shift} title="Why MovieBuddy" />
          <div className="home__features">
            <FeatureCard number={1} title="Pick your seats">
              See the live seat map and choose exactly where you want to sit.
            </FeatureCard>
            <FeatureCard number={2} title="Book in seconds">
              From movie to e-ticket in a few taps. No queues at the counter.
            </FeatureCard>
            <FeatureCard number={3} title="Secure payments">
              Easypaisa, JazzCash, NayaPay or SadaPay, with instant confirmation.
            </FeatureCard>
            <FeatureCard number={4} title="Mobile tickets">
              Your tickets live on your phone. Just scan at the cinema entrance.
            </FeatureCard>
          </div>
        </section>

        <section className="home__section" id="founders" aria-labelledby="founders-title">
          <SectionHeader
            id="founders-title"
            index={4 + shift}
            title="Meet the Founders"
            subtitle="The people behind MovieBuddy"
          />
          <Founders />
        </section>
      </div>

      <Toast message={toast} onClose={closeToast} />
    </>
  );
}
