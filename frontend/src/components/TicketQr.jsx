import { useEffect, useState } from 'react';
import QRCode from 'qrcode';
import { formatDateTime } from '../utils/format.js';
import './TicketQr.css';

/**
 * The QR on a confirmed e-ticket. It holds the booking's signed ticket code as
 * a link (…/t/<code>), so cinema staff can scan it with any phone camera and
 * land on the door-check page. The code can't be forged, and the first scan at
 * the door marks it used, so copies of it are refused.
 */
export default function TicketQr({ code, bookingRef, checkedInAt }) {
  const [svg, setSvg] = useState('');
  const link = `${window.location.origin}/t/${code}`;

  useEffect(() => {
    let alive = true;
    QRCode.toString(link, { type: 'svg', margin: 1, errorCorrectionLevel: 'M', color: { dark: '#111111', light: '#ffffff' } })
      .then((s) => alive && setSvg(s))
      .catch(() => alive && setSvg(''));
    return () => {
      alive = false;
    };
  }, [link]);

  return (
    <div className={`ticket-qr ${checkedInAt ? 'is-used' : ''}`}>
      <div
        className="ticket-qr__code"
        role="img"
        aria-label={`Ticket QR code for booking ${bookingRef}`}
        // generated locally by the qrcode library from our own link
        dangerouslySetInnerHTML={{ __html: svg }}
      />
      <div className="ticket-qr__text">
        {checkedInAt ? (
          <>
            <p className="ticket-qr__title">Used at the entrance</p>
            <p>Scanned in on {formatDateTime(checkedInAt)}. Enjoy the show!</p>
          </>
        ) : (
          <>
            <p className="ticket-qr__title">Your e-ticket</p>
            <p>Show this QR code at the cinema entrance. Staff scan it once to let you in.</p>
            <p className="ticket-qr__warn">Don&apos;t share it: each ticket can be scanned in only once.</p>
          </>
        )}
        <p className="ticket-qr__ref">{bookingRef}</p>
      </div>
    </div>
  );
}
