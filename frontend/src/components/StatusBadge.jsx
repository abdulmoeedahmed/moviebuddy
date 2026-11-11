import './StatusBadge.css';

const LABELS = {
  pending: 'Awaiting payment',
  checking: 'Checking payment',
  confirmed: 'Confirmed',
  cancelled: 'Cancelled',
  rejected: 'Payment rejected',
  refunded: 'Refunded',
};

/**
 * Coloured pill for a booking status. Pass `payment` (the booking's
 * payment_status) to show "Checking payment" / "Payment rejected".
 */
export default function StatusBadge({ status, payment }) {
  const key = payment === 'submitted' ? 'checking' : payment === 'rejected' ? 'rejected' : status;
  return <span className={`status-badge status-badge--${key}`}>{LABELS[key] ?? status}</span>;
}
