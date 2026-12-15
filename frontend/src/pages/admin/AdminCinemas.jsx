import { useEffect, useState } from 'react';
import { useOutletContext } from 'react-router-dom';
import Button from '../../components/Button.jsx';
import Modal from '../../components/Modal.jsx';
import FormField from '../../components/FormField.jsx';
import LoadingState, { ErrorState } from '../../components/LoadingState.jsx';
import useApi from '../../hooks/useApi.js';
import { adminApi } from '../../api/admin.js';

const HALL_TYPES = { standard: 'Standard', '3d': '3D', imax: 'IMAX', vip: 'VIP (recliners)' };

/** Cinemas with their halls: add/edit cinemas, add halls (seats generated), open/close, delete. */
export default function AdminCinemas() {
  const { notify } = useOutletContext();
  const { data: cinemas, error, loading, reload } = useApi(() => adminApi.listCinemas(), []);
  const [cinemaForm, setCinemaForm] = useState(null); // null | 'new' | cinema
  const [hallFor, setHallFor] = useState(null);       // cinema to add a hall to
  const [blockFor, setBlockFor] = useState(null);     // hall whose seat block is being edited

  const run = async (action, message) => {
    try {
      await action();
      notify(message);
      reload();
    } catch (err) {
      notify(err.message);
    }
  };

  return (
    <>
      <header className="admin-head">
        <div>
          <h1>Cinemas &amp; Halls</h1>
          <p>Closed cinemas and halls are hidden from customers and can't get new shows.</p>
        </div>
        <Button icon="＋" onClick={() => setCinemaForm('new')}>Add cinema</Button>
      </header>

      {loading && !cinemas ? (
        <LoadingState />
      ) : error ? (
        <ErrorState error={error} onRetry={reload} />
      ) : cinemas.length === 0 ? (
        <p className="empty-note">No cinemas yet. Add your first one.</p>
      ) : (
        <div className="card-list">
          {cinemas.map((c) => (
            <article key={c.id} className="admin-card">
              <div className="admin-card__head">
                <div>
                  <h2>
                    {c.name}{' '}
                    {!c.is_active && <span className="pill pill--inactive">Closed</span>}
                  </h2>
                  <p>{c.area} · {c.address}, {c.city}{c.phone ? ` · ${c.phone}` : ''}</p>
                </div>
                <div className="actions" style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
                  <Button size="sm" variant="secondary" onClick={() => setHallFor(c)}>＋ Hall</Button>
                  <Button size="sm" variant="ghost" onClick={() => setCinemaForm(c)}>Edit</Button>
                  {c.is_active ? (
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => window.confirm(`Close ${c.name}? It will be hidden from customers.`) &&
                        run(() => adminApi.updateCinema(c.id, { is_active: false }), `${c.name} closed.`)}
                    >
                      Close
                    </Button>
                  ) : (
                    <Button
                      size="sm"
                      variant="ghost"
                      onClick={() => run(() => adminApi.updateCinema(c.id, { is_active: true }), `${c.name} reopened.`)}
                    >
                      Reopen
                    </Button>
                  )}
                  <Button
                    size="sm"
                    variant="ghost"
                    onClick={() => window.confirm(`Delete ${c.name} and all its halls? This cannot be undone.`) &&
                      run(() => adminApi.deleteCinema(c.id), `${c.name} deleted.`)}
                  >
                    Delete
                  </Button>
                </div>
              </div>

              {c.halls.length === 0 ? (
                <p className="muted" style={{ marginTop: 12, color: 'var(--muted)', fontSize: '0.88rem' }}>No halls yet.</p>
              ) : (
                <div className="table-wrap">
                  <table className="admin-table">
                    <thead>
                      <tr><th>Hall</th><th>Type</th><th className="num">Seats</th><th>Status</th><th><span className="sr-only">Actions</span></th></tr>
                    </thead>
                    <tbody>
                      {c.halls.map((h) => (
                        <tr key={h.id}>
                          <td><strong>{h.name}</strong></td>
                          <td>{HALL_TYPES[h.hall_type]}</td>
                          <td className="num">{h.capacity}</td>
                          <td><span className={`pill pill--${h.is_active ? 'active' : 'inactive'}`}>{h.is_active ? 'Open' : 'Closed'}</span></td>
                          <td>
                            <div className="actions">
                              <Button size="sm" variant="ghost" onClick={() => setBlockFor(h)}>Seat block</Button>
                              <Button
                                size="sm"
                                variant="ghost"
                                onClick={() => run(
                                  () => adminApi.updateHall(h.id, { is_active: !h.is_active }),
                                  `${h.name} ${h.is_active ? 'closed' : 'reopened'}.`
                                )}
                              >
                                {h.is_active ? 'Close' : 'Reopen'}
                              </Button>
                              <Button
                                size="sm"
                                variant="ghost"
                                onClick={() => window.confirm(`Delete ${h.name}?`) &&
                                  run(() => adminApi.deleteHall(h.id), `${h.name} deleted.`)}
                              >
                                Delete
                              </Button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </article>
          ))}
        </div>
      )}

      <CinemaForm
        cinema={cinemaForm === 'new' ? null : cinemaForm}
        open={cinemaForm !== null}
        onClose={() => setCinemaForm(null)}
        onSaved={(c, isNew) => { setCinemaForm(null); notify(isNew ? `Added ${c.name}.` : `Saved ${c.name}.`); reload(); }}
      />
      <HallForm
        cinema={hallFor}
        onClose={() => setHallFor(null)}
        onSaved={(h) => { setHallFor(null); notify(`Added ${h.name} with ${h.capacity} seats.`); reload(); }}
      />
      <SeatBlockForm
        hall={blockFor}
        onClose={() => setBlockFor(null)}
        onSaved={(b) => {
          setBlockFor(null);
          notify(b.rows.length ? `${blockFor.name}: only rows ${b.rows.join(', ')} (${b.seat_count} seats) are sold online.`
                               : `${blockFor.name}: the whole hall is sold online.`);
          reload();
        }}
      />
    </>
  );
}

/** Shared submit logic: map API validation errors onto fields. */
function useSubmit(onSubmit) {
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [saving, setSaving] = useState(false);
  const submit = async (e) => {
    e?.preventDefault();
    setSaving(true);
    setErrors({});
    setFormError('');
    try {
      await onSubmit();
    } catch (err) {
      const fields = err.fieldErrors ?? {};
      setErrors(fields);
      setFormError(fields._form ?? (Object.keys(fields).length ? '' : err.message));
    } finally {
      setSaving(false);
    }
  };
  const reset = () => { setErrors({}); setFormError(''); };
  return { errors, formError, saving, submit, reset };
}

// Suggestions for the Area field: established Karachi neighbourhoods. Any value is accepted.
const KARACHI_AREAS = [
  'Askari IV', 'Bahadurabad', 'Clifton', 'DHA', 'Federal B Area', 'Gulistan-e-Jauhar',
  'Gulshan-e-Iqbal', 'Korangi', 'Malir', 'Nazimabad', 'North Nazimabad', 'PECHS',
  'Saddar', 'Shahrah-e-Faisal', 'Tariq Road',
];

function CinemaForm({ cinema, open, onClose, onSaved }) {
  const isNew = !cinema;
  const blank = { name: '', address: '', area: '', city: 'Karachi', phone: '' };
  const [form, setForm] = useState(blank);
  const [openedFor, setOpenedFor] = useState(null);
  const { errors, formError, saving, submit, reset } = useSubmit(async () => {
    const body = { ...form, phone: form.phone.trim() || null };
    const saved = isNew ? await adminApi.createCinema(body) : await adminApi.updateCinema(cinema.id, body);
    onSaved(saved, isNew);
  });

  const key = open ? cinema?.id ?? 'new' : null;
  if (key !== openedFor) {
    setOpenedFor(key);
    setForm(cinema
      ? { name: cinema.name, address: cinema.address, area: cinema.area, city: cinema.city, phone: cinema.phone ?? '' }
      : blank);
    reset();
  }
  const set = (f) => (e) => setForm((v) => ({ ...v, [f]: e.target.value }));

  return (
    <Modal
      open={open}
      title={isNew ? 'Add cinema' : `Edit ${cinema.name}`}
      onClose={onClose}
      footer={<><Button variant="ghost" onClick={onClose}>Cancel</Button><Button onClick={submit} disabled={saving}>{saving ? 'Saving…' : 'Save'}</Button></>}
    >
      <form className="form-grid" onSubmit={submit} noValidate>
        <FormField label="Name" error={errors.name} className="span-2"><input value={form.name} onChange={set('name')} /></FormField>
        <FormField label="Address" error={errors.address} className="span-2"><input value={form.address} onChange={set('address')} /></FormField>
        <FormField label="Area" error={errors.area} hint="Neighbourhood, e.g. Clifton or DHA">
          <input value={form.area} onChange={set('area')} list="karachi-areas" />
        </FormField>
        <datalist id="karachi-areas">
          {KARACHI_AREAS.map((a) => <option key={a} value={a} />)}
        </datalist>
        <FormField label="City" error={errors.city}><input value={form.city} onChange={set('city')} /></FormField>
        <FormField label="Phone (optional)" error={errors.phone} className="span-2">
          <input type="tel" value={form.phone} onChange={set('phone')} placeholder="021-111-683-683" />
        </FormField>
        <button type="submit" hidden />
      </form>
      {formError && <p className="form-error" role="alert">{formError}</p>}
    </Modal>
  );
}

function HallForm({ cinema, onClose, onSaved }) {
  const blank = { name: '', hall_type: 'standard', rows: 8, seats_per_row: 12, premium_rows: '', wheelchair_seats: '' };
  const [form, setForm] = useState(blank);
  const [openedFor, setOpenedFor] = useState(null);
  const list = (s) => s.split(',').map((x) => x.trim().toUpperCase()).filter(Boolean);

  const { errors, formError, saving, submit, reset } = useSubmit(async () => {
    const hall = await adminApi.createHall(cinema.id, {
      name: form.name,
      hall_type: form.hall_type,
      layout: {
        rows: Number(form.rows),
        seats_per_row: Number(form.seats_per_row),
        premium_rows: list(form.premium_rows),
        wheelchair_seats: list(form.wheelchair_seats),
      },
    });
    onSaved(hall);
  });

  const key = cinema?.id ?? null;
  if (key !== openedFor) {
    setOpenedFor(key);
    setForm(blank);
    reset();
  }
  const set = (f) => (e) => setForm((v) => ({ ...v, [f]: e.target.value }));
  const rows = Math.max(0, Math.min(26, Number(form.rows) || 0));
  const lastRow = rows ? String.fromCharCode(64 + rows) : '–';
  const total = rows * (Number(form.seats_per_row) || 0);
  const layoutError = errors.layout ?? errors['layout.rows'] ?? errors['layout.seats_per_row'];

  return (
    <Modal
      open={Boolean(cinema)}
      title={cinema ? `Add hall to ${cinema.name}` : ''}
      onClose={onClose}
      footer={<><Button variant="ghost" onClick={onClose}>Cancel</Button><Button onClick={submit} disabled={saving}>{saving ? 'Creating…' : `Create hall (${total} seats)`}</Button></>}
    >
      <form className="form-grid" onSubmit={submit} noValidate>
        <FormField label="Hall name" error={errors.name}><input value={form.name} onChange={set('name')} placeholder="Hall 3" /></FormField>
        <FormField label="Type" error={errors.hall_type}>
          <select value={form.hall_type} onChange={set('hall_type')}>
            {Object.entries(HALL_TYPES).map(([v, l]) => <option key={v} value={v}>{l}</option>)}
          </select>
        </FormField>
        <FormField label="Rows (1–26)" error={layoutError} hint={`Rows A–${lastRow}, A nearest the screen`}>
          <input type="number" min="1" max="26" value={form.rows} onChange={set('rows')} />
        </FormField>
        <FormField label="Seats per row" error={errors['layout.seats_per_row']}>
          <input type="number" min="1" max="50" value={form.seats_per_row} onChange={set('seats_per_row')} />
        </FormField>
        <FormField label="Premium rows" error={errors['layout.premium_rows']} hint="Comma-separated, e.g. G, H">
          <input value={form.premium_rows} onChange={set('premium_rows')} disabled={form.hall_type === 'vip'} />
        </FormField>
        <FormField label="Wheelchair seats" error={errors['layout.wheelchair_seats']} hint="Comma-separated, e.g. A1, A2">
          <input value={form.wheelchair_seats} onChange={set('wheelchair_seats')} />
        </FormField>
        <button type="submit" hidden />
      </form>
      {formError && <p className="form-error" role="alert">{formError}</p>}
    </Modal>
  );
}

/** Seat block: the rows a cinema sets aside for MovieBuddy in a hall. Only those seats are sold
 *  online; unsold ones go back to the cinema `cutoff_minutes` before each show. */
function SeatBlockForm({ hall, onClose, onSaved }) {
  const [rows, setRows] = useState(null);       // all row labels in the hall
  const [picked, setPicked] = useState([]);
  const [cutoff, setCutoff] = useState(0);
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState('');

  useEffect(() => {
    if (!hall) return;
    setRows(null); setFormError('');
    Promise.all([adminApi.getHall(hall.id), adminApi.getSeatBlock(hall.id)])
      .then(([h, block]) => {
        const labels = [...new Set(h.seats.filter((s) => s.is_active).map((s) => s.row_label))];
        setRows(labels);
        setPicked(block.rows);
        setCutoff(block.cutoff_minutes);
      })
      .catch((err) => setFormError(err.message));
  }, [hall]);

  const toggle = (r) => setPicked((p) => (p.includes(r) ? p.filter((x) => x !== r) : [...p, r]));
  const submit = async () => {
    setSaving(true); setFormError('');
    try {
      onSaved(await adminApi.setSeatBlock(hall.id, { rows: picked, cutoff_minutes: Number(cutoff) || 0 }));
    } catch (err) {
      setFormError(err.message);
    } finally {
      setSaving(false);
    }
  };

  return (
    <Modal
      open={Boolean(hall)}
      title={hall ? `Seat block: ${hall.name}` : ''}
      onClose={onClose}
      footer={<><Button variant="ghost" onClick={onClose}>Cancel</Button><Button onClick={submit} disabled={saving || !rows}>{saving ? 'Saving…' : 'Save'}</Button></>}
    >
      <p className="muted seat-block__intro">
        Tick the rows the cinema has set aside for MovieBuddy. Only those seats are sold online; the rest show as
        &ldquo;Not sold online&rdquo;. Tick none to sell the whole hall.
      </p>
      {!rows ? (formError ? null : <LoadingState label="Loading rows" />) : (
        <div className="seat-block__rows" role="group" aria-label="Rows sold online">
          {rows.map((r) => (
            <label key={r} className={`seat-block__row${picked.includes(r) ? ' is-on' : ''}`}>
              <input type="checkbox" checked={picked.includes(r)} onChange={() => toggle(r)} />
              {r}
            </label>
          ))}
        </div>
      )}
      <FormField label="Give unsold seats back (minutes before the show)" hint="Online booking closes then. 0 = at show time">
        <input type="number" min="0" max="1440" value={cutoff} onChange={(e) => setCutoff(e.target.value)} />
      </FormField>
      {formError && <p className="form-error" role="alert">{formError}</p>}
    </Modal>
  );
}
