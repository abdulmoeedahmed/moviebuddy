import { useEffect, useState } from 'react';
import { Link, useOutletContext } from 'react-router-dom';
import Button from '../../components/Button.jsx';
import FormField from '../../components/FormField.jsx';
import LoadingState, { ErrorState } from '../../components/LoadingState.jsx';
import useApi from '../../hooks/useApi.js';
import { adminApi } from '../../api/admin.js';
import { PAYMENT_LABELS, spacedNumber } from '../BookingDetails.jsx';

const METHODS = ['easypaisa', 'jazzcash', 'nayapay', 'sadapay'];

/**
 * MovieBuddy's own wallets. Customers send ticket money to these numbers and
 * enter the transaction ID; admins then approve it under Bookings.
 */
export default function AdminPayments() {
  const { notify } = useOutletContext();
  const { data, error, loading, reload } = useApi(() => adminApi.paymentAccounts(), []);

  if (loading && !data) return <LoadingState />;
  if (error) return <ErrorState error={error} onRetry={reload} />;

  const byMethod = Object.fromEntries(data.map((a) => [a.method, a]));
  const active = data.filter((a) => a.is_active).length;

  return (
    <>
      <header className="admin-head">
        <div>
          <h1>Payments</h1>
          <p>
            The wallets customers send money to. {active ? `${active} offered at checkout.` : 'None offered yet: customers can’t pay.'}{' '}
            Check incoming payments under <Link to="/admin/bookings?payment=submitted">Bookings → Payments to check</Link>.
          </p>
        </div>
      </header>

      <div className="card-list">
        {METHODS.map((m) => (
          <AccountCard key={m} method={m} account={byMethod[m]} notify={notify} onSaved={reload} />
        ))}
      </div>
    </>
  );
}

function AccountCard({ method, account, notify, onSaved }) {
  const [number, setNumber] = useState('');
  const [title, setTitle] = useState('');
  const [isActive, setIsActive] = useState(true);
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setNumber(account ? spacedNumber(account.account_number) : '');
    setTitle(account?.account_title ?? '');
    setIsActive(account?.is_active ?? true);
  }, [account]);

  const label = PAYMENT_LABELS[method];

  const save = async (e) => {
    e.preventDefault();
    setBusy(true);
    setErrors({});
    try {
      await adminApi.savePaymentAccount(method, { account_number: number, account_title: title, is_active: isActive });
      notify(`${label} account saved.`);
      onSaved();
    } catch (err) {
      if (err.status === 422 && Array.isArray(err.details)) {
        setErrors(Object.fromEntries(err.details.map((d) => [d.field, d.message.replace(/^Value error, /, '')])));
      } else {
        notify(err.message);
      }
    } finally {
      setBusy(false);
    }
  };

  const remove = async () => {
    if (!window.confirm(`Stop accepting ${label} and remove this number?`)) return;
    try {
      await adminApi.deletePaymentAccount(method);
      notify(`${label} removed.`);
      onSaved();
    } catch (err) {
      notify(err.message);
    }
  };

  return (
    <section className="admin-card">
      <div className="admin-card__head">
        <div>
          <h2>{label}</h2>
          <p>
            {account
              ? account.is_active ? 'Offered at checkout' : 'Saved, but hidden from checkout'
              : 'Not set up'}
          </p>
        </div>
        <span className={`pill pill--${account?.is_active ? 'active' : 'inactive'}`}>
          {account?.is_active ? 'Active' : 'Off'}
        </span>
      </div>
      <form className="form-grid" onSubmit={save} noValidate style={{ marginTop: 14 }}>
        <FormField label="Wallet number" error={errors.account_number} hint="Where customers send the money">
          <input type="tel" inputMode="numeric" placeholder="03XX XXXXXXX" value={number} onChange={(e) => setNumber(e.target.value)} />
        </FormField>
        <FormField label="Account title" error={errors.account_title} hint="The name customers see when sending">
          <input value={title} onChange={(e) => setTitle(e.target.value)} placeholder="e.g. MovieBuddy" maxLength={100} />
        </FormField>
        <label className="check span-2">
          <input type="checkbox" checked={isActive} onChange={(e) => setIsActive(e.target.checked)} /> Offer at checkout
        </label>
        <div className="actions span-2" style={{ display: 'flex', gap: 8 }}>
          <Button type="submit" size="sm" disabled={busy}>{busy ? 'Saving…' : 'Save'}</Button>
          {account && <Button variant="ghost" size="sm" onClick={remove}>Remove</Button>}
        </div>
      </form>
    </section>
  );
}
