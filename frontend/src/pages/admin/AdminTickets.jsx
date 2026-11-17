import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import Button from '../../components/Button.jsx';
import FormField from '../../components/FormField.jsx';

/**
 * Check tickets (/door for door staff, also Admin -> Check tickets): how to check
 * e-tickets, plus a box to type or paste a code when a QR can't be scanned
 * (cracked screen, low brightness...).
 */
export default function AdminTickets() {
  const navigate = useNavigate();
  const [code, setCode] = useState('');
  const [error, setError] = useState('');

  const submit = (e) => {
    e.preventDefault();
    // accept the bare code or the whole link the QR opens
    const clean = code.trim().replace(/\/+$/, '').split('/').pop();
    if (!/^MB[A-Z0-9]{6,10}\.[A-Za-z0-9_-]{10,}$/.test(clean)) {
      setError('Enter the full ticket code, e.g. MB7K2X9Q.Zq3o0lUvXh1nVZ0b (or paste the link).');
      return;
    }
    navigate(`/t/${clean}`);
  };

  return (
    <>
      <header className="admin-head">
        <div>
          <h1>Check tickets</h1>
          <p>Let customers in at the cinema door.</p>
        </div>
      </header>

      <div className="card-list">

      <section className="admin-card">
        <h2>How it works</h2>
        <ol className="tickets-steps">
          <li>Sign in to MovieBuddy on your phone with your door-staff account.</li>
          <li>Point the phone&apos;s normal camera at the customer&apos;s QR code and open the link.</li>
          <li>Green <strong>Valid ticket</strong>: check the film and seats, then tap <strong>Admit</strong>.</li>
          <li>Red <strong>Already used</strong> or <strong>Fake</strong>: do not let them in.</li>
        </ol>
        <p className="tickets-note">Each ticket can be admitted only once, so screenshots or forwarded copies are refused.</p>
      </section>

      <section className="admin-card">
        <h2>Type a code</h2>
        <form onSubmit={submit} noValidate className="form-grid" style={{ marginTop: 14 }}>
          <FormField label="Ticket code or link" error={error}>
            <input
              value={code}
              onChange={(e) => {
                setCode(e.target.value);
                setError('');
              }}
              autoCapitalize="off"
              autoComplete="off"
              spellCheck={false}
              placeholder="MB7K2X9Q.Zq3o0lUvXh1nVZ0b"
            />
          </FormField>
          <Button type="submit">Check ticket</Button>
        </form>
      </section>
      </div>
    </>
  );
}
