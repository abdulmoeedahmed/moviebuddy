import { useState } from 'react';
import Modal from './Modal.jsx';
import Button from './Button.jsx';
import FormField from './FormField.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { moviesApi } from '../api/moviebuddy.js';
import './NotifyMe.css';

/**
 * "Notify me" on a coming-soon film: POST /movies/{slug}/notify.
 * Signed-in customers are added straight away with their account's e-mail; anyone
 * else is asked for an e-mail first. We e-mail them once, when the film can be
 * booked somewhere (advance booking or release day).
 *
 *   const notify = useNotifyMe(setToast);
 *   <MovieGrid onNotify={notify.ask} />  {notify.dialog}
 */
export function useNotifyMe(setToast) {
  const { user } = useAuth();
  const [movie, setMovie] = useState(null);

  const done = (film, email, already) =>
    setToast({
      icon: 'bell',
      text: already
        ? `You're already on the list for “${film.title}”.`
        : `We'll e-mail ${email} when “${film.title}” opens for booking.`,
    });

  const ask = async (film) => {
    if (!user) {
      setMovie(film);
      return;
    }
    try {
      const res = await moviesApi.notify(film.slug);
      done(film, res.email, res.already);
    } catch (err) {
      setToast(err.message || 'Something went wrong. Please try again.');
    }
  };

  const dialog = (
    <NotifyDialog
      movie={movie}
      onClose={() => setMovie(null)}
      onDone={(email, already) => {
        done(movie, email, already);
        setMovie(null);
      }}
    />
  );
  return { ask, dialog };
}

function NotifyDialog({ movie, onClose, onDone }) {
  const [email, setEmail] = useState('');
  const [error, setError] = useState('');
  const [sending, setSending] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setError('');
    setSending(true);
    try {
      const res = await moviesApi.notify(movie.slug, email);
      onDone(res.email, res.already);
      setEmail('');
    } catch (err) {
      setError(err.fieldErrors?.email || err.message || 'Please check your e-mail and try again.');
    } finally {
      setSending(false);
    }
  };

  return (
    <Modal open={Boolean(movie)} title="Notify me" onClose={onClose}>
      {movie && (
        <form className="notify" onSubmit={submit} noValidate>
          <p className="notify__lead">
            We'll e-mail you once, as soon as <strong>{movie.title}</strong> opens for booking.
          </p>
          <FormField label="E-mail" error={error}>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              autoComplete="email"
              placeholder="you@example.com"
              required
              autoFocus
            />
          </FormField>
          <Button type="submit" disabled={sending || !email.trim()}>
            {sending ? 'Please wait…' : 'Notify me'}
          </Button>
        </form>
      )}
    </Modal>
  );
}
