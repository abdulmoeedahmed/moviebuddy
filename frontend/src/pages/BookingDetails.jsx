import { useCallback, useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import Button from '../components/Button.jsx';
import FormField from '../components/FormField.jsx';
import Icon from '../components/Icon.jsx';
import StatusBadge from '../components/StatusBadge.jsx';
import CinemaTicket from '../components/CinemaTicket.jsx';
import TicketStack from '../components/TicketStack.jsx';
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

  // The other films that go with this booking, shown as a ticket stack:
  //  - before paying: the rest of the basket (unpaid bookings, payable together)
  //  - after paying: the bookings paid with the same transfer (same payment_group)
  const group = booking?.payment_group;
  const { data: related } = useApi(
    () =>
      unpaid ? bookingsApi.list({ payment: 'unpaid', page_size: 10 })
        : group ? bookingsApi.list({ group, page_size: 20 })
          : Promise.resolve(null),
    [ref, unpaid, group, booking?.status]
  );
  const relatedOthers = (related?.items ?? []).filter((b) => b.booking_ref !== ref);
  const basketOthers = unpaid ? relatedOthers : [];
  // the film picked in the ticket stack; "Your order" shows that film's seats and total
  const [frontRef, setFrontRef] = useState(null);
  useEffect(() => setFrontRef(null), [ref]);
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
  const shown = relatedOthers.find((b) => b.booking_ref === frontRef) ?? booking;
  const method = PAYMENT_LABELS[booking.payment_method] ?? booking.payment_method;

  return (
    <div className="booking-page container page-top">
      <Link className="back-link" to="/bookings">← My bookings</Link>

      {relatedOthers.length > 0
        ? <TicketStack bookings={[booking, ...relatedOthers]} front={frontRef ?? ref} onFront={setFrontRef} />
        : <CinemaTicket booking={booking} />}

      <div className={`booking-panels ${booking.status === 'confirmed' ? 'is-split' : ''}`}>
      <article className={`ticket ticket--${booking.status}`}>
        <div className="ticket__body">
          <p className="collect__eyebrow">Receipt</p>
          <div className="ticket__order-head">
            <h2 className="ticket__order-title">Your order</h2>
            <StatusBadge status={shown.status} payment={shown.payment_status} sold={shown.seats_sold_at_cinema} />
          </div>
          {relatedOthers.length > 0 && (
            <p className="ticket__order-film" key={`film-${shown.booking_ref}`}>
              {shown.show.movie.title} · {formatDateTime(shown.show.starts_at)}
              <span>{relatedOthers.length + 1} films {unpaid ? 'in your basket' : 'paid together'}</span>
            </p>
          )}

          <table className="ticket__prices" key={shown.booking_ref}>
            <tbody>
              {shown.seats.map((s) => (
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
                <td>{formatMoney(shown.total_amount)}</td>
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
                others={basketOthers}
                secondsLeft={secondsLeft}
                onSubmitted={(b, count = 1) => {
                  setData(b);
                  setToast({
                    icon: 'check',
                    text: count > 1
                      ? `Thanks! We're checking your payment for ${count} bookings.`
                      : "Thanks! We're checking your payment.",
                  });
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
                <p className="verify__sub">Usually a few minutes · this page updates by itself</p>
              </div>
            </div>

            <div className="verify__bar" aria-hidden="true"><span /></div>

            <ol className="verify__steps">
              <li className="is-done"><Icon name="check" className="verify__icon" /> Sent</li>
              <li className="is-now"><span className="verify__pulse" aria-hidden="true" /> Checking</li>
              <li><span className="verify__todo" aria-hidden="true" /> Confirmed</li>
            </ol>

            <p className="ticket__paid">
              Seats held until the show · {method} {maskNumber(booking.payer_account)} · TID{' '}
              <span className="ticket__txn">{booking.transaction_id}</span>
            </p>
          </div>
        )}

        {booking.seats_sold_at_cinema && (
          <div className="ticket__notice">
            <p><strong>Seat sold at the cinema.</strong> {booking.payment_note}</p>
            <p className="ticket__paid">
              MovieBuddy sends the {formatMoney(booking.total_amount)} back to {maskNumber(booking.payer_account)}.
            </p>
            {booking.show.status === 'scheduled' && new Date(booking.show.starts_at) > Date.now() && (
              <p>
                <Link className="ticket__repick" to={`/shows/${booking.show.id}`}>Choose other seats</Link>
              </p>
            )}
          </div>
        )}
        {booking.status === 'cancelled' && booking.payment_status === 'rejected' && !booking.seats_sold_at_cinema && (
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
            <span className="collect__code-label">
              Booking number{relatedOthers.length > 0 && ` · ${shown.show.movie.title} (each film has its own)`}
            </span>
            <span className="collect__code-value">{shown.booking_ref}</span>
          </div>

          <ol className="collect__steps">
            <li>
              <span className="collect__num">01</span>
              <p><strong>Go to {shown.show.cinema.name}</strong> before the show</p>
            </li>
            <li>
              <span className="collect__num">02</span>
              <p><strong>Give your name</strong> and this booking number</p>
            </li>
            <li>
              <span className="collect__num">03</span>
              <p><strong>Collect your printed tickets</strong> with the same number</p>
            </li>
          </ol>

          <p className="collect__note">
            <Icon name="alert" className="collect__note-icon" />
            Keep this number private: it proves the tickets are yours.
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
function WalletTransfer({ booking, others, secondsLeft, onSubmitted, onError }) {
  const { data: accounts, error, loading, reload } = useApi(() => paymentsApi.accounts(), []);
  // `others`: the customer's other unpaid bookings (other films), payable with one transfer
  const [skipped, setSkipped] = useState(() => new Set()); // others the customer unticked
  const together = [booking, ...others.filter((b) => !skipped.has(b.booking_ref))];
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
  const amount = together.reduce((sum, b) => sum + Number(b.total_amount), 0);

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
      const details = { method: account.method, payerAccount, transactionId };
      if (together.length > 1) {
        const paid = await bookingsApi.payTogether(together.map((b) => b.booking_ref), details);
        onSubmitted(paid.find((b) => b.booking_ref === booking.booking_ref), paid.length);
        return;
      }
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

      {others.length > 0 && (
        <div className="basket">
          <p className="basket__title">
            <Icon name="ticket" /> Pay for all your films at once
          </p>
          <ul className="basket__list">
            {[booking, ...others].map((b) => {
              const isThis = b.booking_ref === booking.booking_ref;
              const on = isThis || !skipped.has(b.booking_ref);
              return (
                <li key={b.booking_ref} className={on ? '' : 'is-off'}>
                  <label>
                    <input
                      type="checkbox"
                      checked={on}
                      disabled={isThis}
                      onChange={() =>
                        setSkipped((prev) => {
                          const next = new Set(prev);
                          if (next.has(b.booking_ref)) next.delete(b.booking_ref);
                          else next.add(b.booking_ref);
                          return next;
                        })
                      }
                    />
                    <span className="basket__film">{b.show.movie.title}</span>
                    <span className="basket__meta">
                      {formatDateTime(b.show.starts_at)} · {b.seats.map((s) => s.label).join(', ')}
                    </span>
                    <span className="basket__price">{formatMoney(b.total_amount)}</span>
                  </label>
                </li>
              );
            })}
          </ul>
          <p className="basket__total">
            <span>{together.length} {together.length === 1 ? 'booking' : 'bookings'}</span>
            <strong>{formatMoney(amount)}</strong>
          </p>
        </div>
      )}

      <ol className="pay-steps pay-steps--split">
        <li>
          <p className="pay-steps__title">Send <strong>{formatMoney(amount)}</strong> to MovieBuddy</p>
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
          <ul className="pay-tips">
            <li><Icon name="check" /> Exact amount only</li>
            <li><Icon name="ticket" /> Note: <strong>{booking.booking_ref}</strong> <span>(if your app allows)</span></li>
          </ul>
        </li>
        <li>
          <p className="pay-steps__title">Then copy these from your payment SMS</p>
          <form className="ticket__pay-form" onSubmit={submit} noValidate>
            <FormField label={`${label} number you paid from`} error={errors.payer}>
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
            <FormField label="Transaction ID (TID) from the SMS" error={errors.tid}>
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
        <details className="no-refund__more">
          <summary>
            <Icon name="alert" className="no-refund__icon" />
            <strong id="no-refund-title">No refunds or cancellations</strong>
            <span className="no-refund__why">Why?</span>
          </summary>
          <p>
            Cinemas don&apos;t refund tickets, so once you pay this booking can&apos;t be cancelled or refunded.
            Check the film, date, time and seats above before you send the money.
          </p>
        </details>
        <label className="no-refund__agree">
          <input
            type="checkbox"
            checked={agreed}
            onChange={(e) => {
              setAgreed(e.target.checked);
              setErrors((er) => ({ ...er, agree: undefined }));
            }}
          />
          <span>I understand: once paid, <strong>no refunds or cancellations</strong>.</span>
        </label>
        {errors.agree && <p className="no-refund__error" role="alert">{errors.agree}</p>}
      </div>

      <Button size="lg" onClick={submit} disabled={busy}>
        {busy ? 'Sending…' : "I've sent the money"}
      </Button>
      <p className="ticket__demo-note">
        Never share your PIN or OTP · Your ticket is confirmed once the money arrives
      </p>
      <p className="basket__add">
        Booking another film too? <Link to="/#now-showing">Add it now</Link> and pay for both at once.
      </p>
    </>
  );
}
