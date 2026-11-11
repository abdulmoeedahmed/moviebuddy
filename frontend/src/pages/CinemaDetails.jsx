import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import Poster from '../components/Poster.jsx';
import LoadingState, { ErrorState } from '../components/LoadingState.jsx';
import useApi from '../hooks/useApi.js';
import { cinemasApi, showsApi } from '../api/moviebuddy.js';
import { dayKey, formatDay, formatDuration, formatMoney, formatTime, hallLabel } from '../utils/format.js';
import './Cinemas.css';
import './MovieDetails.css';
import Icon from '../components/Icon.jsx';

/** One cinema: GET /cinemas/{id} + GET /shows?cinema_id={id}, by day, then by movie. */
export default function CinemaDetails() {
  const { cinemaId } = useParams();
  const navigate = useNavigate();

  const { data, error, loading, reload } = useApi(async () => {
    const [cinema, shows] = await Promise.all([
      cinemasApi.get(cinemaId),
      showsApi.list({ cinema_id: cinemaId, page_size: 100 }),
    ]);
    return { cinema, shows: shows.items };
  }, [cinemaId]);

  const days = useMemo(() => {
    const byDay = new Map();
    for (const show of data?.shows ?? []) {
      const key = dayKey(show.starts_at);
      if (!byDay.has(key)) byDay.set(key, { key, label: formatDay(show.starts_at), shows: [] });
      byDay.get(key).shows.push(show);
    }
    return [...byDay.values()];
  }, [data]);

  const [activeDay, setActiveDay] = useState(null);
  useEffect(() => setActiveDay(days[0]?.key ?? null), [days]);

  if (loading && !data) return <div className="container page-top"><LoadingState label="Loading cinema…" /></div>;
  if (error) {
    return (
      <div className="container page-top">
        <ErrorState title={error.status === 404 ? 'Cinema not found' : "Couldn't load this cinema"} error={error} onRetry={reload} />
      </div>
    );
  }

  const { cinema } = data;
  const day = days.find((d) => d.key === activeDay);
  const byMovie = new Map();
  for (const show of day?.shows ?? []) {
    if (!byMovie.has(show.movie.slug)) byMovie.set(show.movie.slug, { movie: show.movie, shows: [] });
    byMovie.get(show.movie.slug).shows.push(show);
  }

  return (
    <div className="container page-top">
      <Link className="back-link" to="/cinemas">← All cinemas</Link>
      <header className="cinema-page__head">
        <h1>{cinema.name}</h1>
        <p>
          {cinema.address}, {cinema.city}
          {cinema.phone && (
            <span className="cinema-page__phone">
              <Icon name="phone" /> {cinema.phone}
            </span>
          )}
        </p>
      </header>

      {days.length === 0 ? (
        <p className="showtimes__empty">No upcoming shows at this cinema right now.</p>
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

          <div className="cinema-movies">
            {[...byMovie.values()].map(({ movie, shows }) => (
              <article key={movie.slug} className="cinema-movie">
                <Link to={`/movies/${movie.slug}`} tabIndex={-1} aria-hidden="true">
                  <Poster movie={movie} />
                </Link>
                <div>
                  <h2><Link to={`/movies/${movie.slug}`}>{movie.title}</Link></h2>
                  <p className="cinema-movie__meta">
                    {movie.certificate} · {formatDuration(movie.duration)} · {movie.genres.slice(0, 3).join(', ')}
                  </p>
                  <div className="cinema-times__list">
                    {shows.map((show) => (
                      <button
                        key={show.id}
                        type="button"
                        className="time-chip"
                        disabled={show.seats_left === 0}
                        onClick={() => navigate(`/shows/${show.id}`)}
                      >
                        <strong>{formatTime(show.starts_at)}</strong>
                        <span>{hallLabel(show.hall)}</span>
                        <span className={show.seats_left < 20 ? 'is-low' : ''}>
                          {show.seats_left === 0 ? 'Sold out' : `${formatMoney(show.base_price)} · ${show.seats_left} left`}
                        </span>
                      </button>
                    ))}
                  </div>
                </div>
              </article>
            ))}
          </div>
        </>
      )}
    </div>
  );
}
