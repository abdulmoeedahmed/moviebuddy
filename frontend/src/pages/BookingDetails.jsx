import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import Button from '../components/Button.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import Toast from '../components/Toast.jsx';
import LoadingState, { ErrorState } from '../components/LoadingState.jsx';
import useApi from '../hooks/useApi.js';
import useCountdown from '../hooks/useCountdown.js';
import { bookingsApi } from '../api/moviebuddy.js';
import { formatDateTime, formatMoney, hallLabel, seatList } from '../utils/format.js';
import './BookingDetails.css';

const PAYMENT_METHODS = [
  { value: 'easypaisa', label: 'Easypaisa' },
  { value: 'jazzcash', label: 'JazzCash' },
  { value: 'nayapay', label: 'NayaPay' },
  { value: 'sadapay', label: 'SadaPay' },
];
// Older bookings may have been paid by a method no longer offered.
const PAYMENT_LABELS = {
  ...Object.fromEntries(PAYMENT_METHODS.map((m) => [m.value, m.label])),
  card: 'Debit / credit card',
  wallet: 'JazzCash / Easypaisa',
  cash: 'Cash at the cinema',
};

/**
 * One booking.
 *  - pending:   countdown for the seat hold + payment step (POST /confirm)
 *  - confirmed: e-ticket
 *  - cancelled / refunded: summary
 * "Cancel booking" is shown while the API says can_cancel.
 */
export default function BookingDetails() {
  const { ref } = useParams();
  const { data: booking, error, loading, reload, setData } = useApi(() => bookingsApi.get(ref), [ref]);
  const [method, setMethod] = useState('easypaisa');
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState('');
  const closeToast = useCallback(() => setToast(''), []);

  const secondsLeft = useCountdown(booking?.status === 'pending' ? booking.expires_at : null);
  const holdExpired = booking?.status === 'pending' && secondsLeft === 0;

  // When the hold runs out, ask the API: it will report the booking as cancelled.
  useEffect(() => {
    if (holdExpired) {
      const t = setTimeout(reload, 1500);
      return () => clearTimeout(t);
    }
    return undefined;
  }, [holdExpired, reload]);

  const act = async (action, successMessage) => {
    setBusy(true);
    try {
      setData(await action());
      setToast(successMessage);
    } catch (err) {
      setToast(err.message);
      reload();
    } finally {
      setBusy(false);
    }
  };

  const pay = () => act(() => bookingsApi.confirm(ref, method), { icon: 'check', text: 'Payment received. Enjoy the movie!' });
  const cancel = () => {
    const refund = booking.status === 'confirmed';
    const ok = window.confirm(
      refund ? 'Cancel this booking? You will be refunded and the seats released.' : 'Release these seats?'
    );
    if (ok) act(() => bookingsApi.cancel(ref), refund ? 'Booking cancelled and refunded.' : 'Seats released.');
  };

  if (loading && !booking) return <div className="container page-top"><LoadingState label="Loading booking…" /></div>;
  if (error && !booking) {
    return (
      <div className="container page-top">
        <ErrorState title={error.status === 404 ? 'Booking not found' : "Couldn't load booking"} error={error} onRetry={reload} />
      </div>
    );
  }

  const { show } = booking;
  const seatLabels = seatList(booking.seats);

  return (
    <div className="booking-page container page-top">
      <Link className="back-link" to="/bookings">← My bookings</Link>

      <article className={`ticket ticket--${booking.status}`}>
        <header className="ticket__header">
          <div>
            <p className="ticket__eyebrow">Booking reference</p>
            <p className="ticket__ref">{booking.booking_ref}</p>
          </div>
          <StatusBadge status={booking.status} />
        </header>

        <div className="ticket__body">
          <h1 className="ticket__movie">{show.movie.title}</h1>
          <dl className="ticket__grid">
            <div><dt>When</dt><dd>{formatDateTime(show.starts_at)}</dd></div>
            <div><dt>Where</dt><dd>{show.cinema.name}, {show.cinema.area}, {show.cinema.city}</dd></div>
            <div><dt>Hall</dt><dd>{hallLabel(show.hall)}</dd></div>
            <div><dt>Seats</dt><dd>{seatLabels}</dd></div>
          </dl>

          <table className="ticket__prices">
            <tbody>
              {booking.seats.map((s) => (
                <tr key={s.seat_id}>
                  <td>{s.label} <span>{s.seat_type}</span></td>
                  <td>{formatMoney(s.price)}</td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr>
                <td>Total</td>
                <td>{formatMoney(booking.total_amount)}</td>
              </tr>
            </tfoot>
          </table>
        </div>

        {booking.status === 'pending' && (
          <section className="ticket__pay" aria-labelledby="pay-title">
            {holdExpired ? (
              <p className="ticket__notice">Your seat hold has expired. Checking…</p>
            ) : (
              <>
                <div className="ticket__timer" role="timer">
                  Seats held for <strong>{Math.floor(secondsLeft / 60)}:{String(secondsLeft % 60).padStart(2, '0')}</strong>
                </div>
                <h2 id="pay-title" className="ticket__pay-title">Payment method</h2>
                <div className="pay-options" role="radiogroup">
                  {PAYMENT_METHODS.map((m) => (
                    <label key={m.value} className={`pay-option ${method === m.value ? 'is-active' : ''}`}>
                      <input
                        type="radio"
                        name="payment"
                        value={m.value}
                        checked={method === m.value}
                        onChange={() => setMethod(m.value)}
                      />
                      {m.label}
                    </label>
                  ))}
                </div>
                <p className="ticket__demo-note">Demo mode: no real payment is taken.</p>
                <Button size="lg" onClick={pay} disabled={busy}>
                  {busy ? 'Processing…' : `Pay ${formatMoney(booking.total_amount)}`}
                </Button>
              </>
            )}
          </section>
        )}

        {booking.status === 'confirmed' && (
          <p className="ticket__notice ticket__notice--ok">
            Show this reference at the cinema entrance. Paid by {PAYMENT_LABELS[booking.payment_method] ?? booking.payment_method}.
          </p>
        )}
        {booking.status === 'cancelled' && (
          <p className="ticket__notice">These seats were released{booking.cancelled_at ? ` on ${formatDateTime(booking.cancelled_at)}` : ''}.</p>
        )}
        {booking.status === 'refunded' && (
          <p className="ticket__notice">This booking was refunded{booking.cancelled_at ? ` on ${formatDateTime(booking.cancelled_at)}` : ''}.</p>
        )}

        {booking.can_cancel && !holdExpired && (
          <footer className="ticket__footer">
            <Button variant="ghost" size="sm" onClick={cancel} disabled={busy}>
              {booking.status === 'confirmed' ? 'Cancel booking & refund' : 'Release seats'}
            </Button>
          </footer>
        )}
      </article>

      <Toast message={toast} onClose={closeToast} duration={4000} />
    </div>
  );
}
