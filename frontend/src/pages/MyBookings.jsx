import { useState } from 'react';
import { Link } from 'react-router-dom';
import Poster from '../components/Poster.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import Button from '../components/Button.jsx';
import LoadingState, { ErrorState } from '../components/LoadingState.jsx';
import useApi from '../hooks/useApi.js';
import { bookingsApi } from '../api/moviebuddy.js';
import { formatDateTime, formatMoney, seatList } from '../utils/format.js';
import './MyBookings.css';

const FILTERS = [
  { value: '', label: 'All' },
  { value: 'confirmed', label: 'Confirmed' },
  { value: 'pending', label: 'Awaiting payment' },
  { value: 'cancelled', label: 'Cancelled' },
  { value: 'refunded', label: 'Refunded' },
];

/** The signed-in user's bookings (GET /bookings), newest first. */
export default function MyBookings() {
  const [status, setStatus] = useState('');
  const { data, error, loading, reload } = useApi(
    () => bookingsApi.list({ status, page_size: 50 }),
    [status]
  );

  return (
    <div className="my-bookings container page-top">
      <h1 className="my-bookings__title">My Bookings</h1>

      <div className="my-bookings__filters" role="group" aria-label="Filter by status">
        {FILTERS.map((f) => (
          <button
            key={f.value}
            type="button"
            className={`genre-chip ${status === f.value ? 'is-active' : ''}`}
            aria-pressed={status === f.value}
            onClick={() => setStatus(f.value)}
          >
            {f.label}
          </button>
        ))}
      </div>

      {loading && !data ? (
        <LoadingState label="Loading your bookings…" />
      ) : error ? (
        <ErrorState title="Couldn't load bookings" error={error} onRetry={reload} />
      ) : data.items.length === 0 ? (
        <div className="my-bookings__empty">
          <p>{status ? 'No bookings with this status.' : "You haven't booked anything yet."}</p>
          <Button to="/#now-showing">Browse movies</Button>
        </div>
      ) : (
        <ul className="booking-list">
          {data.items.map((b) => (
            <li key={b.booking_ref}>
              <Link to={`/bookings/${b.booking_ref}`} className="booking-item">
                <div className="booking-item__poster">
                  <Poster movie={b.show.movie} />
                </div>
                <div className="booking-item__info">
                  <div className="booking-item__top">
                    <h2>{b.show.movie.title}</h2>
                    <StatusBadge status={b.status} payment={b.payment_status} sold={b.seats_sold_at_cinema} />
                  </div>
                  <p>{formatDateTime(b.show.starts_at)}</p>
                  <p>{b.show.cinema.name} · {b.show.hall.name}</p>
                  <p className="booking-item__seats">
                    {seatList(b.seats)} · <strong>{formatMoney(b.total_amount)}</strong>
                  </p>
                  <p className="booking-item__ref">{b.booking_ref}</p>
                </div>
              </Link>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
