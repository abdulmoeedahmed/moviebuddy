import { useState } from 'react';
import { useOutletContext } from 'react-router-dom';
import Button from '../../components/Button.jsx';
import FormField from '../../components/FormField.jsx';
import LoadingState, { ErrorState } from '../../components/LoadingState.jsx';
import useApi from '../../hooks/useApi.js';
import { adminApi } from '../../api/admin.js';
import { formatDateTime } from '../../utils/format.js';

const EMPTY = { full_name: '', email: '', password: '' };

/**
 * Admin -> Door staff: accounts for the people at the cinema entrance.
 * A staff account can only check tickets: no bookings, payments or settings.
 */
export default function AdminStaff() {
  const { notify } = useOutletContext();
  const { data, error, loading, reload } = useApi(() => adminApi.listStaff(), []);
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);

  const set = (field) => (e) => {
    setForm((f) => ({ ...f, [field]: e.target.value }));
    setErrors((er) => ({ ...er, [field]: undefined }));
  };

  const create = async (e) => {
    e.preventDefault();
    setBusy(true);
    setErrors({});
    try {
      const staff = await adminApi.createStaff(form);
      notify(`Door-staff account made for ${staff.full_name}. Give them the e-mail and password.`);
      setForm(EMPTY);
      reload();
    } catch (err) {
      if (err.status === 422 && Array.isArray(err.details)) {
        setErrors(Object.fromEntries(err.details.map((d) => [d.field, d.message.replace(/^Value error, /, '')])));
      } else if (err.status === 409) {
        setErrors({ email: err.message });
      } else {
        notify(err.message);
      }
    } finally {
      setBusy(false);
    }
  };

  const toggle = async (s) => {
    if (s.is_active && !window.confirm(`Switch off ${s.full_name}? They will be signed out and can't check tickets.`)) return;
    try {
      await adminApi.setStaffActive(s.id, !s.is_active);
      notify(s.is_active ? `${s.full_name} switched off.` : `${s.full_name} switched back on.`);
      reload();
    } catch (err) {
      notify(err.message);
    }
  };

  return (
    <>
      <header className="admin-head">
        <div>
          <h1>Door staff</h1>
          <p>Accounts for the people at the cinema entrance. They can only check tickets, nothing else.</p>
        </div>
      </header>

      <div className="card-list">
        <section className="admin-card">
          <h2>Add a staff member</h2>
          <form className="form-grid" onSubmit={create} noValidate style={{ marginTop: 14 }}>
            <FormField label="Name" error={errors.full_name} hint="e.g. Gate 1 - Nueplex DHA">
              <input value={form.full_name} onChange={set('full_name')} maxLength={100} autoComplete="off" />
            </FormField>
            <FormField label="E-mail" error={errors.email} hint="What they sign in with">
              <input type="email" value={form.email} onChange={set('email')} autoComplete="off" />
            </FormField>
            <FormField label="Password" error={errors.password} hint="At least 8 characters, with a letter and a number">
              <input type="text" value={form.password} onChange={set('password')} autoComplete="new-password" spellCheck={false} />
            </FormField>
            <div className="actions span-2">
              <Button type="submit" size="sm" disabled={busy}>{busy ? 'Adding…' : 'Add staff account'}</Button>
            </div>
          </form>
        </section>

        <section className="admin-card">
          <h2>Staff accounts</h2>
          {loading && !data && <LoadingState />}
          {error && <ErrorState error={error} onRetry={reload} />}
          {data && data.length === 0 && <p className="tickets-note">No door staff yet.</p>}
          {data && data.length > 0 && (
            <div className="table-wrap">
              <table className="admin-table">
                <thead>
                  <tr><th>Name</th><th>E-mail</th><th>Added</th><th>Status</th><th /></tr>
                </thead>
                <tbody>
                  {data.map((s) => (
                    <tr key={s.id}>
                      <td>{s.full_name}</td>
                      <td>{s.email}</td>
                      <td>{formatDateTime(s.created_at)}</td>
                      <td><span className={`pill pill--${s.is_active ? 'active' : 'inactive'}`}>{s.is_active ? 'Active' : 'Off'}</span></td>
                      <td style={{ textAlign: 'right' }}>
                        <Button variant="ghost" size="sm" onClick={() => toggle(s)}>{s.is_active ? 'Switch off' : 'Switch on'}</Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </section>
      </div>
    </>
  );
}
