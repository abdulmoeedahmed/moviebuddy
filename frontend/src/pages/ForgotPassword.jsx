import { useState } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import Button from '../components/Button.jsx';
import Field from '../components/FormField.jsx';
import { authApi } from '../api/moviebuddy.js';
import './Login.css';

/**
 * "Forgot password": ask for a one-time reset link by e-mail
 * (POST /auth/forgot-password). The answer is the same whether or not the
 * e-mail has an account, so this page never says which e-mails are registered.
 */
export default function ForgotPassword() {
  const [params] = useSearchParams();
  const [email, setEmail] = useState(params.get('email') ?? '');
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [sentTo, setSentTo] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const onSubmit = async (e) => {
    e.preventDefault();
    setErrors({});
    setFormError('');
    setSubmitting(true);
    try {
      await authApi.forgotPassword(email);
      setSentTo(email.trim());
    } catch (err) {
      const fields = err.fieldErrors ?? {};
      if (Object.keys(fields).length) setErrors(fields);
      else setFormError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <section className="auth container">
      <div className="auth__card">
        <h1 className="auth__title">Forgot your password?</h1>

        {sentTo ? (
          <>
            <p className="auth__subtitle">
              If <strong>{sentTo}</strong> has a MovieBuddy account, we've sent it a link to choose a
              new password. The link works once, for 30 minutes.
            </p>
            <p className="auth__note">Not in your inbox? Check spam or junk, or ask again in a minute.</p>
            <div className="auth__form">
              <Button type="button" variant="ghost" size="lg" onClick={() => setSentTo('')}>Send another link</Button>
            </div>
          </>
        ) : (
          <>
            <p className="auth__subtitle">Enter the e-mail you sign in with and we'll send you a link to reset it.</p>
            <form className="auth__form auth__form--spaced" onSubmit={onSubmit} noValidate>
              <Field label="E-mail" error={errors.email}>
                <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="email" required autoFocus />
              </Field>
              {formError && <p className="auth__error" role="alert">{formError}</p>}
              <Button type="submit" size="lg" disabled={submitting || !email.trim()}>
                {submitting ? 'Sending…' : 'Send reset link'}
              </Button>
            </form>
          </>
        )}

        <p className="auth__footer">
          <Link to="/login">← Back to sign in</Link>
        </p>
      </div>
    </section>
  );
}
