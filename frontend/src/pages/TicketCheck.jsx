import { useCallback, useEffect, useState } from 'react';
import { Link, useLocation, useParams } from 'react-router-dom';
import Button from '../components/Button.jsx';
import Icon from '../components/Icon.jsx';
import LoadingState from '../components/LoadingState.jsx';
import { adminApi } from '../api/admin.js';
import { useAuth } from '../context/AuthContext.jsx';
import { formatDateTime, hallLabel, seatList } from '../utils/format.js';
import './TicketCheck.css';

/**
 * Door check: the page a ticket's QR opens (/t/<code>).
 * Staff (admin accounts) see whether the ticket is valid and tap "Admit";
 * the first admit marks it used, so a copy of the same QR shows "Already used".
 * Anyone else (e.g. the customer scanning their own QR) gets a short note.
 */
const LOOK = {
  valid: { tone: 'ok', icon: 'check', title: 'Valid ticket' },
  admitted: { tone: 'ok', icon: 'check', title: 'Admitted' },
  already_used: { tone: 'bad', icon: 'alert', title: 'Already used' },
  not_confirmed: { tone: 'bad', icon: 'alert', title: 'Not confirmed' },
  show_over: { tone: 'bad', icon: 'alert', title: 'Show is over' },
  invalid: { tone: 'bad', icon: 'alert', title: 'Fake or invalid' },
};

export default function TicketCheck() {
  const { code } = useParams();
  const location = useLocation();
  const { user, checking } = useAuth();
  const isStaff = user?.role === 'admin';
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const run = useCallback(
    async (admit) => {
      setBusy(true);
      setError('');
      try {
        setResult(await (admit ? adminApi.admitTicket(code) : adminApi.checkTicket(code)));
      } catch (err) {
        setError(err.message);
      } finally {
        setBusy(false);
      }
    },
    [code]
  );

  useEffect(() => {
    if (isStaff) run(false);
  }, [isStaff, run]);

  if (checking) return <div className="container page-top"><LoadingState /></div>;

  if (!isStaff) {
    return (
      <section className="tcheck container page-top">
        <div className="tcheck__card">
          <Icon name="ticket" className="tcheck__big-icon" />
          <h1 className="tcheck__title">MovieBuddy e-ticket</h1>
          <p className="tcheck__text">Show this QR code to the staff at the cinema entrance.</p>
          <p className="tcheck__small">
            Cinema staff: <Link to={`/login?next=${encodeURIComponent(location.pathname)}`}>sign in</Link> to check this ticket.
          </p>
        </div>
      </section>
    );
  }

  const look = result ? LOOK[result.result] : null;
  const b = result?.booking;
  return (
    <section className="tcheck container page-top">
      <div className={`tcheck__card ${look ? `tcheck__card--${look.tone}` : ''}`} aria-live="polite">
        {!result && !error && <LoadingState label="Checking ticket…" />}
        {error && <p className="tcheck__text" role="alert">{error}</p>}

        {look && (
          <>
            <div className="tcheck__verdict">
              <Icon name={look.icon} className="tcheck__big-icon" />
              <h1 className="tcheck__title">{look.title}</h1>
            </div>
            <p className="tcheck__text">{result.message}</p>
            {result.checked_in_at && (
              <p className="tcheck__small">Scanned in: {formatDateTime(result.checked_in_at)}</p>
            )}
          </>
        )}

        {b && (
          <dl className="tcheck__details">
            <div><dt>Film</dt><dd>{b.show.movie.title}</dd></div>
            <div><dt>Show</dt><dd>{formatDateTime(b.show.starts_at)}</dd></div>
            <div><dt>Cinema</dt><dd>{b.show.cinema.name} · {hallLabel(b.show.hall)}</dd></div>
            <div><dt>Seats</dt><dd>{seatList(b.seats)}</dd></div>
            <div><dt>Name</dt><dd>{b.customer.full_name}</dd></div>
            <div><dt>Booking</dt><dd className="tcheck__ref">{b.booking_ref}</dd></div>
          </dl>
        )}

        {result?.result === 'valid' && (
          <Button size="lg" onClick={() => run(true)} disabled={busy}>
            {busy ? 'Admitting…' : `Admit ${b.seats.length} ${b.seats.length === 1 ? 'person' : 'people'}`}
          </Button>
        )}
        <p className="tcheck__small">
          <Link to="/admin/tickets">Check another ticket</Link>
        </p>
      </div>
    </section>
  );
}
