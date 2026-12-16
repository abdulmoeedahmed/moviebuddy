import LoadingState, { ErrorState } from '../../components/LoadingState.jsx';
import Button from '../../components/Button.jsx';
import useApi from '../../hooks/useApi.js';
import { adminApi } from '../../api/admin.js';
import { formatDateTime } from '../../utils/format.js';

/** Everyone waiting for MovieBuddy to open (from /waitlist): the number to show cinemas. */
export default function AdminWaitlist() {
  const { data: w, error, loading, reload } = useApi(() => adminApi.waitlist(), []);

  if (loading && !w) return <LoadingState label="Loading waitlist…" />;
  if (error) return <ErrorState title="Couldn't load the waitlist" error={error} onRetry={reload} />;

  const download = () => {
    const esc = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
    const rows = [['#', 'Name', 'Mobile', 'E-mail', 'Favourite cinema', 'Came from', 'Joined']]
      .concat([...w.entries].reverse().map((e, i) => [i + 1, e.name, e.phone, e.email, e.favourite_cinema, e.source, formatDateTime(e.created_at)]));
    const blob = new Blob(['﻿' + rows.map((r) => r.map(esc).join(',')).join('\r\n')], { type: 'text/csv;charset=utf-8' });
    const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(blob), download: 'moviebuddy-waitlist.csv' });
    a.click();
    URL.revokeObjectURL(a.href);
  };

  return (
    <>
      <header className="admin-head">
        <div>
          <h1>Waitlist</h1>
          <p>People who joined at <strong>/waitlist</strong>. Show cinemas these numbers.</p>
        </div>
        <Button onClick={download} disabled={!w.total}>Download spreadsheet</Button>
      </header>

      <div className="kpi-grid">
        <div className="kpi"><span className="kpi__label">People waiting</span><span className="kpi__value">{w.total}</span><span className="kpi__sub">one per mobile number</span></div>
        <div className="kpi"><span className="kpi__label">Last 7 days</span><span className="kpi__value">{w.last_7_days}</span><span className="kpi__sub">new sign-ups</span></div>
      </div>

      <div className="overview-grid">
        <CountPanel title="Cinema they go to most" rows={w.by_cinema} total={w.total} />
        <CountPanel title="Where they came from" rows={w.by_source} total={w.total} />
      </div>

      <section className="panel" style={{ marginTop: 24 }}>
        <h2 className="panel__title">Everyone, newest first</h2>
        {w.entries.length === 0 ? (
          <p className="muted">Nobody yet. Share the waitlist link on Instagram.</p>
        ) : (
          <div className="table-wrap">
            <table className="admin-table">
              <thead><tr><th className="num">#</th><th>Name</th><th>Mobile</th><th>E-mail</th><th>Cinema</th><th>From</th><th>Joined</th></tr></thead>
              <tbody>
                {w.entries.map((e, i) => (
                  <tr key={e.id}>
                    <td className="num">{w.total - i}</td>
                    <td><strong>{e.name}</strong></td>
                    <td>{e.phone}</td>
                    <td>{e.email ?? '–'}</td>
                    <td>{e.favourite_cinema ?? '–'}</td>
                    <td>{e.source ?? '–'}</td>
                    <td>{formatDateTime(e.created_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  );
}

function CountPanel({ title, rows, total }) {
  return (
    <section className="panel">
      <h2 className="panel__title">{title}</h2>
      {rows.length === 0 ? <p className="muted">No answers yet.</p> : (
        <ul className="wl-counts">
          {rows.map((r) => (
            <li key={r.label}>
              <span>{r.label}</span>
              <span className="wl-counts__bar"><i style={{ width: `${Math.round((r.count / total) * 100)}%` }} /></span>
              <strong>{r.count}</strong>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
