import { useEffect, useMemo, useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import Button from '../components/Button.jsx';
import Field from '../components/FormField.jsx';
import { cinemasApi, waitlistApi } from '../api/moviebuddy.js';
import './Waitlist.css';

const SHOW_COUNT_FROM = 50;   // a small number looks weak, so the count shows from here
const OTHER = 'Other';

/**
 * /waitlist: the page Instagram links to before MovieBuddy opens. A page of its own
 * (no navbar or footer), so people see one thing: join. One place per mobile number;
 * ?ref=instagram (or any short word) records where they came from.
 */
export default function Waitlist() {
  const [params] = useSearchParams();
  const [form, setForm] = useState({ name: '', phone: '', email: '', favourite_cinema: '' });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [joined, setJoined] = useState(null);       // { position, already_joined }
  const [count, setCount] = useState(null);
  const [cinemas, setCinemas] = useState([]);
  const [copied, setCopied] = useState(false);
  const [slow, setSlow] = useState(false);       // the free server can take up to a minute to wake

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

  return (
    <div className="wl">
      <div className="wl__inner">
        <div className="wl__brand" aria-label="MovieBuddy">
          <svg className="wl__reel" viewBox="0 0 26 26" aria-hidden="true">
            <defs>
              <mask id="wl-holes">
                <rect width="26" height="26" fill="#fff" />
                {[0, 1, 2, 3, 4].map((k) => (
                  <circle key={k} r="2.9" fill="#000"
                    cx={(13 + Math.cos((k * 2 * Math.PI) / 5 - Math.PI / 2) * 6.6).toFixed(2)}
                    cy={(13 + Math.sin((k * 2 * Math.PI) / 5 - Math.PI / 2) * 6.6).toFixed(2)} />
                ))}
                <circle cx="13" cy="13" r="1.4" fill="#000" />
              </mask>
            </defs>
            <circle cx="13" cy="13" r="12" fill="currentColor" mask="url(#wl-holes)" />
          </svg>
          <span>MOVIE<em>BUDDY</em></span>
        </div>

        <p className="wl__kicker">Coming soon · Karachi</p>
        <h1 className="wl__title">Book cinema seats from your phone. <em>No queues.</em></h1>
        <p className="wl__tagline">Entertainment <span>made easy</span></p>

        {joined ? (
          <div className="wl__card wl__done" role="status">
            <p className="wl__done-kicker">{joined.already_joined ? "You're already on the list" : "You're on the list"}</p>
            <p className="wl__place">#{joined.position}</p>
            <p className="wl__note">
              We'll message you on WhatsApp when MovieBuddy opens, so you can book before everyone else.
            </p>
            <Button type="button" size="lg" variant="secondary" onClick={share}>
              {copied ? 'Link copied' : 'Share with a friend'}
            </Button>
          </div>
        ) : (
          <form className="wl__card" onSubmit={submit} noValidate>
            <h2 className="wl__card-title">Join the waitlist</h2>
            <p className="wl__note">
              Get early access before MovieBuddy opens to everyone.
              {count >= SHOW_COUNT_FROM && <> <strong>{count.toLocaleString()} people</strong> are already waiting.</>}
            </p>
            <Field label="Your name" error={errors.name}>
              <input value={form.name} onChange={set('name')} autoComplete="name" required />
            </Field>
            <Field label="Mobile (WhatsApp)" error={errors.phone} hint="We'll only message you about MovieBuddy">
              <input type="tel" inputMode="tel" value={form.phone} onChange={set('phone')} placeholder="0300 1234567" autoComplete="tel" required />
            </Field>
            <Field label="E-mail (optional)" error={errors.email}>
              <input type="email" value={form.email} onChange={set('email')} autoComplete="email" />
            </Field>
            <Field label="Cinema you go to most" error={errors.favourite_cinema}>
              <select value={form.favourite_cinema} onChange={set('favourite_cinema')}>
                <option value="">Choose one (optional)</option>
                {cinemas.map((c) => <option key={c} value={c}>{c}</option>)}
                <option value={OTHER}>{OTHER}</option>
              </select>
            </Field>
            {formError && <p className="wl__error" role="alert">{formError}</p>}
            {slow && <p className="wl__note" role="status">Waking our server up. This can take up to a minute the first time, please keep this page open.</p>}
            <Button type="submit" size="lg" disabled={submitting || !form.name.trim() || !form.phone.trim()}>
              {submitting ? 'Joining…' : 'Join the waitlist'}
            </Button>
            <p className="wl__fine">
              By joining you agree we can contact you about MovieBuddy's launch. See our <Link to="/privacy">privacy policy</Link>.
            </p>
          </form>
        )}

        <p className="wl__footer">MovieBuddy · Karachi</p>
      </div>
    </div>
  );
}
