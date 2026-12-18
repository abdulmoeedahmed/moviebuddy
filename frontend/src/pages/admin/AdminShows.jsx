import { useMemo, useState } from 'react';
import { Link, useOutletContext } from 'react-router-dom';
import Button from '../../components/Button.jsx';
import Modal from '../../components/Modal.jsx';
import FormField from '../../components/FormField.jsx';
import LoadingState, { ErrorState } from '../../components/LoadingState.jsx';
import useApi from '../../hooks/useApi.js';
import { adminApi } from '../../api/admin.js';
import { Pager } from './AdminMovies.jsx';
import {
  CINEMA_TIME_ZONE, cinemaLocalToIso, formatDateTime, formatMoney, formatTime, isoToCinemaLocal,
} from '../../utils/format.js';

const VIEWS = {
  upcoming: { label: 'Upcoming', query: { all_cinemas: true } },
  cancelled: { label: 'Cancelled', query: { status: 'cancelled', include_past: true } },
  all: { label: 'All (incl. past)', query: { status: 'all', include_past: true } },
};

/** Schedule shows, change price/time, cancel (refunds) or delete. */
export default function AdminShows() {
  const { notify } = useOutletContext();
  const [view, setView] = useState('upcoming');
  const [cinemaId, setCinemaId] = useState('');
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState(null); // null | 'new' | show

  const cinemas = useApi(() => adminApi.listCinemas(), []);
  const { data, error, loading, reload } = useApi(
    () => adminApi.listShows({ ...VIEWS[view].query, cinema_id: cinemaId, page, page_size: 25 }),
    [view, cinemaId, page]
  );

  const run = async (action, message) => {
    try {
      await action();
      notify(message);
      reload();
    } catch (err) {
      notify(err.message);
    }
  };

  const now = Date.now();

  return (
    <>
      <header className="admin-head">
        <div>
          <h1>Shows</h1>
          <p>Times are in cinema time ({CINEMA_TIME_ZONE}).</p>
        </div>
        <Button icon="＋" onClick={() => setEditing('new')}>Schedule show</Button>
      </header>

      <div className="admin-toolbar">
        <select value={view} onChange={(e) => { setView(e.target.value); setPage(1); }} aria-label="Which shows">
          {Object.entries(VIEWS).map(([v, { label }]) => <option key={v} value={v}>{label}</option>)}
        </select>
        <select value={cinemaId} onChange={(e) => { setCinemaId(e.target.value); setPage(1); }} aria-label="Cinema">
          <option value="">All cinemas</option>
          {(cinemas.data ?? []).map((c) => <option key={c.id} value={c.id}>{c.name} ({c.area})</option>)}
        </select>
      </div>

      {loading && !data ? (
        <LoadingState />
      ) : error ? (
        <ErrorState error={error} onRetry={reload} />
      ) : data.items.length === 0 ? (
        <p className="empty-note">No shows here.</p>
      ) : (
        <>
          <div className="table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>When</th><th>Movie</th><th>Cinema / hall</th><th className="num">Price</th>
                  <th className="num">Sold</th><th>Status</th><th><span className="sr-only">Actions</span></th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((s) => {
                  const sold = s.capacity - s.seats_left;
                  const upcoming = s.status === 'scheduled' && new Date(s.starts_at) > now;
                  return (
                    <tr key={s.id}>
                      <td>
                        <strong>{formatDateTime(s.starts_at)}</strong>
                        <div className="muted">until {formatTime(s.ends_at)}</div>
                      </td>
                      <td><Link to={`/movies/${s.movie.slug}`}>{s.movie.title}</Link></td>
                      <td>
                        {s.cinema.name}
                        <div className="muted">{s.hall.name} · {s.hall.hall_type.toUpperCase()}</div>
                      </td>
                      <td className="num">{formatMoney(s.base_price)}</td>
                      <td className="num">{sold} / {s.capacity}</td>
                      <td><span className={`pill pill--${s.status}`}>{s.status}</span></td>
                      <td>
                        <div className="actions">
                          {upcoming && (
                            <>
                              <Button size="sm" variant="ghost" to={`/shows/${s.id}`}>Seats</Button>
                              <Button size="sm" variant="ghost" onClick={() => setEditing(s)}>Edit</Button>
                              <Button
                                size="sm"
                                variant="ghost"
                                onClick={() => window.confirm(
                                  `Cancel this show? ${sold ? `${sold} sold tickets will be refunded and ` : ''}held seats released.`
                                ) && run(() => adminApi.cancelShow(s.id), 'Show cancelled.')}
                              >
                                Cancel
                              </Button>
                            </>
                          )}
                          {sold === 0 && (
                            <Button
                              size="sm"
                              variant="ghost"
                              onClick={() => window.confirm('Delete this show?') && run(() => adminApi.deleteShow(s.id), 'Show deleted.')}
                            >
                              Delete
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

      <ShowForm
        show={editing === 'new' ? null : editing}
        open={editing !== null}
        cinemas={cinemas.data ?? []}
        onClose={() => setEditing(null)}
        onSaved={(isNew) => { setEditing(null); notify(isNew ? 'Show scheduled.' : 'Show updated.'); reload(); }}
      />
    </>
  );
}

function ShowForm({ show, open, cinemas, onClose, onSaved }) {
  const isNew = !show;
  const movies = useApi(
    () => (open && isNew ? adminApi.listMovies({ page_size: 100, sort: 'title' }) : Promise.resolve(null)),
    [open, isNew]
  );
  const blank = { movie_slug: '', cinema_id: '', hall_id: '', starts_at: '', base_price: '1000' };
  const [form, setForm] = useState(blank);
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);
  const [openedFor, setOpenedFor] = useState(null);

  const key = open ? show?.id ?? 'new' : null;
  if (key !== openedFor) {
    setOpenedFor(key);
    setForm(show ? { ...blank, starts_at: isoToCinemaLocal(show.starts_at), base_price: String(show.base_price) } : blank);
    setErrors({});
    setFormError('');
  }

  const halls = useMemo(
    () => cinemas.find((c) => String(c.id) === form.cinema_id)?.halls.filter((h) => h.is_active) ?? [],
    [cinemas, form.cinema_id]
  );
  const set = (f) => (e) => setForm((v) => ({ ...v, [f]: e.target.value, ...(f === 'cinema_id' ? { hall_id: '' } : {}) }));

  const save = async (e) => {
    e?.preventDefault();
    setSaving(true);
    setErrors({});
    setFormError('');
    try {
      const starts = form.starts_at ? cinemaLocalToIso(form.starts_at) : '';
      if (isNew) {
        if (!form.movie_slug || !form.hall_id || !starts) throw new Error('Choose a movie, a hall and a start time.');
        await adminApi.createShow({
          movie_slug: form.movie_slug, hall_id: Number(form.hall_id), starts_at: starts, base_price: Number(form.base_price),
        });
      } else {
        const body = { base_price: Number(form.base_price) };
        if (form.starts_at !== isoToCinemaLocal(show.starts_at)) body.starts_at = starts;
        await adminApi.updateShow(show.id, body);
      }
      onSaved(isNew);
    } catch (err) {
      const fields = err.fieldErrors ?? {};
      setErrors(fields);
      setFormError(fields._form ?? (Object.keys(fields).length ? '' : err.message));
    } finally {
      setSaving(false);
    }
  };

  const activeCinemas = cinemas.filter((c) => c.is_active);
  const bookable = (movies.data?.items ?? []).filter((m) => m.status !== 'archived');

  return (
    <Modal
      open={open}
      title={isNew ? 'Schedule a show' : `Edit show · ${show.movie.title}`}
      onClose={onClose}
      footer={<><Button variant="ghost" onClick={onClose}>Cancel</Button><Button onClick={save} disabled={saving}>{saving ? 'Saving…' : 'Save'}</Button></>}
    >
      <form className="form-grid" onSubmit={save} noValidate>
        {isNew ? (
          <>
            <FormField label="Movie" error={errors.movie_slug} className="span-2">
              <select value={form.movie_slug} onChange={set('movie_slug')}>
                <option value="">Choose a movie…</option>
                {bookable.map((m) => (
                  <option key={m.slug} value={m.slug} disabled={m.duration_minutes == null}>
                    {m.title} ({m.duration_minutes == null ? 'runtime TBA - add it first' : `${m.duration_minutes} min`})
                  </option>
                ))}
              </select>
            </FormField>
            <FormField label="Cinema">
              <select value={form.cinema_id} onChange={set('cinema_id')}>
                <option value="">Choose a cinema…</option>
                {activeCinemas.map((c) => <option key={c.id} value={c.id}>{c.name} ({c.area})</option>)}
              </select>
            </FormField>
            <FormField label="Hall" error={errors.hall_id}>
              <select value={form.hall_id} onChange={set('hall_id')} disabled={!halls.length}>
                <option value="">{form.cinema_id ? 'Choose a hall…' : 'Pick a cinema first'}</option>
                {halls.map((h) => <option key={h.id} value={h.id}>{h.name} · {h.hall_type.toUpperCase()} · {h.capacity} seats</option>)}
              </select>
            </FormField>
          </>
        ) : (
          <p className="span-2" style={{ color: 'var(--muted)', fontSize: '0.88rem' }}>
            {show.cinema.name} · {show.hall.name}. Start time can only change while the show has no bookings.
          </p>
        )}
        <FormField label={`Starts (${CINEMA_TIME_ZONE})`} error={errors.starts_at} hint="End time = runtime + 20 min cleaning">
          <input type="datetime-local" value={form.starts_at} onChange={set('starts_at')} />
        </FormField>
        <FormField label="Base price (Rs)" error={errors.base_price} hint="Gallery seats cost 2×; other seats cost this">
          <input type="number" min="0" step="50" value={form.base_price} onChange={set('base_price')} />
        </FormField>
        <button type="submit" hidden />
      </form>
      {formError && <p className="form-error" role="alert">{formError}</p>}
    </Modal>
  );
}
