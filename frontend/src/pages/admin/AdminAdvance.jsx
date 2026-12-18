import { useState } from 'react';
import { Link, useOutletContext } from 'react-router-dom';
import LoadingState, { ErrorState } from '../../components/LoadingState.jsx';
import Button from '../../components/Button.jsx';
import useApi from '../../hooks/useApi.js';
import { adminApi } from '../../api/admin.js';
import { formatDate } from '../../utils/format.js';

/**
 * Advance booking, cinema by cinema (migration 024). A coming-soon film can be booked
 * only at the cinemas switched on here. Steps for a cinema:
 *   1. add the film's shows at that cinema (Shows page), as the cinema published them;
 *   2. switch the cinema on here: customers see those shows and can book them.
 * Once the film is "Now showing" these switches no longer matter.
 */
export default function AdminAdvance() {
  const { notify } = useOutletContext();
  const { data: films, error, loading, reload } = useApi(() => adminApi.advanceBooking(), []);
  const [busy, setBusy] = useState(null);

  if (loading && !films) return <LoadingState label="Loading films…" />;
  if (error) return <ErrorState title="Couldn't load advance booking" error={error} onRetry={reload} />;

  const toggle = async (film, cinema) => {
    const key = `${film.slug}:${cinema.cinema_id}`;
    setBusy(key);
    try {
      if (cinema.is_open) {
        await adminApi.closeAdvance(film.slug, cinema.cinema_id);
        notify(`Advance booking closed for ${film.title} at ${cinema.name}.`);
      } else {
        await adminApi.openAdvance(film.slug, cinema.cinema_id);
        notify(
          cinema.upcoming_shows
            ? `Advance booking open for ${film.title} at ${cinema.name}.`
            : `Opened for ${film.title} at ${cinema.name}. Add its shows there so customers can book.`
        );
      }
      reload();
    } catch (err) {
      notify(err.message);
    } finally {
      setBusy(null);
    }
  };

  return (
    <>
      <header className="admin-head">
        <div>
          <h1>Advance booking</h1>
          <p>
            Coming-soon films can be booked only at the cinemas switched on here. Their shows are added
            by themselves from the cinemas' websites (<Link to="/admin/listings">Cinema listings</Link>);
            when a cinema starts selling a film it says <strong>On sale at the cinema</strong>: check, then press Open.
          </p>
        </div>
      </header>

      {films.length === 0 ? (
        <section className="panel"><p className="muted">No coming-soon films right now.</p></section>
      ) : (
        <section className="panel">
          <div className="table-wrap">
            <table className="admin-table">
              <thead>
                <tr><th>Film</th><th>In cinemas</th><th>Cinema</th><th className="num">Shows added</th><th>Advance booking</th></tr>
              </thead>
              <tbody>
                {films.map((film) =>
                  film.cinemas.map((c, i) => {
                    const key = `${film.slug}:${c.cinema_id}`;
                    return (
                      <tr key={key}>
                        {i === 0 && (
                          <>
                            <td rowSpan={film.cinemas.length} className="wrap">
                              <strong>{film.title}</strong>
                              {!film.has_runtime && <div className="muted">Add its runtime (Movies) before adding shows</div>}
                            </td>
                            <td rowSpan={film.cinemas.length}>{formatDate(film.release_date)}</td>
                          </>
                        )}
                        <td>{c.name}<div className="muted">{c.area}</div></td>
                        <td className="num">
                          {c.upcoming_shows}
                          {c.upcoming_shows > 0 && !c.is_open && <div className="on-sale">On sale at the cinema</div>}
                        </td>
                        <td>
                          <div className="actions" style={{ justifyContent: 'flex-start', alignItems: 'center', gap: 10 }}>
                            <span className={`pill pill--${c.is_open ? 'active' : 'inactive'}`}>
                              {c.is_open ? 'Open' : 'Not open'}
                            </span>
                            <Button
                              size="sm"
                              variant={c.is_open ? 'ghost' : 'secondary'}
                              disabled={busy === key}
                              onClick={() => toggle(film, c)}
                            >
                              {busy === key ? '…' : c.is_open ? 'Close' : 'Open'}
                            </Button>
                          </div>
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </>
  );
}
