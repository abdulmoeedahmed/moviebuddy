import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import Button from '../components/Button.jsx';
import Field from '../components/FormField.jsx';
import PasswordInput from '../components/PasswordInput.jsx';
import { authApi } from '../api/moviebuddy.js';
import './Login.css';

/**
 * Opened from the e-mailed link (/reset-password?token=…): choose a new password
 * (POST /auth/reset-password), then sign in with it.
 */
export default function ResetPassword() {
  const [params] = useSearchParams();
  const token = params.get('token') ?? '';
  const navigate = useNavigate();
  const [password, setPassword] = useState('');
  const [confirm, setConfirm] = useState('');
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [done, setDone] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const onSubmit = async (e) => {
    e.preventDefault();
    setErrors({});
    setFormError('');
    if (password !== confirm) {
      setErrors({ confirm: "The two passwords don't match." });
      return;
    }
    setSubmitting(true);
    try {
      await authApi.resetPassword(token, password);
      setDone(true);
    } catch (err) {
      const fields = err.fieldErrors ?? {};
      if (fields.new_password) setErrors({ password: fields.new_password });
      else setFormError(err.message);
    } finally {
      setSubmitting(false);
    }
  };

  if (!token) {
    return (
      <section className="auth container">
        <div className="auth__card">
          <h1 className="auth__title">This link isn't complete</h1>
          <p className="auth__subtitle">Open the link from the e-mail again, or ask for a new one.</p>
          <p className="auth__footer"><Link to="/forgot-password">Send me a new link</Link></p>
        </div>
      </section>
    );
  }

  return (
    <section className="auth container">
      <div className="auth__card">
        {done ? (
          <>
            <h1 className="auth__title">Password changed</h1>
            <p className="auth__subtitle">You can sign in with your new password now.</p>
            <div className="auth__form auth__form--spaced">
              <Button type="button" size="lg" onClick={() => navigate('/login', { replace: true })}>Sign in</Button>
            </div>
          </>
        ) : (
          <>
            <h1 className="auth__title">Choose a new password</h1>
            <p className="auth__subtitle">At least 8 characters, with a letter and a number.</p>
            <form className="auth__form auth__form--spaced" onSubmit={onSubmit} noValidate>
              <Field label="New password" error={errors.password}>
                <PasswordInput value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="new-password" required autoFocus />
              </Field>
              <Field label="Type it again" error={errors.confirm}>
                <PasswordInput value={confirm} onChange={(e) => setConfirm(e.target.value)} autoComplete="new-password" required />
              </Field>
              {formError && (
                <p className="auth__error" role="alert">
                  {formError} <Link to="/forgot-password">Send a new link</Link>
                </p>
              )}
              <Button type="submit" size="lg" disabled={submitting || !password || !confirm}>
                {submitting ? 'Saving…' : 'Save new password'}
              </Button>
            </form>
          </>
        )}
        <p className="auth__footer"><Link to="/login">← Back to sign in</Link></p>
      </div>
    </section>
  );
}
