import { useEffect, useState } from 'react';
import Button from './Button.jsx';
import Icon from './Icon.jsx';
import Modal from './Modal.jsx';
import { formatDateTime, formatMoney } from '../utils/format.js';
import './WalletCheckout.css';

const APPROVE_SECONDS = 60;

/** 03001234567 -> 0300 •••• 567 */
export const maskNumber = (n) => `${n.slice(0, 4)} •••• ${n.slice(-3)}`;
/** 03001234567 -> 0300 1234567 */
const spaced = (n) => `${n.slice(0, 4)} ${n.slice(4)}`;

/**
 * Demo wallet checkout. Mirrors how Easypaisa / JazzCash collect a payment:
 *   1. a request is sent to the customer's wallet number
 *   2. they approve it on their phone (shown here as a mock phone prompt)
 *   3. the gateway confirms and issues a transaction ID (receipt)
 * `onPay()` calls the API; it resolves to the paid booking or throws.
 * A decline (HTTP 402) keeps the seats held so the customer can try again.
 */
export default function WalletCheckout({ open, wallet, number, amount, bookingRef, onPay, onPaid, onClose }) {
  const [step, setStep] = useState('approve'); // approve | processing | success | failed
  const [seconds, setSeconds] = useState(APPROVE_SECONDS);
  const [failure, setFailure] = useState('');
  const [receipt, setReceipt] = useState(null);

  // Fresh request each time the dialog opens
  useEffect(() => {
    if (open) {
      setStep('approve');
      setSeconds(APPROVE_SECONDS);
      setFailure('');
      setReceipt(null);
    }
  }, [open]);

  // Approval window, like a real wallet push request
  useEffect(() => {
    if (!open || step !== 'approve') return undefined;
    if (seconds === 0) {
      setFailure('The payment request timed out. No money was taken.');
      setStep('failed');
      return undefined;
    }
    const t = setTimeout(() => setSeconds((s) => s - 1), 1000);
    return () => clearTimeout(t);
  }, [open, step, seconds]);

  const approve = async () => {
    setStep('processing');
    const wait = new Promise((r) => setTimeout(r, 1400)); // the gateway takes a moment
    try {
      const [paid] = await Promise.all([onPay(), wait]);
      setReceipt(paid);
      setStep('success');
    } catch (err) {
      await wait;
      if (err.status === 402) {
        setFailure(err.message);
        setStep('failed');
      } else {
        onClose(err); // e.g. hold expired: the page reloads and explains
      }
    }
  };

  const decline = () => {
    setFailure('You declined the request in the app. No money was taken.');
    setStep('failed');
  };

  const done = () => {
    onPaid(receipt);
    onClose();
  };

  const title = { approve: 'Approve payment', processing: 'Processing payment', success: 'Payment successful', failed: 'Payment failed' }[step];

  return (
    <Modal open={open} title={title} onClose={step === 'success' ? done : () => step !== 'processing' && onClose()}>
      {step === 'approve' && (
        <div className="wallet">
          <p className="wallet__lead">
            We sent a payment request to <strong>{spaced(number)}</strong>. Open your {wallet.label} app and approve it.
          </p>

          <div className="wallet__phone" aria-label={`${wallet.label} payment request (demo)`}>
            <div className="wallet__notch" aria-hidden="true" />
            <div className="wallet__push">
              <div className="wallet__app">
                <span className="wallet__app-mark" aria-hidden="true">{wallet.label.charAt(0)}</span>
                <span>{wallet.label}</span>
                <span className="wallet__demo-tag">Demo</span>
              </div>
              <p className="wallet__push-title">Payment request</p>
              <p className="wallet__push-text">
                MovieBuddy is requesting <strong>{formatMoney(amount)}</strong> for booking {bookingRef}.
              </p>
              <div className="wallet__push-actions">
                <Button variant="ghost" size="sm" onClick={decline}>Decline</Button>
                <Button size="sm" onClick={approve}>Approve</Button>
              </div>
            </div>
          </div>

          <p className="wallet__timer" role="timer">
            <Icon name="clock" /> Waiting for approval · 0:{String(seconds).padStart(2, '0')}
          </p>
        </div>
      )}

      {step === 'processing' && (
        <div className="wallet wallet--center">
          <span className="wallet__spinner" aria-hidden="true" />
          <p className="wallet__lead">Confirming with {wallet.label}…</p>
        </div>
      )}

      {step === 'success' && receipt && (
        <div className="wallet wallet--center">
          <span className="wallet__result wallet__result--ok"><Icon name="check" size={46} /></span>
          <p className="wallet__amount">{formatMoney(receipt.total_amount)}</p>
          <dl className="wallet__receipt">
            <div><dt>Transaction ID</dt><dd className="wallet__mono">{receipt.transaction_id}</dd></div>
            <div><dt>Paid with</dt><dd>{wallet.label} · {maskNumber(number)}</dd></div>
            <div><dt>Booking</dt><dd className="wallet__mono">{receipt.booking_ref}</dd></div>
            <div><dt>Date</dt><dd>{formatDateTime(receipt.confirmed_at)}</dd></div>
          </dl>
          <Button size="lg" onClick={done}>View e-ticket</Button>
        </div>
      )}

      {step === 'failed' && (
        <div className="wallet wallet--center">
          <span className="wallet__result wallet__result--bad"><Icon name="alert" size={46} /></span>
          <p className="wallet__lead">{failure}</p>
          <p className="wallet__hint">Your seats are still held. You can try again or use another wallet.</p>
          <Button size="lg" onClick={() => onClose()}>Try again</Button>
        </div>
      )}
    </Modal>
  );
}
