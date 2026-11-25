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
  const showsReq = useApi(() => showsApi.listAll({ movie: slug, area }), [slug, area]);
  const data = movieReq.data && showsReq.data ? { movie: movieReq.data, shows: showsReq.data.items } : null;
  const error = movieReq.error ?? showsReq.error;
  const loading = movieReq.loading || showsReq.loading;
  const reload = () => { movieReq.reload(); showsReq.reload(); };

  const days = useMemo(() => {
    const byDay = new Map();
    for (const show of showsReq.data?.items ?? []) {
      const key = dayKey(show.starts_at);
      if (!byDay.has(key)) byDay.set(key, { key, label: formatDay(show.starts_at), shows: [] });
      byDay.get(key).shows.push(show);
    }
    return [...byDay.values()];
  }, [showsReq.data]);

  const [activeDay, setActiveDay] = useState(null);
  useEffect(() => setActiveDay(days[0]?.key ?? null), [days]);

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

  // Cinemas playing this film that have nothing on the chosen day (e.g. tonight's
  // late shows are only at one cinema): say when each one's shows are, so it doesn't
  // look as if they aren't showing it at all.
  const elsewhere = [];
  for (const d of days) {
    if (d.key === activeDay) continue;
    for (const show of d.shows) {
      const id = String(show.cinema.id);
      if (byCinema[id] || elsewhere.some((e) => e.id === id)) continue;
      elsewhere.push({ id, name: show.cinema.name, day: d });
    }
  }
  // the nearest day after the chosen one first
  elsewhere.sort((a, b) => days.indexOf(a.day) - days.indexOf(b.day));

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
                        const soldOut = show.seats_left === 0;
                        return (
                          <button
                            key={show.id}
                            type="button"
                            className="time-chip"
                            disabled={soldOut}
                            onClick={() => navigate(`/shows/${show.id}`)}
                            aria-label={`${formatTime(show.starts_at)} in ${show.hall.name}, from ${formatMoney(show.base_price)}, ${soldOut ? 'sold out' : `${show.seats_left} seats left`}`}
                          >
                            <strong>{formatTime(show.starts_at)}</strong>
                            <span>{hallLabel(show.hall)}</span>
                            <span className={show.seats_left < 20 ? 'is-low' : ''}>
                              {soldOut ? 'Sold out' : `${formatMoney(show.base_price)} · ${show.seats_left} left`}
                            </span>
                          </button>
                        );
                      })}
                    </div>
                  </article>
                ))}
              </div>

              {elsewhere.length > 0 && (
                <ul className="showtimes__elsewhere">
                  {elsewhere.map((e) => (
                    <li key={e.id}>
                      <span>Also at <strong>{e.name}</strong></span>
                      <button type="button" className="day-chip" onClick={() => setActiveDay(e.day.key)}>
                        See {e.day.label}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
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
