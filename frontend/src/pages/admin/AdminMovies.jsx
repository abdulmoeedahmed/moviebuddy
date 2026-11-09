import { useState } from 'react';
import { Link, useOutletContext } from 'react-router-dom';
import Button from '../../components/Button.jsx';
import Modal from '../../components/Modal.jsx';
import FormField from '../../components/FormField.jsx';
import SearchBar from '../../components/SearchBar.jsx';
import LoadingState, { ErrorState } from '../../components/LoadingState.jsx';
import useApi from '../../hooks/useApi.js';
import { adminApi } from '../../api/admin.js';
import { formatDate, formatDuration } from '../../utils/format.js';

const STATUS_LABELS = { now_showing: 'Now showing', coming_soon: 'Coming soon', archived: 'Archived' };
const CERTIFICATES = ['G', 'PG', 'PG-13', 'R', 'NC-17'];
const PAGE_SIZE = 20;

/** Movie catalogue: search, filter, add, edit, archive, delete. */
export default function AdminMovies() {
  const { notify } = useOutletContext();
  const [q, setQ] = useState('');
  const [status, setStatus] = useState('');
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState(null); // null | 'new' | movie

  const { data, error, loading, reload } = useApi(
    // status "" = everything except archived (API default); "archived" shows those
    () => adminApi.listMovies({ q, status, page, page_size: PAGE_SIZE, sort: 'title' }),
    [q, status, page]
  );

  const remove = async (movie) => {
    if (!window.confirm(`Delete “${movie.title}”? This cannot be undone.`)) return;
    try {
      await adminApi.deleteMovie(movie.slug);
      notify(`Deleted “${movie.title}”.`);
      reload();
    } catch (err) {
      notify(err.message);
    }
  };

  const archive = async (movie) => {
    try {
      await adminApi.updateMovie(movie.slug, { status: 'archived' });
      notify(`Archived “${movie.title}”. It is hidden from customers.`);
      reload();
    } catch (err) {
      notify(err.message);
    }
  };

  return (
    <>
      <header className="admin-head">
        <div>
          <h1>Movies</h1>
          <p>{data ? `${data.total} movies` : ' '}</p>
        </div>
        <Button icon="＋" onClick={() => setEditing('new')}>Add movie</Button>
      </header>

      <div className="admin-toolbar">
        <SearchBar value={q} onChange={(v) => { setQ(v); setPage(1); }} placeholder="Search title, director, cast…" />
        <select value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }} aria-label="Status">
          <option value="">Active (now showing + coming soon)</option>
          <option value="now_showing">Now showing</option>
          <option value="coming_soon">Coming soon</option>
          <option value="archived">Archived</option>
        </select>
      </div>

      {loading && !data ? (
        <LoadingState />
      ) : error ? (
        <ErrorState error={error} onRetry={reload} />
      ) : data.items.length === 0 ? (
        <p className="empty-note">No movies found.</p>
      ) : (
        <>
          <div className="table-wrap">
            <table className="admin-table">
              <thead>
                <tr>
                  <th>Title</th><th>Status</th><th>Rating</th><th>Runtime</th><th>Release</th><th>Genres</th>
                  <th><span className="sr-only">Actions</span></th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((m) => (
                  <tr key={m.id}>
                    <td>
                      <Link to={`/movies/${m.slug}`}><strong>{m.title}</strong></Link>
                      <div className="muted">{m.certificate} · {m.slug}</div>
                    </td>
                    <td><span className={`pill pill--${m.status}`}>{STATUS_LABELS[m.status]}</span></td>
                    <td className="num">{m.rating ?? '—'}</td>
                    <td>{formatDuration(m.duration_minutes)}</td>
                    <td>{formatDate(m.release_date)}</td>
                    <td className="muted">{m.genres.join(', ')}</td>
                    <td>
                      <div className="actions">
                        <Button size="sm" variant="ghost" onClick={() => setEditing(m)}>Edit</Button>
                        {m.status !== 'archived' && (
                          <Button size="sm" variant="ghost" onClick={() => archive(m)}>Archive</Button>
                        )}
                        <Button size="sm" variant="ghost" onClick={() => remove(m)}>Delete</Button>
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

      <MovieForm
        movie={editing === 'new' ? null : editing}
        open={editing !== null}
        onClose={() => setEditing(null)}
        onSaved={(m, isNew) => {
          setEditing(null);
          notify(isNew ? `Added “${m.title}”.` : `Saved “${m.title}”.`);
          reload();
        }}
      />
    </>
  );
}

export function Pager({ page, pages, onPage }) {
  if (pages <= 1) return null;
  return (
    <div className="pager">
      <Button size="sm" variant="secondary" disabled={page <= 1} onClick={() => onPage(page - 1)}>← Prev</Button>
      <span>Page {page} of {pages}</span>
      <Button size="sm" variant="secondary" disabled={page >= pages} onClick={() => onPage(page + 1)}>Next →</Button>
    </div>
  );
}

const EMPTY = {
  title: '', slug: '', tagline: '', synopsis: '', duration_minutes: '', certificate: 'PG-13',
  language: 'English', genres: '', director: '', cast_members: '', rating: '',
  release_date: '', status: 'coming_soon', poster_url: '', trailer_url: '',
};

function toForm(m) {
  if (!m) return EMPTY;
  return {
    ...EMPTY,
    ...Object.fromEntries(Object.entries(m).map(([k, v]) => [k, v ?? ''])),
    genres: m.genres.join(', '),
    cast_members: m.cast_members.join(', '),
    rating: m.rating ?? '',
  };
}

/** Form values -> API body. Optional empty fields become null; lists are comma-separated. */
function toBody(f, isNew) {
  const list = (s) => s.split(',').map((x) => x.trim()).filter(Boolean);
  const opt = (s) => (s.trim() === '' ? null : s.trim());
  const body = {
    title: f.title.trim(),
    tagline: opt(f.tagline),
    synopsis: opt(f.synopsis),
    duration_minutes: String(f.duration_minutes).trim() === '' ? null : Number(f.duration_minutes),
    certificate: f.certificate,
    language: f.language.trim() || 'English',
    genres: list(f.genres),
    director: opt(f.director),
    cast_members: list(f.cast_members),
    rating: f.rating === '' ? null : Number(f.rating),
    release_date: f.release_date,
    status: f.status,
    poster_url: opt(f.poster_url),
    trailer_url: opt(f.trailer_url),
  };
  if (f.slug.trim()) body.slug = f.slug.trim();
  else if (!isNew) delete body.slug;
  return body;
}

function MovieForm({ movie, open, onClose, onSaved }) {
  const isNew = !movie;
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);
  const [lastOpened, setLastOpened] = useState(null);

  // Reset the form each time the dialog opens for a (different) movie.
  const key = open ? movie?.slug ?? 'new' : null;
  if (key !== lastOpened) {
    setLastOpened(key);
    setForm(toForm(movie));
    setErrors({});
    setFormError('');
  }

  const set = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }));

  const save = async (e) => {
    e?.preventDefault();
    setSaving(true);
    setErrors({});
    setFormError('');
    try {
      const body = toBody(form, isNew);
      const saved = isNew ? await adminApi.createMovie(body) : await adminApi.updateMovie(movie.slug, body);
      onSaved(saved, isNew);
    } catch (err) {
      const fields = err.fieldErrors ?? {};
      setErrors(fields);
      const formLevel = fields._form ?? (Object.keys(fields).length ? '' : err.message);
      setFormError(formLevel);
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      open={open}
      wide
      title={isNew ? 'Add movie' : `Edit “${movie.title}”`}
      onClose={onClose}
      footer={
        <>
          <Button variant="ghost" onClick={onClose}>Cancel</Button>
          <Button onClick={save} disabled={saving}>{saving ? 'Saving…' : 'Save movie'}</Button>
        </>
      }
    >
      <form className="form-grid" onSubmit={save} noValidate>
        <FormField label="Title" error={errors.title} className="span-2">
          <input value={form.title} onChange={set('title')} required />
        </FormField>
        <FormField label="URL slug" error={errors.slug} hint={isNew ? 'Leave empty to generate from the title' : 'Changing it changes the movie’s web address'}>
          <input value={form.slug} onChange={set('slug')} placeholder="dune-part-two" />
        </FormField>
        <FormField label="Status" error={errors.status}>
          <select value={form.status} onChange={set('status')}>
            {Object.entries(STATUS_LABELS).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        </FormField>
        <FormField label="Runtime (minutes)" error={errors.duration_minutes} hint="Leave empty if not announced yet (coming soon only)">
          <input type="number" min="1" max="600" value={form.duration_minutes} onChange={set('duration_minutes')} />
        </FormField>
        <FormField label="Certificate" error={errors.certificate}>
          <select value={form.certificate} onChange={set('certificate')}>
            {CERTIFICATES.map((c) => <option key={c}>{c}</option>)}
          </select>
        </FormField>
        <FormField label="Release date" error={errors.release_date}>
          <input type="date" value={form.release_date} onChange={set('release_date')} />
        </FormField>
        <FormField label="Rating (0–10)" error={errors.rating} hint="Leave empty for upcoming movies">
          <input type="number" min="0" max="10" step="0.1" value={form.rating} onChange={set('rating')} />
        </FormField>
        <FormField label="Genres" error={errors.genres} hint="Comma-separated, e.g. Sci-Fi, Drama">
          <input value={form.genres} onChange={set('genres')} />
        </FormField>
        <FormField label="Language" error={errors.language}>
          <input value={form.language} onChange={set('language')} />
        </FormField>
        <FormField label="Director" error={errors.director}>
          <input value={form.director} onChange={set('director')} />
        </FormField>
        <FormField label="Cast" error={errors.cast_members} hint="Comma-separated">
          <input value={form.cast_members} onChange={set('cast_members')} />
        </FormField>
        <FormField label="Tagline" error={errors.tagline} className="span-2">
          <input value={form.tagline} onChange={set('tagline')} />
        </FormField>
        <FormField label="Synopsis" error={errors.synopsis} className="span-2">
          <textarea value={form.synopsis} onChange={set('synopsis')} />
        </FormField>
        <FormField label="Poster image URL" error={errors.poster_url}>
          <input type="url" value={form.poster_url} onChange={set('poster_url')} placeholder="https://…" />
        </FormField>
        <FormField label="Trailer URL" error={errors.trailer_url}>
          <input type="url" value={form.trailer_url} onChange={set('trailer_url')} placeholder="https://…" />
        </FormField>
        <button type="submit" hidden />
      </form>
      {formError && <p className="form-error" role="alert">{formError}</p>}
    </Modal>
  );
}
