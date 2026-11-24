import { useEffect, useState } from 'react';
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
 * Look for the transaction ID in the wallet app, then reserve the exact seats with the cinema
 * (like a phone booking) and tick "Seats confirmed with cinema" before Approve works.
 * If a seat was already sold at the cinema's counter: "Sold at cinema" (money goes back,
 * the customer picks other seats).
 */
export default function AdminBookings() {
  const { notify, paymentsVersion } = useOutletContext();
  const [params, setParams] = useSearchParams();
  const filter = params.get('payment') === 'submitted' ? 'payment' : params.get('status') ?? '';
  const [page, setPage] = useState(1);
  const query = filter === 'payment' ? { payment: 'submitted' } : { status: filter };
  const { data, error, loading, reload } = useApi(
    () => adminApi.listBookings({ ...query, page, page_size: 25 }),
    [filter, page]
  );
  const [busyRef, setBusyRef] = useState('');
  // payments whose seats the admin has reserved with the cinema (ticked)
  const [cinemaOk, setCinemaOk] = useState(() => new Set());
  const keyOf = (b) => b.payment_group || b.booking_ref;
  const toggleCinemaOk = (b) =>
    setCinemaOk((prev) => {
      const next = new Set(prev);
      if (next.has(keyOf(b))) next.delete(keyOf(b));
      else next.add(keyOf(b));
      return next;
    });

  // A payment came in or was handled elsewhere: refresh the list by itself
  useEffect(() => {
    if (paymentsVersion > 0) reload();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [paymentsVersion]);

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

  // Bookings paid with one transfer (same payment group) on this page
  const groupOf = (b) =>
    b.payment_group && b.payment_status === 'submitted'
      ? (data?.items ?? []).filter((x) => x.payment_group === b.payment_group && x.payment_status === 'submitted')
      : [b];
  const groupTotal = (g) => g.reduce((sum, x) => sum + Number(x.total_amount), 0);

  const approve = (b) => {
    const g = groupOf(b);
    const refs = g.map((x) => x.booking_ref).join(', ');
    const ok = window.confirm(
      `Approve ${refs}?\n\nOnly approve if ${formatMoney(groupTotal(g))} from ${spacedNumber(b.payer_account)} ` +
      `with transaction ID ${b.transaction_id} is in MovieBuddy's ${PAYMENT_LABELS[b.payment_method]} account.` +
      (g.length > 1 ? `\n\nThis one transfer paid for ${g.length} bookings; all of them are confirmed.` : '')
    );
    if (ok) run(b, () => adminApi.approvePayment(b.booking_ref), `${refs} confirmed.`);
  };

  // The cinema says some of these seats were sold at its counter: they show as taken from now on
  const soldAtCinema = (b) => {
    const g = groupOf(b);
    const refs = g.map((x) => x.booking_ref).join(', ');
    const seats = g.flatMap((x) => x.seats);          // every seat in this payment, with its id
    const answer = window.prompt(
      `Which seats in ${refs} did the cinema already sell?\n` +
      'Separate them with commas. They will show as taken on the seat map.',
      seats.map((s) => s.label).join(', ')
    );
    if (answer === null) return;
    const wanted = new Set(answer.split(/[\s,]+/).filter(Boolean).map((l) => l.toUpperCase()));
    const ids = seats.filter((s) => wanted.has(s.label.toUpperCase())).map((s) => s.seat_id);
    if (ids.length === 0) {
      notify(`None of those are seats in ${refs}.`);
      return;
    }
    const ok = window.confirm(
      `Mark ${seats.filter((s) => ids.includes(s.seat_id)).map((s) => s.label).join(', ')} as sold at the cinema?\n\n` +
      'The booking is cancelled and the customer is asked to choose other seats.\n\n' +
      `Remember to send ${formatMoney(groupTotal(g))} back to ${spacedNumber(b.payer_account)} ` +
      `(${PAYMENT_LABELS[b.payment_method]}).`
    );
    if (ok) {
      run(b, () => adminApi.rejectPayment(b.booking_ref, null, ids), `${refs}: customer asked to choose other seats.`);
    }
  };

  const reject = (b) => {
    const refs = groupOf(b).map((x) => x.booking_ref).join(', ');
    const reason = window.prompt(
      `Reject the payment for ${refs}? The seats are released.\n\nReason shown to the customer:`,
      'No payment with this transaction ID reached our account.'
    );
    if (reason && reason.trim().length >= 3) {
      run(b, () => adminApi.rejectPayment(b.booking_ref, reason.trim()), `${refs} rejected.`);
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
              ? 'Customers say they sent money. Find each transaction ID in the wallet app, reserve the seats with the cinema, then approve.'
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
                  const group = groupOf(b);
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
                            {group.length > 1 && (
                              <div className="paid-together">
                                Paid together: {group.length} bookings · {formatMoney(groupTotal(group))}
                              </div>
                            )}
                          </>
                        ) : (
                          <span className="muted">{b.payment_method ? PAYMENT_LABELS[b.payment_method] : '—'}</span>
                        )}
                      </td>
                      <td><StatusBadge status={b.status} payment={b.payment_status} sold={b.seats_sold_at_cinema} /></td>
                      <td>
                        <div className="actions">
                          {checking && (
                            <div className="payment-check">
                              <label className="check cinema-check">
                                <input
                                  type="checkbox"
                                  checked={cinemaOk.has(keyOf(b))}
                                  onChange={() => toggleCinemaOk(b)}
                                />
                                Seats confirmed with cinema
                              </label>
                              <div className="actions">
                                <Button
                                  size="sm"
                                  onClick={() => approve(b)}
                                  disabled={busy || !cinemaOk.has(keyOf(b))}
                                  title={cinemaOk.has(keyOf(b)) ? undefined : 'Reserve these seats with the cinema first, then tick the box'}
                                >
                                  Approve
                                </Button>
                                <Button size="sm" variant="ghost" onClick={() => soldAtCinema(b)} disabled={busy}>
                                  Sold at cinema
                                </Button>
                                <Button size="sm" variant="ghost" onClick={() => reject(b)} disabled={busy}>Reject</Button>
                              </div>
                            </div>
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
