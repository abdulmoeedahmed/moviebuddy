import { formatDay, formatTime } from '../utils/format.js';
import './CinemaTicket.css';

/**
 * The booking as a printed cinema ticket: dark card stock with perforated edges,
 * a tear-off stub carrying the booking number, the MovieBuddy reel in an orange
 * block and a faint projector beam across the film title.
 * Pending / cancelled / refunded bookings get a rubber stamp over the ticket.
 */
const STAMPS = {
  pending: 'Awaiting payment',
  checking: 'Checking payment',
  rejected: 'Payment rejected',
  sold: 'Seat sold at cinema',
  cancelled: 'Cancelled',
  refunded: 'Refunded',
};

export default function CinemaTicket({ booking }) {
  const { show } = booking;
  const seats = booking.seats.map((s) => s.label);
  const key =
    booking.seats_sold_at_cinema ? 'sold'
      : booking.payment_status === 'submitted' ? 'checking'
      : booking.payment_status === 'rejected' ? 'rejected'
        : booking.status;
  const stamp = STAMPS[key];
  const voided = booking.status === 'cancelled' || booking.status === 'refunded';

  return (
    <div className={`cticket-wrap ${voided ? 'is-void' : ''}`}>
      <article className="cticket" aria-label={`Ticket for ${show.movie.title}, booking ${booking.booking_ref}`}>
        <div className="cticket__main">
          <div className="cticket__top">
            <span>MovieBuddy presents</span>
            <span className="cticket__name">{booking.customer?.full_name}</span>
          </div>

          <div className="cticket__feature">
            <span className="cticket__beam" aria-hidden="true" />
            <ReelMark className="cticket__logo" />
            <div className="cticket__titles">
              <p className="cticket__label">{show.movie.status === 'coming_soon' ? 'Advance booking' : 'Now showing'}</p>
              <h1 className="cticket__movie">{show.movie.title}</h1>
            </div>
          </div>

          <dl className="cticket__grid">
            <div className="cticket__cinema">
              <dt>Cinema</dt>
              <dd>{show.cinema.name}</dd>
              <dd className="cticket__small">{show.cinema.area}, {show.cinema.city}</dd>
            </div>
            <div>
              <dt>Date &amp; time</dt>
              <dd>{formatDay(show.starts_at)}</dd>
              <dd className="cticket__small">Show {formatTime(show.starts_at)}</dd>
            </div>
            <div>
              <dt>Hall</dt>
              <dd>{show.hall.name}</dd>
            </div>
            <div>
              <dt>Seats</dt>
              <dd className="cticket__seats">
                {seats.map((s) => <span key={s}>{s}</span>)}
              </dd>
            </div>
          </dl>
        </div>

        <div className="cticket__stub">
          <ReelMark className="cticket__stub-logo" small />
          <p className="cticket__label">Booking no.</p>
          <p className="cticket__ref">{booking.booking_ref}</p>
          <p className="cticket__stub-film">{show.movie.title}</p>
          <Barcode value={booking.booking_ref} />
          <p className="cticket__brand">
            <span>Entertainment</span> <em>made easy</em>
          </p>
        </div>

        {stamp && <span className={`cticket__stamp cticket__stamp--${key}`}>{stamp}</span>}
      </article>
    </div>
  );
}

/** The MovieBuddy reel (same drawing as the navbar logo) in an orange block. */
function ReelMark({ className, small = false }) {
  const holes = [0, 1, 2, 3, 4].map((k) => {
    const a = (k * 2 * Math.PI) / 5 - Math.PI / 2;
    return [(12 + Math.cos(a) * 6.2).toFixed(2), (12 + Math.sin(a) * 6.2).toFixed(2)];
  });
  return (
    <span className={`${className} ${small ? 'is-small' : ''}`} aria-hidden="true">
      <svg viewBox="0 0 24 24">
        <g className="cticket__reel">
          <circle cx="12" cy="12" r="10.5" fill="currentColor" />
          {holes.map(([x, y]) => <circle key={x + y} cx={x} cy={y} r="2.6" className="cticket__hole" />)}
          <circle cx="12" cy="12" r="1.3" className="cticket__hole" />
        </g>
      </svg>
    </span>
  );
}

/** Decorative barcode drawn from the booking number (not meant for scanning). */
function Barcode({ value }) {
  const bars = [];
  let x = 0;
  for (const ch of value) {
    const c = ch.charCodeAt(0);
    for (let i = 0; i < 3; i += 1) {
      const w = ((c >> (i * 2)) & 3) * 0.6 + 0.8;
      bars.push(<rect key={`${x}`} x={x.toFixed(2)} y="0" width={w.toFixed(2)} height="30" />);
      x += w + (((c >> i) & 1) ? 1.6 : 1);
    }
  }
  return (
    <svg className="cticket__barcode" viewBox={`0 0 ${x.toFixed(2)} 30`} preserveAspectRatio="none" aria-hidden="true">
      {bars}
    </svg>
  );
}
