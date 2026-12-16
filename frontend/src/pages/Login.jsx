import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import Button from '../components/Button.jsx';
import Field from '../components/FormField.jsx';
import PasswordInput from '../components/PasswordInput.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import { PRELAUNCH, hasPreview } from '../config/site.js';
import './Login.css';

/**
 * Sign in / Create account page. After success it returns to `?next=`
 * (e.g. the seat selection page the user came from), or to Home.
 */
export default function Login() {
  const [params] = useSearchParams();
  const next = safeNext(params.get('next'));
  const canRegister = !(PRELAUNCH && !hasPreview());   // before launch, people join the waitlist instead
  const [mode, setMode] = useState(canRegister && params.get('mode') === 'register' ? 'register' : 'login');
  const [form, setForm] = useState({ full_name: '', email: '', phone: '', password: '' });
  const [errors, setErrors] = useState({});
  const [formError, setFormError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const { login, register } = useAuth();
  const navigate = useNavigate();

  const isRegister = mode === 'register';
  const update = (field) => (e) => setForm((f) => ({ ...f, [field]: e.target.value }));

  const switchMode = (m) => {
    setMode(m);
    setErrors({});
    setFormError('');
  };

  const onSubmit = async (e) => {
    e.preventDefault();
    setErrors({});
    setFormError('');
    setSubmitting(true);
    try {
      if (isRegister) {
        await register({
          full_name: form.full_name,
          email: form.email,
          phone: form.phone || null,
          password: form.password,
        });
      } else {
        await login(form.email, form.password);
      }
      navigate(next, { replace: true });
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
        <h1 className="auth__title">{isRegister ? 'Create your account' : 'Welcome back'}</h1>
        <p className="auth__subtitle">
          {isRegister ? 'Book tickets in seconds and keep them on your phone.' : 'Sign in to book and manage your tickets.'}
        </p>

        <div className="auth__tabs" role="tablist">
          <button type="button" role="tab" aria-selected={!isRegister} className={!isRegister ? 'is-active' : ''} onClick={() => switchMode('login')}>
            Sign in
          </button>
          {canRegister && (
            <button type="button" role="tab" aria-selected={isRegister} className={isRegister ? 'is-active' : ''} onClick={() => switchMode('register')}>
              Create account
            </button>
          )}
        </div>

        <form className="auth__form" onSubmit={onSubmit} noValidate>
          {isRegister && (
            <Field label="Full name" error={errors.full_name}>
              <input value={form.full_name} onChange={update('full_name')} autoComplete="name" required />
            </Field>
          )}
          <Field label="E-mail" error={errors.email}>
            <input type="email" value={form.email} onChange={update('email')} autoComplete="email" required />
          </Field>
          {isRegister && (
            <Field label="Phone (optional)" error={errors.phone}>
              <input type="tel" value={form.phone} onChange={update('phone')} autoComplete="tel" placeholder="+92 300 1234567" />
            </Field>
          )}
          <Field
            label="Password"
            error={errors.password}
            hint={isRegister ? 'At least 8 characters, with a letter and a number.' : null}
          >
            <PasswordInput
              value={form.password}
              onChange={update('password')}
              autoComplete={isRegister ? 'new-password' : 'current-password'}
              required
            />
          </Field>

          {!isRegister && (
            <Link className="auth__forgot" to={`/forgot-password${form.email ? `?email=${encodeURIComponent(form.email)}` : ''}`}>
              Forgot password?
            </Link>
          )}

          {(formError || errors._form) && (
            <p className="auth__error" role="alert">{formError || errors._form}</p>
          )}

          <Button type="submit" size="lg" disabled={submitting}>
            {submitting ? 'Please wait…' : isRegister ? 'Create account' : 'Sign in'}
          </Button>
        </form>

        <p className="auth__footer">
          <Link to="/">← Back to movies</Link>
        </p>
      </div>
    </section>
  );
}

/** Only allow same-site paths as redirect targets. */
function safeNext(value) {
  // only paths on this site: not //evil.com or /\evil.com (browsers treat \ like /)
  return value && value.startsWith('/') && !value.startsWith('//') && !value.includes('\\') ? value : '/';
}
