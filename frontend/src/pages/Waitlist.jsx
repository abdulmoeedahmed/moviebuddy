import { cloneElement, useEffect, useId, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import CinemaHall from '../components/CinemaHall.jsx';
import { cinemasApi, waitlistApi } from '../api/moviebuddy.js';
import './Waitlist.css';

const SHOW_COUNT_FROM = 50;   // a small number looks weak, so the count shows from here
const OTHER = 'Other';
const ROW_LETTERS = 'ABCDEFGHJKLMNPQRSTUVWXYZ';   // no I or O, like real cinemas
const PER_ROW = 20;

/** Place in the queue -> a seat: #1 = A1, #21 = B1 ... (past row Z, just the number). */
export function seatFor(position) {
  const row = Math.floor((position - 1) / PER_ROW);
  return row < ROW_LETTERS.length ? { row: ROW_LETTERS[row], seat: ((position - 1) % PER_ROW) + 1 } : null;
}

/**
 * /waitlist: the page Instagram links to before MovieBuddy opens. A page of its own
 * (no navbar or footer), so people see one thing: join. One place per e-mail;
 * ?ref=instagram (or any short word) records where they came from.
 */
export default function Waitlist() {
  const [params] = useSearchParams();
  const [form, setForm] = useState({ name: '', email: '', favourite_cinema: '' });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [joined, setJoined] = useState(null);       // { position, already_joined }
  const [count, setCount] = useState(null);
  const [cinemas, setCinemas] = useState([]);
  const [copied, setCopied] = useState(false);
  const [slow, setSlow] = useState(false);       // the free server can take up to a minute to wake
  // the opening: curtains open (0.5 s), then the words and form arrive (5.2 s); Skip jumps ahead
  const reduced = typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
  const [stage, setStage] = useState(reduced ? 2 : 0);
  const [skipped, setSkipped] = useState(Boolean(reduced));

  useEffect(() => {
    if (skipped) { setStage(2); return undefined; }
    const a = setTimeout(() => setStage(1), 500);
    const b = setTimeout(() => setStage(2), 5200);
    return () => { clearTimeout(a); clearTimeout(b); };
  }, [skipped]);

  useEffect(() => {
    document.title = 'Join the waitlist | MovieBuddy';
    waitlistApi.count().then((c) => setCount(c.count)).catch(() => {});
    cinemasApi.list().then((list) => setCinemas(list.map((c) => c.name))).catch(() => {});
  }, []);

  const source = useMemo(() => {
    const ref = (params.get('ref') || params.get('utm_source') || '').replace(/[^A-Za-z0-9_-]/g, '').slice(0, 40);
    if (ref) return ref.toLowerCase();
    return /instagram/i.test(document.referrer) ? 'instagram' : null;
  }, [params]);

  const set = (f) => (e) => setForm((v) => ({ ...v, [f]: e.target.value }));

  const submit = async (e) => {
    e.preventDefault();
    setErrors({}); setFormError(''); setSubmitting(true);
    const timer = setTimeout(() => setSlow(true), 4000);
    try {
      const res = await waitlistApi.join({ ...form, source });
      setJoined(res);
      if (!res.already_joined) setCount((c) => (c == null ? c : c + 1));
    } catch (err) {
      const fields = err.fieldErrors ?? {};
      if (Object.keys(fields).length) setErrors(fields);
      else setFormError(err.message);
    } finally {
      clearTimeout(timer);
      setSlow(false);
      setSubmitting(false);
    }
  };

  const share = async () => {
    const url = `${window.location.origin}/waitlist`;
    const text = 'Book cinema seats in Karachi from your phone. Join the MovieBuddy waitlist:';
    try {
      if (navigator.share) await navigator.share({ title: 'MovieBuddy', text, url });
      else { await navigator.clipboard.writeText(`${text} ${url}`); setCopied(true); }
    } catch { /* closed the share sheet */ }
  };

  const seat = joined ? seatFor(joined.position) : null;

  return (
    <div className={`wl wl--stage${stage}`}>
      <CinemaHall skipped={skipped} />
      <div className="wl__bar wl__bar--top" aria-hidden="true" />
      <div className="wl__bar wl__bar--bottom" aria-hidden="true" />

      <div className="wl__ui">
        <p className="wl__mark" aria-label="MovieBuddy">MOVIE<em>BUDDY</em></p>

        <div className="wl__bottom">
          {joined ? (
            <div className="wl__done" role="status">
              <p className="wl__kicker">{joined.already_joined ? "You're already on the list" : 'Your seat'}</p>
              <p className="wl__seat">
                {seat ? <>ROW {seat.row} · <em>{seat.seat}</em></> : <>No. <em>{joined.position.toLocaleString()}</em></>}
              </p>
              <p className="wl__line wl__line--small">Saved for you. We'll e-mail you when the doors open.</p>
              <button type="button" className="wl__go wl__go--share" onClick={share}>
                <span>{copied ? 'Link copied' : 'Save a seat for a friend'}</span><i aria-hidden="true">→</i>
              </button>
            </div>
          ) : (
            <>
              <h1 className="wl__line">Your seat is <em>waiting.</em></h1>
              {count >= SHOW_COUNT_FROM && (
                <p className="wl__count">{count.toLocaleString()} people already waiting in Karachi</p>
              )}
              <form className="wl__form" onSubmit={submit} noValidate>
                <div className="wl__row">
                  <Line label="Your name" error={errors.name}>
                    <input value={form.name} onChange={set('name')} placeholder="Your name" autoComplete="name" required />
                  </Line>
                  <Line label="Cinema you go to most (optional)" error={errors.favourite_cinema}>
                    <select value={form.favourite_cinema} onChange={set('favourite_cinema')} className={form.favourite_cinema ? 'is-set' : ''}>
                      <option value="">Cinema · optional</option>
                      {cinemas.map((c) => <option key={c} value={c}>{c}</option>)}
                      <option value={OTHER}>{OTHER}</option>
                    </select>
                  </Line>
                </div>
                <Line label="E-mail" error={errors.email}>
                  <input type="email" inputMode="email" value={form.email} onChange={set('email')} placeholder="E-mail" autoComplete="email" required />
                </Line>
                {formError && <p className="wl__error" role="alert">{formError}</p>}
                {slow && <p className="wl__fine" role="status">Waking our server up. The first time can take up to a minute, please keep this page open.</p>}
                <button type="submit" className="wl__go" disabled={submitting || !form.name.trim() || !form.email.trim()}>
                  <span>{submitting ? 'Reserving…' : 'Reserve my seat'}</span><i aria-hidden="true">→</i>
                </button>
                <p className="wl__fine">
                  We'll only e-mail you about MovieBuddy's launch · <Link to="/privacy">Privacy</Link>
                </p>
              </form>
            </>
          )}
        </div>
      </div>

      {stage < 2 && (
        <button type="button" className="wl__skip" onClick={() => setSkipped(true)}>Skip</button>
      )}
    </div>
  );
}

/** One underlined field: the label is for screen readers, the placeholder shows it. */
function Line({ label, error, children }) {
  const id = useId();
  return (
    <div className={`wl__field${error ? ' has-error' : ''}`}>
      <label htmlFor={id} className="sr-only">{label}</label>
      {cloneElement(children, { id, 'aria-invalid': Boolean(error), 'aria-describedby': error ? `${id}-e` : undefined })}
      {error && <span className="wl__field-error" id={`${id}-e`}>{String(error).charAt(0).toUpperCase() + String(error).slice(1)}</span>}
    </div>
  );
}
