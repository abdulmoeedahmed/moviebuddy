import { useCallback, useEffect, useMemo, useState } from 'react';
import { createPortal } from 'react-dom';
import { Link, useLocation, useNavigate, useParams } from 'react-router-dom';
import SeatMap from '../components/SeatMap.jsx';
import Button from '../components/Button.jsx';
import Toast from '../components/Toast.jsx';
import LoadingState, { ErrorState } from '../components/LoadingState.jsx';
import useApi from '../hooks/useApi.js';
import { bookingsApi, showsApi } from '../api/moviebuddy.js';
import { useAuth } from '../context/AuthContext.jsx';
import { formatDateTime, formatMoney, hallLabel, seatList } from '../utils/format.js';
import './SeatSelection.css';
import Icon from '../components/Icon.jsx';

const MAX_SEATS = 10; // same limit as the API

/**
 * Seat selection for one show. Picking seats is free; "Continue" calls
 * POST /bookings, which holds the seats and opens the booking (payment) page.
 */
export default function SeatSelection() {
  const { showId } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  const { isAuthenticated } = useAuth();
  // Seats picked before signing in are restored when the customer comes back.
  const pendingKey = `moviebuddy.pendingSeats.${showId}`;
  const [selected, setSelected] = useState(() => {
    try {
      const saved = JSON.parse(sessionStorage.getItem(pendingKey) ?? '[]');
      return new Set(Array.isArray(saved) ? saved.filter(Number.isInteger) : []);
    } catch {
      return new Set();
    }
  });
  // Clear the saved copy once restored (in an effect: initialisers may run twice in dev).
  useEffect(() => {
    try {
      sessionStorage.removeItem(pendingKey);
    } catch {
      /* ignore */
    }
  }, [pendingKey]);
  const [submitting, setSubmitting] = useState(false);
  const [toast, setToast] = useState('');
  const [overlap, setOverlap] = useState(''); // "you already have a show then" warning
  const [held, setHeld] = useState(null); // just booked: { booking, films, total } -> checkout or book more

  const { data, error, loading, reload } = useApi(() => showsApi.seatMap(showId), [showId]);
  const closeToast = useCallback(() => setToast(''), []);

  const seatsById = useMemo(() => {
    const map = new Map();
    data?.rows.forEach((r) => r.seats.forEach((s) => map.set(s.id, s)));
    return map;
  }, [data]);

  // Keep only seats that are still free (matters for a selection restored after sign-in).
  useEffect(() => {
    if (!seatsById.size) return;
    setSelected((prev) => {
      const still = [...prev].filter((id) => seatsById.get(id)?.status === 'available');
      return still.length === prev.size ? prev : new Set(still);
    });
  }, [seatsById]);

  const chosen = [...selected].map((id) => seatsById.get(id)).filter(Boolean);
  const total = chosen.reduce((sum, s) => sum + s.price, 0);

  const toggle = useCallback((seat) => {
    setSelected((prev) => {
      const next = new Set(prev);
      if (next.has(seat.id)) next.delete(seat.id);
      else if (next.size < MAX_SEATS) next.add(seat.id);
      return next;
    });
  }, []);

  // "Pick best seats": the API scans the 2D seat matrix and returns up to 3
  // options, best first. Clicking again cycles to the next option.
  const [bestCount, setBestCount] = useState(2);
  const [accessible, setAccessible] = useState(false);
  const [bestState, setBestState] = useState({ key: '', options: [], index: -1 });
  const [finding, setFinding] = useState(false);

  const pickBest = async () => {
    const key = `${bestCount}|${accessible}`;
    let { options, index } = bestState.key === key ? bestState : { options: [], index: -1 };
    if (!options.length || index + 1 >= options.length) {
      setFinding(true);
      try {
        options = (await showsApi.bestSeats(showId, bestCount, accessible)).options;
        index = -1;
      } catch (err) {
        setToast(err.message);
        return;
      } finally {
        setFinding(false);
      }
    }
    if (!options.length) {
      setToast(`No ${bestCount} seats together are free. Try fewer seats.`);
      setBestState({ key, options: [], index: -1 });
      return;
    }
    const next = index + 1;
    setSelected(new Set(options[next].seats.map((s) => s.id)));
    setBestState({ key, options, index: next });
    setToast(`Option ${next + 1} of ${options.length}: ${options[next].seats.map((s) => s.label).join(', ')}`);
  };

  const proceed = async (allowOverlap = false) => {
    if (!isAuthenticated) {
      try {
        sessionStorage.setItem(pendingKey, JSON.stringify([...selected]));
      } catch {
        /* storage unavailable: the customer just re-selects */
      }
      navigate(`/login?next=${encodeURIComponent(location.pathname)}`);
      return;
    }
    setSubmitting(true);
    try {
      const booking = await bookingsApi.create(Number(showId), [...selected], { allowOverlap });
      // Ask what next: pay now, or add another film and pay for all of them at once
      let basket = [booking];
      try {
        basket = (await bookingsApi.list({ payment: 'unpaid', page_size: 10 })).items;
      } catch {
        /* the dialog still works with just this booking */
      }
      setHeld({
        booking,
        films: basket.length || 1,
        total: (basket.length ? basket : [booking]).reduce((sum, b) => sum + Number(b.total_amount), 0),
      });
    } catch (err) {
      if (err.details?.overlap) {
        // They already have a show at this time: fine if the tickets are for someone else.
        setOverlap(err.message);
        return;
      }
      setToast(err.message);
      if (err.status === 409) {
        // Someone else got some of these seats: refresh the map and drop the taken ones.
        const taken = new Set(err.details?.seats ?? []);
        setSelected((prev) => new Set([...prev].filter((id) => !taken.has(seatsById.get(id)?.label))));
        reload();
      }
    } finally {
      setSubmitting(false);
    }
  };

  if (loading && !data) return <div className="container page-top"><LoadingState label="Loading seats…" /></div>;
  if (error && !data) {
    return (
      <div className="container page-top">
        <ErrorState title={error.status === 404 ? 'Show not found' : "Couldn't load seats"} error={error} onRetry={reload} />
      </div>
    );
  }

  const { show, rows } = data;
  const closed = show.status !== 'scheduled' || new Date(show.starts_at) <= new Date();

  return (
    <div className="seat-page container page-top">
      <Link className="back-link" to={`/movies/${show.movie.slug}`}>← {show.movie.title}</Link>

      <header className="seat-page__header">
        <h1>{show.movie.title}</h1>
        <p>
          {show.cinema.name}, {show.cinema.area} · {hallLabel(show.hall)} ·{' '}
          <strong>{formatDateTime(show.starts_at)}</strong>
        </p>
        <p className="seat-page__left">{show.seats_left} of {show.capacity} seats left</p>
      </header>

      {closed ? (
        <ErrorState title="Booking closed" error={{ message: 'This show is no longer open for booking.' }} />
      ) : (
        <>
          <div className="best-picker">
            <label>
              Seats together
              <select value={bestCount} onChange={(e) => setBestCount(Number(e.target.value))}>
                {Array.from({ length: MAX_SEATS }, (_, i) => i + 1).map((n) => <option key={n}>{n}</option>)}
              </select>
            </label>
            <label className="check">
              <input type="checkbox" checked={accessible} onChange={(e) => setAccessible(e.target.checked)} />
              Include wheelchair spaces
            </label>
            <Button size="sm" variant="secondary" icon={<Icon name="sparkle" />} onClick={pickBest} disabled={finding}>
              {bestState.options.length && bestState.key === `${bestCount}|${accessible}` ? 'Next best' : 'Pick best seats'}
            </Button>
          </div>

          <SeatMap rows={rows} colCount={data.col_count} selected={selected} onToggle={toggle} maxReached={selected.size >= MAX_SEATS} />

          <div className="seat-summary" aria-live="polite">
            <div className="seat-summary__info">
              {chosen.length ? (
                <>
                  <span className="seat-summary__seats">
                    {seatList(chosen)}
                  </span>
                  <span className="seat-summary__total">
                    {chosen.length} {chosen.length === 1 ? 'seat' : 'seats'} · {formatMoney(total)}
                  </span>
                </>
              ) : (
                <span className="seat-summary__hint">Select up to {MAX_SEATS} seats</span>
              )}
              <span className="seat-summary__policy">Tickets are non-refundable once paid</span>
            </div>
            <Button size="lg" disabled={!chosen.length || submitting} onClick={() => proceed()}>
              {submitting ? 'Holding seats…' : isAuthenticated ? 'Continue' : 'Sign in to continue'}
            </Button>
          </div>
        </>
      )}

      {held && createPortal(
        <div className="overlap" role="alertdialog" aria-labelledby="held-title" aria-describedby="held-text">
          <div className="overlap__card held">
            <Icon name="check" className="overlap__icon held__icon" />
            <h2 id="held-title" className="overlap__title">Seats held</h2>
            <p className="held__film">
              {held.booking.show.movie.title} · {held.booking.seats.map((s) => s.label).join(', ')}
            </p>
            <p id="held-text" className="overlap__text">
              Your seats are held for 10 minutes. Watching another film too? Add it now and pay for everything in one go.
            </p>
            {held.films > 1 && (
              <p className="held__basket">
                <span>In your basket: {held.films} films</span>
                <strong>{formatMoney(held.total)}</strong>
              </p>
            )}
            <div className="held__actions">
              <Button size="lg" to={`/bookings/${held.booking.booking_ref}`}>
                Proceed to checkout
              </Button>
              <Button size="lg" variant="secondary" to="/#now-showing">
                Book another film
              </Button>
            </div>
          </div>
        </div>,
        document.body
      )}

      {overlap && createPortal(
        <div className="overlap" role="alertdialog" aria-labelledby="overlap-title" aria-describedby="overlap-text">
          <div className="overlap__card">
            <Icon name="clock" className="overlap__icon" />
            <h2 id="overlap-title" className="overlap__title">You already have a show then</h2>
            <p id="overlap-text" className="overlap__text">{overlap}</p>
            <p className="overlap__text">Booking for someone else? You can still go ahead.</p>
            <div className="overlap__actions">
              <Button variant="ghost" onClick={() => setOverlap('')}>Cancel</Button>
              <Button
                disabled={submitting}
                onClick={() => {
                  setOverlap('');
                  proceed(true);
                }}
              >
                Book anyway
              </Button>
            </div>
          </div>
        </div>,
        document.body
      )}

      <Toast message={toast} onClose={closeToast} duration={4500} />
    </div>
  );
}
