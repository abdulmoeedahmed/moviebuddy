import { useState } from 'react';
import CinemaTicket from './CinemaTicket.jsx';
import './TicketStack.css';

/**
 * Several bookings (films) shown as a stack of tickets. Tapping the ticket
 * (or the one peeking out behind it) brings the next film to the front.
 * The only hint is subtle: the tickets peeking out behind, and a row of small
 * dots under the stack (one per film, the current one lit).
 */
export default function TicketStack({ bookings, front: frontProp, onFront }) {
  // controlled when the page passes `front`/`onFront` (so other parts can follow the pick)
  const [ownFront, setOwnFront] = useState(bookings[0].booking_ref);
  const front = frontProp ?? ownFront;
  const setFront = (ref) => (onFront ? onFront(ref) : setOwnFront(ref));
  const refs = bookings.map((b) => b.booking_ref);
  const frontRef = refs.includes(front) ? front : refs[0];
  const order = [frontRef, ...refs.filter((r) => r !== frontRef)];
  const next = () => setFront(order[1]);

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
              title={depth === 0 ? 'Tap to see your next film' : undefined}
              onClick={depth === 0 ? next : () => setFront(b.booking_ref)}
            >
              <CinemaTicket booking={b} />
            </div>
          );
        })}
      </div>

      <div className="tstack__dots" role="tablist" aria-label="Your films">
        {bookings.map((b) => (
          <button
            key={b.booking_ref}
            type="button"
            role="tab"
            aria-selected={b.booking_ref === frontRef}
            aria-label={b.show.movie.title}
            className={b.booking_ref === frontRef ? 'is-active' : ''}
            onClick={() => setFront(b.booking_ref)}
          />
        ))}
      </div>
    </div>
  );
}
