import { useEffect, useState } from 'react';
import { Link, useOutletContext } from 'react-router-dom';
import LoadingState, { ErrorState } from '../../components/LoadingState.jsx';
import Button from '../../components/Button.jsx';
import Modal from '../../components/Modal.jsx';
import Icon from '../../components/Icon.jsx';
import FormField from '../../components/FormField.jsx';
import useApi from '../../hooks/useApi.js';
import { adminApi } from '../../api/admin.js';
import { moviesApi } from '../../api/moviebuddy.js';
import { formatDate, formatDateTime } from '../../utils/format.js';

/**
 * Cinema listings (migration 026). Every morning MovieBuddy reads the showtimes on the
 * cinemas' own websites and adds or removes its shows to match (app.services.listings).
 * Here: what the last check did, a "Check now" button, and the titles the cinemas list
 * that aren't on MovieBuddy yet (add as a film, "same film as", or ignore).
 */
const CERTIFICATES = ['G', 'PG', 'PG-13', 'R', 'NC-17'];
const KINDS = [
  ['added', 'Shows added'],
  ['removed', 'Shows removed'],
  ['kept_booked', 'Kept: already booked'],
  ['skipped', 'Not added'],
];

export default function AdminListings() {
  const { notify } = useOutletContext();
  const { data, error, loading, reload } = useApi(() => adminApi.listings(), []);
  const { data: films } = useApi(() => moviesApi.list({ page_size: 100, sort: 'title' }), []);
  const [adding, setAdding] = useState(null);       // title being added as a new film
  const [linkTo, setLinkTo] = useState({});         // title_key -> chosen film slug
  const [busy, setBusy] = useState('');

  // while a check runs, look again every 5 s
  useEffect(() => {
    if (!data?.running) return undefined;
    const t = setTimeout(reload, 5000);
    return () => clearTimeout(t);
  }, [data, reload]);

  if (loading && !data) return <LoadingState label="Loading cinema listings…" />;
  if (error) return <ErrorState title="Couldn't load cinema listings" error={error} onRetry={reload} />;

  const act = async (key, fn, message) => {
    setBusy(key);
    try {
      await fn();
      notify(message);
      reload();
    } catch (err) {
      notify(err.message);
    } finally {
      setBusy('');
    }
  };

  const last = data.runs[0];
  const running = data.running || busy === 'check';

  return (
    <>
      <header className="admin-head">
        <div>
          <h1>Cinema listings</h1>
          <p>
            Every morning MovieBuddy reads the showtimes on the cinemas' own websites (Cinepax, Nueplex,
            CineGold) and adds or removes shows to match. A show someone has booked is never removed.
          </p>
        </div>
        <Button
          icon={<Icon name="refresh" />}
          disabled={running}
          onClick={() => act('check', () => adminApi.checkListings(), 'Checking the cinemas. This takes about a minute.')}
        >
          {running ? 'Checking…' : 'Check now'}
        </Button>
      </header>

      <section className="panel" style={{ marginBottom: 24 }}>
        <h2 className="panel__title">Last check</h2>
        {!last ? (
          <p className="muted">No check yet. The first one runs tomorrow at 6 am, or press Check now.</p>
        ) : (
          <LastRun run={last} running={data.running} />
        )}
      </section>

      <section className="panel" style={{ marginBottom: 24 }}>
        <h2 className="panel__title">Films the cinemas list that aren't on MovieBuddy</h2>
        {data.titles.length === 0 ? (
          <p className="muted">None. Every film the cinemas list is on MovieBuddy.</p>
        ) : (
          <>
            <p className="muted" style={{ marginTop: 0 }}>
              Add it as a new film, or if it's a film you already have under another name (CineGold
              writes "Dune" for Dune: Part Three) choose it under <strong>Same film as</strong>. Its
              shows are added straight after.
            </p>
            <div className="table-wrap">
              <table className="admin-table">
                <thead>
                  <tr><th>Cinema's title</th><th>Listed by</th><th>Release</th><th>Same film as</th><th /></tr>
                </thead>
                <tbody>
                  {data.titles.map((t) => (
                    <tr key={t.title_key}>
                      <td className="wrap">
                        <div className="listings-title">
                          {t.details.poster_url && <img src={t.details.poster_url} alt="" loading="lazy" />}
                          <div>
                            <strong>{t.sample_title}</strong>
                            {t.details.duration_minutes && <div className="muted">{t.details.duration_minutes} min</div>}
                          </div>
                        </div>
                      </td>
                      <td className="wrap">{t.sources.join(', ')}</td>
                      <td>{t.details.release_date ? formatDate(t.details.release_date) : '–'}</td>
                      <td>
                        <div className="listings-link">
                          <select
                            value={linkTo[t.title_key] ?? ''}
                            onChange={(e) => setLinkTo({ ...linkTo, [t.title_key]: e.target.value })}
                            aria-label={`Same film as, for ${t.sample_title}`}
                          >
                            <option value="">Choose a film…</option>
                            {(films?.items ?? []).map((m) => <option key={m.slug} value={m.slug}>{m.title}</option>)}
                          </select>
                          <Button
                            size="sm"
                            variant="secondary"
                            disabled={!linkTo[t.title_key] || busy === t.title_key}
                            onClick={() => act(t.title_key, () => adminApi.linkTitle(t.title_key, linkTo[t.title_key]),
                              `Linked. Its shows are being added.`)}
                          >
                            Link
                          </Button>
                        </div>
                      </td>
                      <td>
                        <div className="actions">
                          <Button size="sm" onClick={() => setAdding(t)}>Add film</Button>
                          <Button
                            size="sm"
                            variant="ghost"
                            disabled={busy === t.title_key}
                            onClick={() => act(t.title_key, () => adminApi.ignoreTitle(t.title_key), `Ignored “${t.sample_title}”.`)}
                          >
                            Ignore
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </>
        )}
      </section>

      {data.runs.length > 1 && (
        <section className="panel">
          <h2 className="panel__title">Earlier checks</h2>
          <ul className="listings-sites">
            {data.runs.slice(1).map((r) => (
              <li key={r.id}>
                <span>{formatDateTime(r.started_at)}</span>
                <span className="muted">{r.trigger === 'admin' ? 'Check now' : 'Every morning'}</span>
                <span className={`pill pill--${r.ok ? 'active' : 'cancelled'}`}>{r.ok ? 'OK' : 'Problem'}</span>
                <span className="muted">
                  {KINDS.map(([k, label]) => `${r.summary?.counts?.[k] ?? 0} ${label.toLowerCase()}`).join(' · ')}
                </span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <AddFilm
        title={adding}
        onClose={() => setAdding(null)}
        onAdded={(slug) => {
          setAdding(null);
          notify('Film added. Its shows are being added.');
          reload();
          return slug;
        }}
      />
    </>
  );
}

function LastRun({ run, running }) {
  const s = run.summary || {};
  return (
    <>
      <p style={{ marginTop: 0 }}>
        {running && !run.finished_at ? 'Checking now…' : formatDateTime(run.started_at)}
        {' · '}
        <span className="muted">{run.trigger === 'admin' ? 'Check now' : 'Every morning'}</span>
        {run.finished_at && (
          <span className={`pill pill--${run.ok ? 'active' : 'cancelled'}`} style={{ marginLeft: 10 }}>
            {run.ok ? 'All cinemas read' : 'A cinema could not be read'}
          </span>
        )}
      </p>
      {s.error && <p className="muted" title={s.error}>Something went wrong during this check, so nothing was changed. Press Check now to try again.</p>}
      {s.sites && (
        <ul className="listings-sites">
          {s.sites.map((site) => (
            <li key={site.source}>
              <strong>{site.source}</strong>
              <span className="muted">
                {site.error
                  ? `Couldn't read the website, so nothing was changed there (${site.error})`
                  : `${site.shows_listed} showtimes over ${site.days_read} days`}
              </span>
            </li>
          ))}
        </ul>
      )}
      {s.counts && (
        <div className="kpi-grid" style={{ marginTop: 16 }}>
          {KINDS.map(([k, label]) => (
            <div className="kpi" key={k}>
              <span className="kpi__label">{label}</span>
              <span className="kpi__value">{s.counts[k] ?? 0}</span>
            </div>
          ))}
        </div>
      )}
      {KINDS.filter(([k]) => k !== 'added' && s.lists?.[k]?.length).map(([k, label]) => (
        <details className="listings-detail" key={k}>
          <summary>{label}</summary>
          <ul>
            {s.lists[k].map((x, i) => (
              <li key={i}>
                {x.film} · {x.cinema}, {x.hall} · {formatDateTime(x.starts_at)}
                {x.reason ? ` · ${x.reason}` : ''}
              </li>
            ))}
          </ul>
        </details>
      ))}
      {s.lists?.kept_booked?.length > 0 && (
        <p className="muted">
          A cinema stopped listing a show that customers have booked. Check with the cinema; if it's
          really off, cancel it on the <Link to="/admin/shows">Shows</Link> page (customers are e-mailed).
        </p>
      )}
      {s.films_updated?.length > 0 && (
        <details className="listings-detail">
          <summary>Film details updated from Cinepax</summary>
          <ul>{s.films_updated.map((f) => <li key={f}>{f}</li>)}</ul>
        </details>
      )}
    </>
  );
}

function AddFilm({ title, onClose, onAdded }) {
  const [name, setName] = useState('');
  const [certificate, setCertificate] = useState('');
  const [error, setError] = useState('');
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    if (title) {
      setName(title.suggested_title);
      setCertificate('');
      setError('');
    }
  }, [title]);

  const save = async () => {
    setSaving(true);
    setError('');
    try {
      const res = await adminApi.addFilmFromTitle(title.title_key, name, certificate);
      onAdded(res.slug);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      open={Boolean(title)}
      title="Add film"
      onClose={onClose}
      footer={(
        <>
          <Button variant="secondary" onClick={onClose}>Cancel</Button>
          <Button onClick={save} disabled={saving || !name.trim() || !certificate}>{saving ? 'Adding…' : 'Add film'}</Button>
        </>
      )}
    >
      {title && (
        <div style={{ display: 'grid', gap: 16 }}>
          <p className="muted" style={{ margin: 0 }}>
            From the cinema: <strong>{title.sample_title}</strong>
            {title.details.release_date ? ` · ${formatDate(title.details.release_date)}` : ''}
            {title.details.duration_minutes ? ` · ${title.details.duration_minutes} min` : ''}.
            Poster, runtime and story come from the cinema when it published them; edit anything later on the Movies page.
          </p>
          <FormField label="Title on MovieBuddy">
            <input value={name} onChange={(e) => setName(e.target.value)} maxLength={200} />
          </FormField>
          <FormField label="Certificate" hint="Cinemas don't publish it reliably: check the poster or trailer.">
            <select value={certificate} onChange={(e) => setCertificate(e.target.value)}>
              <option value="">Choose…</option>
              {CERTIFICATES.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
          </FormField>
          {error && <p className="auth__error" role="alert" style={{ margin: 0 }}>{error}</p>}
        </div>
      )}
    </Modal>
  );
}
