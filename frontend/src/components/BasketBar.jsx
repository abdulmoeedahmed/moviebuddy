import { useCallback, useEffect, useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import Icon from './Icon.jsx';
import useCountdown from '../hooks/useCountdown.js';
import { bookingsApi } from '../api/moviebuddy.js';
import { useAuth } from '../context/AuthContext.jsx';
import { formatMoney } from '../utils/format.js';
import './BasketBar.css';

// Pages that already show the basket (or where the bar would get in the way)
const HIDDEN = ['/shows/', '/bookings/', '/login', '/admin'];

/**
 * While a signed-in customer has seats held but not paid (their "basket"),
 * a small bar follows them round the site: how many films, the total, the
 * time left on the hold, and a Checkout button. So after "Book another film"
 * they can always get back to paying for everything at once.
 */
export default function BasketBar() {
  const { user } = useAuth();
  const { pathname } = useLocation();
  const [items, setItems] = useState([]);

  const load = useCallback(async () => {
    if (!user || user.role === 'admin') return setItems([]);
    try {
      setItems((await bookingsApi.list({ payment: 'unpaid', page_size: 10 })).items);
    } catch {
      /* keep what we had */
    }
  }, [user]);

  useEffect(() => {
    load();
  }, [load, pathname]);

  const deadline = items.length ? items.map((b) => b.expires_at).sort()[0] : null;
  const secondsLeft = useCountdown(deadline);
  useEffect(() => {
    if (deadline && secondsLeft === 0) load(); // the hold ran out: the basket empties
  }, [deadline, secondsLeft, load]);

  if (!items.length || secondsLeft === 0 || HIDDEN.some((p) => pathname.startsWith(p))) return null;

  const total = items.reduce((sum, b) => sum + Number(b.total_amount), 0);
  const latest = items[0]; // newest first
  return (
    <div className="basket-bar" role="region" aria-label="Your basket">
      <Icon name="ticket" className="basket-bar__icon" />
      <div className="basket-bar__info">
        <strong>{items.length} {items.length === 1 ? 'film' : 'films'} · {formatMoney(total)}</strong>
        <span>Seats held for {Math.floor(secondsLeft / 60)}:{String(secondsLeft % 60).padStart(2, '0')}</span>
      </div>
      <Link className="basket-bar__go" to={`/bookings/${latest.booking_ref}`}>
        Checkout <span aria-hidden="true">→</span>
      </Link>
    </div>
  );
}
