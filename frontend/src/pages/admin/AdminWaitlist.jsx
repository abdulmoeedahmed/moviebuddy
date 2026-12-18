import { useState } from 'react';
import LoadingState, { ErrorState } from '../../components/LoadingState.jsx';
import Modal from '../../components/Modal.jsx';
import Button from '../../components/Button.jsx';
import useApi from '../../hooks/useApi.js';
import { adminApi } from '../../api/admin.js';
import { formatDateTime } from '../../utils/format.js';

/** Everyone waiting for MovieBuddy to open (from /waitlist): the number to show cinemas. */
export default function AdminWaitlist() {
  const { data: w, error, loading, reload } = useApi(() => adminApi.waitlist(), []);
  const [confirming, setConfirming] = useState(false);
  const [sending, setSending] = useState(false);
  const [result, setResult] = useState(null);

  if (loading && !w) return <LoadingState label="Loading waitlist…" />;
  if (error) return <ErrorState title="Couldn't load the waitlist" error={error} onRetry={reload} />;

  const download = () => {
    const esc = (v) => `"${String(v ?? '').replace(/"/g, '""')}"`;
    const rows = [['#', 'Name', 'E-mail', 'Favourite cinema', 'Came from', 'Joined']]
      .concat([...w.entries].reverse().map((e, i) => [i + 1, e.name, e.email, e.favourite_cinema, e.source, formatDateTime(e.created_at)]));
    const blob = new Blob(['﻿' + rows.map((r) => r.map(esc).join(',')).join('\r\n')], { type: 'text/csv;charset=utf-8' });
    const a = Object.assign(document.createElement('a'), { href: URL.createObjectURL(blob), download: 'moviebuddy-waitlist.csv' });
    a.click();
    URL.revokeObjectURL(a.href);
  };

  const toEmail = w.total - w.launch_emailed;
  const sendLaunch = async () => {
    setSending(true);
    try {
      const res = await adminApi.launchEmail();
      setResult(res.left ? `Sent ${res.sent}. ${res.left} still to go: press again tomorrow (Gmail sends about 500 a day).`
                         : `Sent ${res.sent}. Everyone on the waitlist has been told.`);
      reload();
    } catch (err) {
      setResult(err.message || "Couldn't send. Try again.");
    } finally {
      setSending(false);
      setConfirming(false);
    }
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
        <div className="kpi"><span className="kpi__label">People waiting</span><span className="kpi__value">{w.total}</span><span className="kpi__sub">one per e-mail</span></div>
        <div className="kpi"><span className="kpi__label">Last 7 days</span><span className="kpi__value">{w.last_7_days}</span><span className="kpi__sub">new sign-ups</span></div>
        <div className="kpi"><span className="kpi__label">Told we're open</span><span className="kpi__value">{w.launch_emailed}</span><span className="kpi__sub">launch e-mail sent</span></div>
      </div>

      <section className="panel" style={{ marginBottom: 24 }}>
        <h2 className="panel__title">Launch day</h2>
        <p className="muted" style={{ marginTop: 0 }}>
          On launch day, after the site is open to everyone, send each person on the waitlist one
          e-mail: <em>"MovieBuddy is open"</em> with a button to book. Nobody gets it twice.
        </p>
        <Button onClick={() => setConfirming(true)} disabled={!toEmail || sending}>
          {toEmail ? `E-mail ${toEmail} ${toEmail === 1 ? 'person' : 'people'}: we're open` : w.total ? 'Everyone has been told' : 'Nobody on the waitlist yet'}
        </Button>
        {result && <p className="muted" role="status" style={{ marginBottom: 0 }}>{result}</p>}
      </section>

      <Modal
        open={confirming}
        title="Send the launch e-mail?"
        onClose={() => setConfirming(false)}
        footer={(
          <>
            <Button variant="secondary" onClick={() => setConfirming(false)}>Not yet</Button>
            <Button onClick={sendLaunch} disabled={sending}>{sending ? 'Sending…' : 'Send it'}</Button>
          </>
        )}
      >
        <p style={{ margin: 0 }}>
          {Math.min(toEmail, 400)} {toEmail === 1 ? 'person' : 'people'} will get “MovieBuddy is open” now.
          Only send this once the site is open to everyone, or they'll land on the waitlist page again.
        </p>
      </Modal>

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
              <thead><tr><th className="num">#</th><th>Name</th><th>E-mail</th><th>Cinema</th><th>From</th><th>Joined</th></tr></thead>
              <tbody>
                {w.entries.map((e, i) => (
                  <tr key={e.id}>
                    <td className="num">{w.total - i}</td>
                    <td><strong>{e.name}</strong></td>
                    <td>{e.email}</td>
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
