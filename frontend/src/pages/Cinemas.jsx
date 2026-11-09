import { Link } from 'react-router-dom';
import AreaPicker from '../components/AreaPicker.jsx';
import LoadingState, { ErrorState } from '../components/LoadingState.jsx';
import useApi from '../hooks/useApi.js';
import usePreferredArea from '../hooks/usePreferredArea.js';
import { cinemasApi } from '../api/moviebuddy.js';
import './Cinemas.css';

/** Cinema selection for Karachi: GET /cinemas?area=… ; each card opens that cinema's showtimes. */
export default function Cinemas() {
  const [area, setArea] = usePreferredArea();
  const { data: cinemas, error, loading, reload } = useApi(() => cinemasApi.list(area), [area]);

  return (
    <div className="cinemas container page-top">
      <header className="cinemas__head">
        <h1>Cinemas in Karachi</h1>
        <p>Choose a cinema near you to see what’s playing there.</p>
      </header>

      <AreaPicker value={area} onChange={setArea} />

      {loading && !cinemas ? (
        <LoadingState label="Loading cinemas…" />
      ) : error ? (
        <ErrorState title="Couldn't load cinemas" error={error} onRetry={reload} />
      ) : cinemas.length === 0 ? (
        <p className="cinemas__empty">No cinemas in {area || 'Karachi'} yet.</p>
      ) : (
        <ul className="cinema-grid">
          {cinemas.map((c) => {
            const halls = c.halls.filter((h) => h.is_active);
            const seats = halls.reduce((sum, h) => sum + h.capacity, 0);
            return (
              <li key={c.id}>
                <Link to={`/cinemas/${c.id}`} className="cinema-card">
                  <span className="cinema-card__city">{c.area}</span>
                  <h2>{c.name}</h2>
                  <p>{c.address}, {c.city}</p>
                  <div className="cinema-card__tags">
                    {halls.slice(0, 4).map((h) => <span key={h.id}>{h.name}</span>)}
                    {halls.length > 4 && <span>+{halls.length - 4} more</span>}
                  </div>
                  <p className="cinema-card__meta">
                    {halls.length} {halls.length === 1 ? 'screen' : 'screens'} · {seats.toLocaleString('en-PK')} seats
                    {c.phone ? ` · ${c.phone}` : ''}
                  </p>
                  <span className="cinema-card__cta">View showtimes →</span>
                </Link>
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
