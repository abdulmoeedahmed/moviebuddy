import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import Button from '../components/Button.jsx';
import FormField from '../components/FormField.jsx';
import Icon from '../components/Icon.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import CinemaTicket from '../components/CinemaTicket.jsx';
import Toast from '../components/Toast.jsx';
import LoadingState, { ErrorState } from '../components/LoadingState.jsx';
import useApi from '../hooks/useApi.js';
import useCountdown from '../hooks/useCountdown.js';
import { bookingsApi, paymentsApi } from '../api/moviebuddy.js';
import { formatDateTime, formatMoney } from '../utils/format.js';
import './BookingDetails.css';

export const PAYMENT_LABELS = {
  easypaisa: 'Easypaisa',
  jazzcash: 'JazzCash',
  nayapay: 'NayaPay',
  sadapay: 'SadaPay',
  // older bookings may have been paid by a method no longer offered
  card: 'Debit / credit card',
  wallet: 'JazzCash / Easypaisa',
  cash: 'Cash at the cinema',
};

/** 03001234567 -> 0300 1234567 */
export const spacedNumber = (n) => (n ? `${n.slice(0, 4)} ${n.slice(4)}` : '');
/** 03001234567 -> 0300 •••• 567 */
export const maskNumber = (n) => (n ? `${n.slice(0, 4)} •••• ${n.slice(-3)}` : '');

/** Keep digits only; accept +92 3XX... and turn it into 03XX... */
function normaliseNumber(raw) {
  let digits = raw.replace(/\D/g, '');
  if (digits.startsWith('92') && digits.length === 12) digits = `0${digits.slice(2)}`;
  return digits;
}
const isWalletNumber = (n) => /^03\d{9}$/.test(n);
const cleanTid = (raw) => raw.replace(/\s+/g, '').toUpperCase();
const isTid = (t) => /^[A-Z0-9]{6,30}$/.test(t);

/**
 * One booking.
 *  - pending, unpaid:    seat-hold countdown + "send money to MovieBuddy's wallet,
 *                        then enter the transaction ID"
 *  - pending, submitted: waiting for an admin to see the money arrive
 *  - confirmed:          e-ticket
 *  - cancelled / refunded: summary (with the reason if a payment was rejected)
 */
export default function BookingDetails() {
  const { ref } = useParams();
  const { data: booking, error, loading, reload, setData } = useApi(() => bookingsApi.get(ref), [ref]);
  const [busy, setBusy] = useState(false);
  const [toast, setToast] = useState('');
  const closeToast = useCallback(() => setToast(''), []);

  const unpaid = booking?.status === 'pending' && booking.payment_status === 'unpaid';
  const checking = booking?.status === 'pending' && booking.payment_status === 'submitted';

  const secondsLeft = useCountdown(unpaid ? booking.expires_at : null);
  const holdExpired = unpaid && secondsLeft === 0;

  // When the hold runs out, ask the API: it will report the booking as cancelled.
  useEffect(() => {
    if (holdExpired) {
      const t = setTimeout(reload, 1500);
      return () => clearTimeout(t);
    }
    return undefined;
  }, [holdExpired, reload]);

  // While an admin checks the payment, look again every few seconds (and straight
  // away when the customer comes back to the tab), so the ticket appears by itself.
  useEffect(() => {
    if (!checking) return undefined;
    let busyCheck = false;
    const look = async () => {
      if (busyCheck || document.hidden) return;
      busyCheck = true;
      try {
        const fresh = await bookingsApi.get(ref);
        if (fresh.payment_status !== 'submitted') {
          setData(fresh);
          window.scrollTo({ top: 0, behavior: 'smooth' });
          setToast(fresh.status === 'confirmed'
            ? { icon: 'check', text: 'Payment verified. Your ticket is confirmed!' }
            : 'Your payment could not be verified.');
        }
      } catch {
        /* try again next time */
      } finally {
        busyCheck = false;
      }
    };
    const t = setInterval(look, 5000);
    const onVisible = () => !document.hidden && look();
    document.addEventListener('visibilitychange', onVisible);
    window.addEventListener('focus', onVisible);
    return () => {
      clearInterval(t);
      document.removeEventListener('visibilitychange', onVisible);
      window.removeEventListener('focus', onVisible);
    };
  }, [checking, ref, setData]);

  const cancel = async () => {
    const refund = booking.status === 'confirmed';
    const ok = window.confirm(
      refund
        ? 'Cancel this booking? The seats are released and MovieBuddy sends your money back to your wallet.'
        : 'Release these seats?'
    );
    if (!ok) return;
    setBusy(true);
    try {
      setData(await bookingsApi.cancel(ref));
      setToast(refund ? 'Booking cancelled. Your refund is on its way.' : 'Seats released.');
    } catch (err) {
      setToast(err.message);
      reload();
    } finally {
      setBusy(false);
    }
  };

  if (loading && !booking) return <div className="container page-top"><LoadingState label="Loading booking…" /></div>;
  if (error && !booking) {
    return (
      <div className="container page-top">
        <ErrorState title={error.status === 404 ? 'Booking not found' : "Couldn't load booking"} error={error} onRetry={reload} />
      </div>
    );
  }

  const { show } = booking;
  const method = PAYMENT_LABELS[booking.payment_method] ?? booking.payment_method;

  return (
    <div className="booking-page container page-top">
      <Link className="back-link" to="/bookings">← My bookings</Link>

      <CinemaTicket booking={booking} />

      <div className={`booking-panels ${booking.status === 'confirmed' ? 'is-split' : ''}`}>
      <article className={`ticket ticket--${booking.status}`}>
        <div className="ticket__body">
          <p className="collect__eyebrow">Receipt</p>
          <div className="ticket__order-head">
            <h2 className="ticket__order-title">Your order</h2>
            <StatusBadge status={booking.status} payment={booking.payment_status} />
          </div>

          <table className="ticket__prices">
            <tbody>
              {booking.seats.map((s) => (
                <tr key={s.seat_id}>
                  <td>
                    <span className="ticket__seat">{s.label}</span>
                    <span className="ticket__seat-type">{s.seat_type}</span>
                  </td>
                  <td>{formatMoney(s.price)}</td>
                </tr>
              ))}
            </tbody>
            <tfoot>
              <tr>
                <td>Total</td>
                <td>{formatMoney(booking.total_amount)}</td>
              </tr>
            </tfoot>
          </table>

          {booking.status === 'confirmed' && (
            <p className="ticket__paid ticket__paid--order">
              Paid by {method}
              {booking.payer_account && ` · ${maskNumber(booking.payer_account)}`}
              {booking.transaction_id && <> · Transaction ID <span className="ticket__txn">{booking.transaction_id}</span></>}
            </p>
          )}
        </div>

        {unpaid && (
          <section className="ticket__pay" aria-labelledby="pay-title">
            {holdExpired ? (
              <p className="ticket__notice">Your seat hold has expired. Checking…</p>
            ) : (
              <WalletTransfer
                booking={booking}
                secondsLeft={secondsLeft}
                onSubmitted={(b) => {
                  setData(b);
                  setToast({ icon: 'check', text: "Thanks! We're checking your payment." });
                }}
                onError={(err) => {
                  setToast(err.message);
                  if (err.status === 409) reload();
                }}
              />
            )}
          </section>
        )}

        {checking && (
          <div className="verify" role="status" aria-live="polite">
            <div className="verify__head">
              <span className="verify__spinner" aria-hidden="true">
                <svg viewBox="0 0 24 24">
                  <circle cx="12" cy="12" r="10.5" fill="currentColor" />
                  {[0, 1, 2, 3, 4].map((k) => {
                    const a = (k * 2 * Math.PI) / 5 - Math.PI / 2;
                    return <circle key={k} cx={12 + Math.cos(a) * 6.2} cy={12 + Math.sin(a) * 6.2} r="2.6" className="verify__hole" />;
                  })}
                  <circle cx="12" cy="12" r="1.3" className="verify__hole" />
                </svg>
              </span>
              <div>
                <p className="verify__title">Verifying your payment<span className="verify__dots" aria-hidden="true" /></p>
                <p className="verify__sub">Usually a few minutes. Stay here: this page updates by itself.</p>
              </div>
            </div>

            <div className="verify__bar" aria-hidden="true"><span /></div>

            <ol className="verify__steps">
              <li className="is-done"><Icon name="check" className="verify__icon" /> Payment sent from your {method}</li>
              <li className="is-now"><span className="verify__pulse" aria-hidden="true" /> MovieBuddy is checking the money arrived</li>
              <li><span className="verify__todo" aria-hidden="true" /> Your ticket is confirmed</li>
            </ol>

            <p className="ticket__paid">
              Your seats are held until the show. {method} · from {maskNumber(booking.payer_account)} · Transaction ID{' '}
              <span className="ticket__txn">{booking.transaction_id}</span>
            </p>
          </div>
        )}

        {booking.status === 'cancelled' && booking.payment_status === 'rejected' && (
          <div className="ticket__notice">
            <p><strong>Payment not verified.</strong> {booking.payment_note}</p>
            <p className="ticket__paid">
              {method} · Transaction ID <span className="ticket__txn">{booking.transaction_id}</span>.
              The seats were released. If you did send the money, contact MovieBuddy with this transaction ID.
            </p>
          </div>
        )}
        {booking.status === 'cancelled' && booking.payment_status !== 'rejected' && (
          <p className="ticket__notice">These seats were released{booking.cancelled_at ? ` on ${formatDateTime(booking.cancelled_at)}` : ''}.</p>
        )}
        {booking.status === 'refunded' && (
          <p className="ticket__notice">
            This booking was cancelled{booking.cancelled_at ? ` on ${formatDateTime(booking.cancelled_at)}` : ''}.
            {booking.payer_account
              ? ` MovieBuddy sends the ${formatMoney(booking.total_amount)} back to ${maskNumber(booking.payer_account)}.`
              : ' It was refunded.'}
          </p>
        )}

        {booking.can_cancel && !holdExpired && (
          <footer className="ticket__footer">
            <Button variant="ghost" size="sm" onClick={cancel} disabled={busy}>
              {booking.status === 'confirmed' ? 'Cancel booking & refund' : 'Release seats'}
            </Button>
          </footer>
        )}
      </article>

      {booking.status === 'confirmed' && (
        <section className="collect" aria-labelledby="collect-title">
          <p className="collect__eyebrow">At the cinema</p>
          <h2 id="collect-title" className="collect__title">Collect your tickets</h2>

          <div className="collect__code">
            <span className="collect__code-label">Booking number</span>
            <span className="collect__code-value">{booking.booking_ref}</span>
          </div>

          <ol className="collect__steps">
            <li>
              <span className="collect__num">01</span>
              <p><strong>Go to {show.cinema.name}</strong> before the show starts.</p>
            </li>
            <li>
              <span className="collect__num">02</span>
              <p><strong>Tell the staff your name</strong> and show this booking number.</p>
            </li>
            <li>
              <span className="collect__num">03</span>
              <p><strong>Get your printed tickets</strong>, marked with the same number.</p>
            </li>
          </ol>

          <p className="collect__note">
            <Icon name="alert" className="collect__note-icon" />
            Keep this number to yourself: it is how the cinema knows the tickets are yours.
          </p>
        </section>
      )}
      </div>

      <Toast message={toast} onClose={closeToast} duration={4000} />
    </div>
  );
}

/**
 * Pay by sending money to MovieBuddy's own wallet:
 *   1. pick a wallet MovieBuddy accepts, see its number and account title
 *   2. send the exact total from your wallet app
 *   3. enter your wallet number and the transaction ID from the SMS
 */
function WalletTransfer({ booking, secondsLeft, onSubmitted, onError }) {
  const { data: accounts, error, loading, reload } = useApi(() => paymentsApi.accounts(), []);
  const [method, setMethod] = useState('');
  const [payer, setPayer] = useState('');
  const [tid, setTid] = useState('');
  const [errors, setErrors] = useState({});
  const [busy, setBusy] = useState(false);
  const [copied, setCopied] = useState('');
  const [agreed, setAgreed] = useState(false);

  useEffect(() => {
    if (accounts?.length && !accounts.some((a) => a.method === method)) setMethod(accounts[0].method);
  }, [accounts, method]);

  const timer = (
    <div className="ticket__timer" role="timer">
      Seats held for <strong>{Math.floor(secondsLeft / 60)}:{String(secondsLeft % 60).padStart(2, '0')}</strong>
    </div>
  );

  if (loading && !accounts) return <>{timer}<LoadingState label="Loading payment options…" /></>;
  if (error) return <>{timer}<ErrorState title="Couldn't load payment options" error={error} onRetry={reload} /></>;
  if (!accounts.length) {
    return (
      <>
        {timer}
        <p className="ticket__notice ticket__notice--flush">
          Online payment isn't set up yet. Please try again later or release the seats.
        </p>
      </>
    );
  }

  const account = accounts.find((a) => a.method === method) ?? accounts[0];
  const label = PAYMENT_LABELS[account.method];
  const amount = Number(booking.total_amount);

  const copy = async (text, what) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(what);
      setTimeout(() => setCopied(''), 1500);
    } catch {
      /* clipboard blocked: the number is on screen */
    }
  };

  const submit = async (e) => {
    e.preventDefault();
    const payerAccount = normaliseNumber(payer);
    const transactionId = cleanTid(tid);
    const next = {};
    if (!isWalletNumber(payerAccount)) next.payer = 'Enter the 11-digit number you paid from (starts with 03)';
    if (!isTid(transactionId)) next.tid = 'Enter the transaction ID (TID) from your payment SMS';
    if (!agreed) next.agree = 'Please confirm you understand tickets are non-refundable';
    setErrors(next);
    if (Object.keys(next).length) return;

    setBusy(true);
    try {
      onSubmitted(await bookingsApi.submitPayment(booking.booking_ref, {
        method: account.method,
        payerAccount,
        transactionId,
      }));
    } catch (err) {
      onError(err);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <div className="pay-head">
        <div>
          <p className="collect__eyebrow">Payment</p>
          <h2 id="pay-title" className="pay-head__title">Pay with your wallet</h2>
        </div>
        {timer}
      </div>

      {accounts.length > 1 && (
        <div className="pay-options" role="radiogroup" aria-label="Wallet">
          {accounts.map((a) => (
            <label key={a.method} className={`pay-option ${account.method === a.method ? 'is-active' : ''}`}>
              <input
                type="radio"
                name="payment"
                value={a.method}
                checked={account.method === a.method}
                onChange={() => setMethod(a.method)}
              />
              {PAYMENT_LABELS[a.method]}
            </label>
          ))}
        </div>
      )}

      <ol className="pay-steps pay-steps--split">
        <li>
          <p className="pay-steps__title">Send <strong>{formatMoney(amount)}</strong> from your {label} app to</p>
          <div className="pay-account">
            <div>
              <span className="pay-account__label">{label} account</span>
              <span className="pay-account__number">{spacedNumber(account.account_number)}</span>
              <span className="pay-account__title">{account.account_title}</span>
            </div>
            <Button variant="secondary" size="sm" onClick={() => copy(account.account_number, 'number')}>
              <Icon name={copied === 'number' ? 'check' : 'copy'} /> {copied === 'number' ? 'Copied' : 'Copy'}
            </Button>
          </div>
          <p className="pay-steps__hint">
            Send the exact amount. Add <strong>{booking.booking_ref}</strong> in the note if your app allows it.
          </p>
        </li>
        <li>
          <p className="pay-steps__title">Enter the details from your payment SMS</p>
          <form className="ticket__pay-form" onSubmit={submit} noValidate>
            <FormField label={`Your ${label} number`} error={errors.payer} hint="The number you sent the money from">
              <input
                type="tel"
                inputMode="numeric"
                autoComplete="tel-national"
                placeholder="03XX XXXXXXX"
                maxLength={16}
                value={payer}
                onChange={(e) => setPayer(e.target.value)}
              />
            </FormField>
            <FormField label="Transaction ID (TID)" error={errors.tid} hint="Shown in the SMS / app receipt after sending">
              <input
                type="text"
                autoCapitalize="characters"
                autoComplete="off"
                spellCheck={false}
                placeholder="e.g. 012345678901"
                maxLength={40}
                value={tid}
                onChange={(e) => setTid(e.target.value)}
              />
            </FormField>
          </form>
        </li>
      </ol>

      {/* no refunds: the rule, then the tick that confirms it, in one strip */}
      <div className={`no-refund ${errors.agree ? 'has-error' : ''}`} role="group" aria-labelledby="no-refund-title">
        <p className="no-refund__line">
          <Icon name="alert" className="no-refund__icon" />
          <span>
            <strong id="no-refund-title">No refunds or cancellations.</strong>{' '}
            Cinemas don&apos;t refund tickets, so once you pay this booking can&apos;t be cancelled or refunded.
            Check the film, date, time and seats above before you send the money.
          </span>
        </p>
        <label className="no-refund__agree">
          <input
            type="checkbox"
            checked={agreed}
            onChange={(e) => {
              setAgreed(e.target.checked);
              setErrors((er) => ({ ...er, agree: undefined }));
            }}
          />
          <span>I understand these tickets are <strong>non-refundable</strong> and can&apos;t be cancelled once paid.</span>
        </label>
        {errors.agree && <p className="no-refund__error" role="alert">{errors.agree}</p>}
      </div>

      <Button size="lg" onClick={submit} disabled={busy}>
        {busy ? 'Sending…' : "I've sent the money"}
      </Button>
      <p className="ticket__demo-note">
        Never share your wallet PIN or OTP. MovieBuddy confirms your ticket once the payment reaches our account.
      </p>
    </>
  );
}
