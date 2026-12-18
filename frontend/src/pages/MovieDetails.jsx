import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import Poster from '../components/Poster.jsx';
import LoadingState, { ErrorState } from '../components/LoadingState.jsx';
import useApi from '../hooks/useApi.js';
import usePreferredArea from '../hooks/usePreferredArea.js';
import AreaPicker from '../components/AreaPicker.jsx';
import { moviesApi, showsApi } from '../api/moviebuddy.js';
import { dayKey, formatDate, formatDay, formatDuration, formatMoney, formatTime, hallLabel } from '../utils/format.js';
import './MovieDetails.css';
import Icon from '../components/Icon.jsx';

/**
 * Movie page: details + showtimes.
 *   GET /movies/{slug}                 movie details
 *   GET /shows?movie={slug}&area=…     showtimes, filtered on the server by the chosen Karachi area
 * Showtimes are grouped by day (tabs) and then by cinema. Picking a time opens seat selection.
 */
export default function MovieDetails() {
  const { slug } = useParams();
  const navigate = useNavigate();
  const [area, setArea] = usePreferredArea();

  const movieReq = useApi(() => moviesApi.get(slug), [slug]);
  // All of the film's shows in Karachi, loaded once: upcoming shows plus today's shows
  // that have already started (so a day lists every cinema playing it that day).
  // Switching area or day then just filters these on the device, with no wait.
  const showsReq = useApi(async () => {
    const today = dayKey(new Date().toISOString());
    const [upcoming, todayAll] = await Promise.all([
      showsApi.listAll({ movie: slug }),
      showsApi.listAll({ movie: slug, date: today, include_past: true, status: 'all' }),
    ]);
    const seen = new Set(upcoming.items.map((s) => s.id));
    const earlier = todayAll.items.filter((s) => !seen.has(s.id) && s.status !== 'cancelled');
    const items = [...earlier, ...upcoming.items].sort((a, b) => a.starts_at.localeCompare(b.starts_at));
    return { ...upcoming, items };
  }, [slug]);
  const data = movieReq.data && showsReq.data ? { movie: movieReq.data, shows: showsReq.data.items } : null;
  const error = movieReq.error ?? showsReq.error;
  const loading = movieReq.loading || showsReq.loading;
  const reload = () => { movieReq.reload(); showsReq.reload(); };

  const days = useMemo(() => {
    const byDay = new Map();
    const wanted = area.trim().toLowerCase();
    for (const show of showsReq.data?.items ?? []) {
      if (wanted && (show.cinema.area ?? '').trim().toLowerCase() !== wanted) continue;
      const key = dayKey(show.starts_at);
      if (!byDay.has(key)) byDay.set(key, { key, label: formatDay(show.starts_at), shows: [] });
      byDay.get(key).shows.push(show);
    }
    return [...byDay.values()];
  }, [showsReq.data, area]);

  // Keep the chosen day when the area changes, if that area has shows that day
  const [activeDay, setActiveDay] = useState(null);
  useEffect(() => {
    setActiveDay((current) => (days.some((d) => d.key === current) ? current : days[0]?.key ?? null));
  }, [days]);

  if (loading && !data) return <div className="container page-top"><LoadingState label="Loading movie…" /></div>;
  if (error) {
    return (
      <div className="container page-top">
        <ErrorState
          title={error.status === 404 ? 'Movie not found' : "Couldn't load this movie"}
          error={error}
          onRetry={error.status === 404 ? undefined : reload}
        />
        <p style={{ textAlign: 'center' }}><Link className="back-link" to="/">← Back to movies</Link></p>
      </div>
    );
  }

  const { movie } = data;
  const day = days.find((d) => d.key === activeDay);
  const byCinema = groupBy(day?.shows ?? [], (s) => String(s.cinema.id));

  return (
    <div className="movie-page">
      <div
        className="movie-page__backdrop"
        style={{ '--from': movie.colors[0], '--to': movie.colors[1] }}
        aria-hidden="true"
      />

      <div className="container page-top">
        <Link className="back-link" to="/">← All movies</Link>

        <header className="movie-page__header">
          <div className="movie-page__poster">
            <Poster movie={movie} />
          </div>
          <div>
            <h1 className="movie-page__title">{movie.title}</h1>
            {movie.tagline && <p className="movie-page__tagline">{movie.tagline}</p>}
            <ul className="movie-page__meta">
              {movie.rating != null && <li className="movie-page__rating"><Icon name="star" label="Rating" /> {movie.rating}/10</li>}
              <li>{movie.certificate}</li>
              <li>{formatDuration(movie.duration)}</li>
              <li>{movie.language}</li>
              {movie.releaseDate && <li>{formatDate(movie.releaseDate)}</li>}
            </ul>
            <p className="movie-page__genres">{movie.genres.join(' · ')}</p>
            {movie.synopsis && <p className="movie-page__synopsis">{movie.synopsis}</p>}
            <dl className="movie-page__credits">
              {movie.director && (<><dt>Director</dt><dd>{movie.director}</dd></>)}
              {movie.cast.length > 0 && (<><dt>Cast</dt><dd>{movie.cast.join(', ')}</dd></>)}
            </dl>
          </div>
        </header>

        <section className="showtimes" aria-labelledby="showtimes-title">
          <h2 id="showtimes-title" className="showtimes__title">Showtimes</h2>
          <div className="showtimes__cities">
            <AreaPicker value={area} onChange={setArea} />
          </div>

          {days.length === 0 ? (
            <p className="showtimes__empty">
              {movie.status === 'coming_soon'
                ? `Bookings open closer to release${movie.releaseDate ? ` (${formatDate(movie.releaseDate)})` : ''}.`
                : area
                  ? `No upcoming shows in ${area}. Try another area of Karachi.`
                  : 'No upcoming shows for this movie right now. Check back soon.'}
            </p>
          ) : (
            <>
              {movie.status === 'coming_soon' && (
                <p className="showtimes__advance">
                  <strong>Advance booking open</strong>
                  {movie.releaseDate ? ` · In cinemas ${formatDate(movie.releaseDate)}` : ''}
                </p>
              )}
              <div className="showtimes__days" role="tablist" aria-label="Choose a day">
                {days.map((d) => (
                  <button
                    key={d.key}
                    type="button"
                    role="tab"
                    aria-selected={d.key === activeDay}
                    className={`day-chip ${d.key === activeDay ? 'is-active' : ''}`}
                    onClick={() => setActiveDay(d.key)}
                  >
                    {d.label}
                  </button>
                ))}
              </div>

              <div className="showtimes__cinemas">
                {Object.entries(byCinema).map(([key, shows]) => (
                  <article key={key} className="cinema-times">
                    <h3 className="cinema-times__name">
                      {shows[0].cinema.name}
                      <span>{shows[0].cinema.area}</span>
                    </h3>
                    <div className="cinema-times__list">
                      {shows.map((show) => {
                        const started = new Date(show.starts_at) <= new Date();
                        const soldOut = show.seats_left === 0;
                        return (
                          <button
                            key={show.id}
                            type="button"
                            className="time-chip"
                            disabled={soldOut || started}
                            onClick={() => navigate(`/shows/${show.id}`)}
                            aria-label={`${formatTime(show.starts_at)} in ${show.hall.name}, ${started ? 'already started' : `from ${formatMoney(show.base_price)}, ${soldOut ? 'sold out' : `${show.seats_left} seats left`}`}`}
                          >
                            <strong>{formatTime(show.starts_at)}</strong>
                            <span>{hallLabel(show.hall)}</span>
                            <span className={!started && show.seats_left < 20 ? 'is-low' : ''}>
                              {started ? 'Already started' : soldOut ? 'Sold out' : `${formatMoney(show.base_price)} · ${show.seats_left} left`}
                            </span>
                          </button>
                        );
                      })}
                    </div>
                  </article>
                ))}
              </div>
            </>
          )}
        </section>
      </div>
    </div>
  );
}

function groupBy(items, keyFn) {
  return items.reduce((acc, item) => {
    (acc[keyFn(item)] ||= []).push(item);
    return acc;
  }, {});
}
