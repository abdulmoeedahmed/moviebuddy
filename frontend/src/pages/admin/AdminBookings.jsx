import { useState } from 'react';
import { Link, useOutletContext, useSearchParams } from 'react-router-dom';
import Button from '../../components/Button.jsx';
import StatusBadge from '../../components/StatusBadge.jsx';
import LoadingState, { ErrorState } from '../../components/LoadingState.jsx';
import useApi from '../../hooks/useApi.js';
import { adminApi } from '../../api/admin.js';
import { formatDateTime, formatMoney, seatList } from '../../utils/format.js';
import { PAYMENT_LABELS, spacedNumber } from '../BookingDetails.jsx';
import { Pager } from './AdminMovies.jsx';

// value '' = all; 'payment' = waiting for an admin to check the wallet
const FILTERS = [
  { value: '', label: 'All statuses' },
  { value: 'payment', label: 'Payments to check' },
  { value: 'confirmed', label: 'Confirmed' },
  { value: 'pending', label: 'Pending' },
  { value: 'cancelled', label: 'Cancelled' },
  { value: 'refunded', label: 'Refunded' },
];

/**
 * Every customer's bookings, newest first.
 * Payments to check: the customer says they sent money to MovieBuddy's wallet.
 * Look for the transaction ID in the wallet app, then Approve or Reject.
 */
export default function AdminBookings() {
  const { notify } = useOutletContext();
  const [params, setParams] = useSearchParams();
  const filter = params.get('payment') === 'submitted' ? 'payment' : params.get('status') ?? '';
  const [page, setPage] = useState(1);
  const query = filter === 'payment' ? { payment: 'submitted' } : { status: filter };
  const { data, error, loading, reload } = useApi(
    () => adminApi.listBookings({ ...query, page, page_size: 25 }),
    [filter, page]
  );
  const [busyRef, setBusyRef] = useState('');

  const setFilter = (value) => {
    setPage(1);
    if (value === 'payment') setParams({ payment: 'submitted' });
    else if (value) setParams({ status: value });
    else setParams({});
  };

  const run = async (b, action, done) => {
    setBusyRef(b.booking_ref);
    try {
      await action();
      notify(done);
      reload();
    } catch (err) {
      notify(err.message);
    } finally {
      setBusyRef('');
    }
  };

  const approve = (b) => {
    const ok = window.confirm(
      `Approve ${b.booking_ref}?\n\nOnly approve if ${formatMoney(b.total_amount)} from ${spacedNumber(b.payer_account)} ` +
      `with transaction ID ${b.transaction_id} is in MovieBuddy's ${PAYMENT_LABELS[b.payment_method]} account.`
    );
    if (ok) run(b, () => adminApi.approvePayment(b.booking_ref), `${b.booking_ref} confirmed.`);
  };

  const reject = (b) => {
    const reason = window.prompt(
      `Reject the payment for ${b.booking_ref}? The seats are released.\n\nReason shown to the customer:`,
      'No payment with this transaction ID reached our account.'
    );
    if (reason && reason.trim().length >= 3) {
      run(b, () => adminApi.rejectPayment(b.booking_ref, reason.trim()), `${b.booking_ref} rejected.`);
    }
  };

  const cancel = (b) => {
    const refund = b.status === 'confirmed';
    const note = refund && b.payer_account
      ? `\n\nRemember to send ${formatMoney(b.total_amount)} back to ${spacedNumber(b.payer_account)} (${PAYMENT_LABELS[b.payment_method]}).`
      : '';
    if (!window.confirm(`${refund ? 'Refund' : 'Cancel'} booking ${b.booking_ref} for ${b.customer.full_name}?${note}`)) return;
    run(b, () => adminApi.cancelBooking(b.booking_ref), `${b.booking_ref} ${refund ? 'refunded' : 'cancelled'}.`);
  };

  return (
    <>
      <header className="admin-head">
        <div>
          <h1>Bookings</h1>
          <p>
            {filter === 'payment'
              ? 'Customers say they sent money. Find each transaction ID in the wallet app, then approve or reject.'
              : data ? `${data.total} bookings` : ' '}
          </p>
        </div>
      </header>

      <div className="admin-toolbar">
        <select value={filter} onChange={(e) => setFilter(e.target.value)} aria-label="Filter">
          {FILTERS.map((f) => <option key={f.value} value={f.value}>{f.label}</option>)}
        </select>
      </div>

      {loading && !data ? (
        <LoadingState />
      ) : error ? (
        <ErrorState error={error} onRetry={reload} />
      ) : data.items.length === 0 ? (
        <p className="empty-note">{filter === 'payment' ? 'No payments waiting to be checked.' : 'No bookings.'}</p>
      ) : (
        <>
          <div className="table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Reference</th><th>Customer</th><th>Show</th><th>Seats</th>
                  <th className="num">Total</th><th>Payment</th><th>Status</th><th><span className="sr-only">Actions</span></th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((b) => {
                  const checking = b.payment_status === 'submitted';
                  const canCancel = !checking && (b.status === 'pending' || (b.status === 'confirmed' &&
                    b.show.status === 'scheduled' && new Date(b.show.starts_at) > Date.now()));
                  const busy = busyRef === b.booking_ref;
                  return (
                    <tr key={b.booking_ref}>
                      <td>
                        <Link to={`/bookings/${b.booking_ref}`}><code>{b.booking_ref}</code></Link>
                        <div className="muted">{formatDateTime(b.created_at)}</div>
                      </td>
                      <td className="wrap">
                        {b.customer.full_name}
                        <div className="muted">{b.customer.email}</div>
                      </td>
                      <td className="wrap">
                        {b.show.movie.title}
                        <div className="muted">{b.show.cinema.name} · {formatDateTime(b.show.starts_at)}</div>
                      </td>
                      <td className="wrap">{seatList(b.seats)}</td>
                      <td className="num">{formatMoney(b.total_amount)}</td>
                      <td className="wrap">
                        {b.transaction_id ? (
                          <>
                            {PAYMENT_LABELS[b.payment_method] ?? b.payment_method}
                            <div><code>{b.transaction_id}</code></div>
                            <div className="muted">from {spacedNumber(b.payer_account)}</div>
                          </>
                        ) : (
                          <span className="muted">{b.payment_method ? PAYMENT_LABELS[b.payment_method] : '—'}</span>
                        )}
                      </td>
                      <td><StatusBadge status={b.status} payment={b.payment_status} /></td>
                      <td>
                        <div className="actions">
                          {checking && (
                            <>
                              <Button size="sm" onClick={() => approve(b)} disabled={busy}>Approve</Button>
                              <Button size="sm" variant="ghost" onClick={() => reject(b)} disabled={busy}>Reject</Button>
                            </>
                          )}
                          {canCancel && (
                            <Button size="sm" variant="ghost" onClick={() => cancel(b)} disabled={busy}>
                              {b.status === 'confirmed' ? 'Refund' : 'Cancel'}
                            </Button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <Pager page={page} pages={data.pages} onPage={setPage} />
        </>
      )}
    </>
  );
}
