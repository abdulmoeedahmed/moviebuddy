import { useState } from 'react';
import CinemaTicket from './CinemaTicket.jsx';
import { formatDateTime, formatMoney } from '../utils/format.js';
import './TicketStack.css';

/**
 * Several bookings (films) in the basket, shown as a stack of tickets.
 * The list beside it picks which ticket sits in front; the others fan out
 * behind it, and switching slides the chosen one forward.
 */
export default function TicketStack({ bookings, front: frontProp, onFront }) {
  // controlled when the page passes `front`/`onFront` (so other parts can follow the pick)
  const [ownFront, setOwnFront] = useState(bookings[0].booking_ref);
  const front = frontProp ?? ownFront;
  const setFront = (ref) => (onFront ? onFront(ref) : setOwnFront(ref));
  const refs = bookings.map((b) => b.booking_ref);
  const frontRef = refs.includes(front) ? front : refs[0];
  const order = [frontRef, ...refs.filter((r) => r !== frontRef)];

  return (
    <div className="tstack" style={{ '--count': bookings.length }}>
      <div className="tstack__deck">
        {bookings.map((b) => {
          const depth = order.indexOf(b.booking_ref);
          return (
            <div
              key={b.booking_ref}
              className={`tstack__card ${depth === 0 ? 'is-front' : ''}`}
              style={{ '--depth': depth }}
              aria-hidden={depth !== 0}
              onClick={depth ? () => setFront(b.booking_ref) : undefined}
            >
              <CinemaTicket booking={b} />
            </div>
          );
        })}
      </div>

      <div className="tstack__side">
        <p className="tstack__label">Your films · {bookings.length}</p>
        <ul className="tstack__list" role="tablist" aria-label="Your films">
          {bookings.map((b) => (
            <li key={b.booking_ref}>
              <button
                type="button"
                role="tab"
                aria-selected={b.booking_ref === frontRef}
                className={`tstack__item ${b.booking_ref === frontRef ? 'is-active' : ''}`}
                onClick={() => setFront(b.booking_ref)}
              >
                <span className="tstack__film">{b.show.movie.title}</span>
                <span className="tstack__meta">{formatDateTime(b.show.starts_at)}</span>
                <span className="tstack__meta">
                  {b.seats.map((s) => s.label).join(', ')} · {formatMoney(b.total_amount)}
                </span>
              </button>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
