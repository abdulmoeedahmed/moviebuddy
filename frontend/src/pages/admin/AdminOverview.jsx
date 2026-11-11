import { useState } from 'react';
import { Link } from 'react-router-dom';
import LoadingState, { ErrorState } from '../../components/LoadingState.jsx';
import useApi from '../../hooks/useApi.js';
import { adminApi } from '../../api/admin.js';
import { formatMoney } from '../../utils/format.js';
import './AdminOverview.css';

/** Dashboard home: headline numbers, revenue for the last 7 days, top movies. */
export default function AdminOverview() {
  const { data: s, error, loading, reload } = useApi(() => adminApi.stats(7), []);

  if (loading && !s) return <LoadingState label="Loading dashboard…" />;
  if (error) return <ErrorState title="Couldn't load stats" error={error} onRetry={reload} />;

  const tiles = [
    { label: 'Revenue (all time)', value: formatMoney(s.revenue_total), sub: `${s.tickets_sold} tickets sold` },
    { label: 'Revenue (7 days)', value: formatMoney(s.revenue_last_7_days), sub: 'confirmed bookings' },
    { label: 'Payments to check', value: s.payments_to_check, sub: 'customers sent money: approve or reject', to: '/admin/bookings?payment=submitted' },
    { label: 'Bookings', value: s.bookings_confirmed, sub: `${s.bookings_pending - s.payments_to_check} awaiting payment · ${s.bookings_refunded} refunded` },
    { label: 'Upcoming shows', value: s.upcoming_shows, sub: `${s.cinemas} cinemas · ${s.halls} halls`, to: '/admin/shows' },
    { label: 'Movies', value: s.movies_now_showing, sub: `now showing · ${s.movies_coming_soon} coming soon`, to: '/admin/movies' },
    { label: 'Customers', value: s.customers, sub: 'registered accounts' },
  ];

  return (
    <>
      <header className="admin-head">
        <div>
          <h1>Overview</h1>
          <p>Revenue counts confirmed bookings only.</p>
        </div>
      </header>

      <div className="kpi-grid">
        {tiles.map((t) => {
          const body = (
            <>
              <span className="kpi__label">{t.label}</span>
              <span className="kpi__value">{t.value}</span>
              <span className="kpi__sub">{t.sub}</span>
            </>
          );
          return t.to ? (
            <Link key={t.label} to={t.to} className="kpi kpi--link">{body}</Link>
          ) : (
            <div key={t.label} className="kpi">{body}</div>
          );
        })}
      </div>

      <div className="overview-grid">
        <section className="panel" aria-labelledby="rev-title">
          <h2 id="rev-title" className="panel__title">Daily revenue · last 7 days</h2>
          <RevenueChart days={s.daily_revenue} />
        </section>

        <section className="panel" aria-labelledby="top-title">
          <h2 id="top-title" className="panel__title">Top movies</h2>
          {s.top_movies.length === 0 ? (
            <p className="panel__empty">No confirmed bookings yet.</p>
          ) : (
            <table className="admin-table top-table">
              <thead>
                <tr><th>Movie</th><th className="num">Tickets</th><th className="num">Revenue</th></tr>
              </thead>
              <tbody>
                {s.top_movies.map((m) => (
                  <tr key={m.slug}>
                    <td className="wrap"><Link to={`/movies/${m.slug}`}>{m.title}</Link></td>
                    <td className="num">{m.tickets}</td>
                    <td className="num">{formatMoney(m.revenue)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </section>
      </div>
    </>
  );
}

/** Single-series bar chart. Hover/focus a bar for its exact values; a table follows for screen readers. */
function RevenueChart({ days }) {
  const [active, setActive] = useState(null);
  const max = Math.max(...days.map((d) => d.revenue), 0);
  const ticks = max > 0 ? [max, max / 2, 0] : [0];
  const label = (iso) =>
    new Date(`${iso}T00:00:00`).toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric' });

  return (
    <figure className="chart">
      <div className="chart__plot">
        <div className="chart__axis" aria-hidden="true">
          {ticks.map((t) => <span key={t}>{compactMoney(t)}</span>)}
        </div>
        <div className="chart__bars" onMouseLeave={() => setActive(null)}>
          {days.map((d, i) => {
            const pct = max > 0 ? (d.revenue / max) * 100 : 0;
            return (
              <button
                key={d.date}
                type="button"
                className={`chart__col ${active === i ? 'is-active' : ''}`}
                onMouseEnter={() => setActive(i)}
                onFocus={() => setActive(i)}
                onBlur={() => setActive(null)}
                aria-label={`${label(d.date)}: ${formatMoney(d.revenue)}, ${d.tickets} tickets`}
              >
                <span className="chart__bar" style={{ height: `${pct}%` }} />
                {active === i && (
                  <span className="chart__tip" role="tooltip">
                    <strong>{formatMoney(d.revenue)}</strong>
                    <span>{d.tickets} tickets · {label(d.date)}</span>
                  </span>
                )}
              </button>
            );
          })}
        </div>
        <span aria-hidden="true" />
        <div className="chart__labels" aria-hidden="true">
          {days.map((d) => <span key={d.date}>{label(d.date)}</span>)}
        </div>
      </div>
      <table className="sr-only">
        <caption>Daily revenue, last 7 days</caption>
        <thead><tr><th>Day</th><th>Revenue</th><th>Tickets</th></tr></thead>
        <tbody>
          {days.map((d) => (
            <tr key={d.date}><td>{d.date}</td><td>{formatMoney(d.revenue)}</td><td>{d.tickets}</td></tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}

function compactMoney(n) {
  if (n >= 1000) return `Rs ${(n / 1000).toFixed(n >= 10000 ? 0 : 1)}k`;
  return `Rs ${Math.round(n)}`;
}
