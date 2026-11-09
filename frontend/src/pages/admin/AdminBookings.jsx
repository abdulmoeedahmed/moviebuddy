import { useState } from 'react';
import { Link, useOutletContext } from 'react-router-dom';
import Button from '../../components/Button.jsx';
import StatusBadge from '../../components/StatusBadge.jsx';
import LoadingState, { ErrorState } from '../../components/LoadingState.jsx';
import useApi from '../../hooks/useApi.js';
import { adminApi } from '../../api/admin.js';
import { formatDateTime, formatMoney, seatList } from '../../utils/format.js';
import { Pager } from './AdminMovies.jsx';

const STATUSES = ['', 'confirmed', 'pending', 'cancelled', 'refunded'];

/** Every customer's bookings, newest first; admins can cancel/refund. */
export default function AdminBookings() {
  const { notify } = useOutletContext();
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const { data, error, loading, reload } = useApi(
    () => adminApi.listBookings({ status, page, page_size: 25 }),
    [status, page]
  );

  const cancel = async (b) => {
    const refund = b.status === 'confirmed';
    if (!window.confirm(`${refund ? 'Refund' : 'Cancel'} booking ${b.booking_ref} for ${b.customer.full_name}?`)) return;
    try {
      await adminApi.cancelBooking(b.booking_ref);
      notify(`${b.booking_ref} ${refund ? 'refunded' : 'cancelled'}.`);
      reload();
    } catch (err) {
      notify(err.message);
    }
  };

  return (
    <>
      <header className="admin-head">
        <div>
          <h1>Bookings</h1>
          <p>{data ? `${data.total} bookings` : ' '}</p>
        </div>
      </header>

      <div className="admin-toolbar">
        <select value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} aria-label="Status">
          {STATUSES.map((s) => <option key={s} value={s}>{s ? s[0].toUpperCase() + s.slice(1) : 'All statuses'}</option>)}
        </select>
      </div>

      {loading && !data ? (
        <LoadingState />
      ) : error ? (
        <ErrorState error={error} onRetry={reload} />
      ) : data.items.length === 0 ? (
        <p className="empty-note">No bookings.</p>
      ) : (
        <>
          <div className="table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Reference</th><th>Customer</th><th>Show</th><th>Seats</th>
                  <th className="num">Total</th><th>Status</th><th><span className="sr-only">Actions</span></th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((b) => (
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
                    <td><StatusBadge status={b.status} /></td>
                    <td>
                      <div className="actions">
                        {(b.status === 'pending' || (b.status === 'confirmed' && b.show.status === 'scheduled' &&
                          new Date(b.show.starts_at) > Date.now())) && (
                          <Button size="sm" variant="ghost" onClick={() => cancel(b)}>
                            {b.status === 'confirmed' ? 'Refund' : 'Cancel'}
                          </Button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <Pager page={page} pages={data.pages} onPage={setPage} />
        </>
      )}
    </>
  );
}
