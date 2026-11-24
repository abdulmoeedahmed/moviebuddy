import './StatusBadge.css';

const LABELS = {
  pending: 'Awaiting payment',
  checking: 'Checking payment',
  confirmed: 'Confirmed',
  cancelled: 'Cancelled',
  rejected: 'Payment rejected',
  sold: 'Seat sold at cinema',
  refunded: 'Refunded',
};

/**
 * Coloured pill for a booking status. Pass `payment` (the booking's
 * payment_status) to show "Checking payment" / "Payment rejected", and `sold`
 * (seats_sold_at_cinema) for "Seat sold at cinema".
 */
export default function StatusBadge({ status, payment, sold = false }) {
  const key = sold ? 'sold' : payment === 'submitted' ? 'checking' : payment === 'rejected' ? 'rejected' : status;
  return <span className={`status-badge status-badge--${key}`}>{LABELS[key] ?? status}</span>;
}
