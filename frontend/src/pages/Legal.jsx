import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { CONTACT, LEGAL_UPDATED, whatsappLink } from '../config/site.js';
import './Legal.css';

/** How to reach MovieBuddy, from src/config/site.js (only the details that are set). */
export function ContactLines() {
  return (
    <ul className="legal__contact">
      {CONTACT.whatsapp && <li>WhatsApp: <a href={whatsappLink(CONTACT.whatsapp)} target="_blank" rel="noreferrer">{CONTACT.whatsapp}</a></li>}
      {CONTACT.email && <li>E-mail: <a href={`mailto:${CONTACT.email}`}>{CONTACT.email}</a></li>}
      {CONTACT.instagram && <li>Instagram: <a href={`https://instagram.com/${CONTACT.instagram}`} target="_blank" rel="noreferrer">@{CONTACT.instagram}</a></li>}
    </ul>
  );
}

function LegalPage({ title, children }) {
  useEffect(() => { document.title = `${title} | MovieBuddy`; }, [title]);
  return (
    <article className="legal container">
      <p className="legal__kicker">Updated {LEGAL_UPDATED}</p>
      <h1 className="legal__title">{title}</h1>
      {children}
      <h2>Contact us</h2>
      <p>Questions about this page, your booking or your data? Get in touch:</p>
      <ContactLines />
    </article>
  );
}

export function Privacy() {
  return (
    <LegalPage title="Privacy Policy">
      <p className="legal__lead">
        MovieBuddy lets you browse showtimes and book cinema seats in Karachi. This page explains what we
        collect, why, and what you can ask us to do with it. We never sell your data.
      </p>

      <h2>What we collect</h2>
      <ul>
        <li><strong>Your account:</strong> name, e-mail, mobile number (if you add one) and your password, which we only store in scrambled (hashed) form.</li>
        <li><strong>Your bookings:</strong> the show, seats, price, booking number and their status.</li>
        <li><strong>Your payments:</strong> the wallet (Easypaisa or JazzCash), the number you paid from and the transaction ID you give us, so we can match your payment. We never see your wallet PIN or card details.</li>
        <li><strong>The waitlist:</strong> if you join it, your name, mobile number, e-mail (optional), favourite cinema and where you heard about us.</li>
        <li><strong>Technical data:</strong> your IP address, used briefly to stop abuse (for example too many sign-in attempts). We don't use advertising trackers.</li>
      </ul>

      <h2>Why we use it</h2>
      <ul>
        <li>To hold your seats, check your payment and confirm your booking.</li>
        <li>To share your name, booking number and seats with the cinema, so it can prepare your tickets for collection.</li>
        <li>To contact you about your booking, a cancelled show, a refund or a password reset.</li>
        <li>If you joined the waitlist, to tell you when MovieBuddy opens. Nothing else, and you can ask to be removed at any time.</li>
        <li>To keep the service safe and working.</li>
      </ul>

      <h2>Who else sees it</h2>
      <ul>
        <li><strong>The cinema</strong> you booked with, for your booking only.</li>
        <li><strong>Our hosting providers</strong> (Render, Vercel and Neon), which run the website and store the database for us.</li>
        <li><strong>The authorities</strong>, only if Pakistani law requires it.</li>
      </ul>

      <h2>How long we keep it</h2>
      <p>
        We keep your account and bookings while your account exists, and booking and payment records for as long as
        we need them for accounting and disputes. Waitlist details are deleted if you ask, or once they're no longer
        needed after launch.
      </p>

      <h2>Your choices</h2>
      <p>
        You can ask us to show you, correct or delete your data, or to take you off the waitlist. Contact us using the
        details below. Some booking records may need to be kept for accounting.
      </p>
    </LegalPage>
  );
}

export function Terms() {
  return (
    <LegalPage title="Terms of Use">
      <p className="legal__lead">
        These terms apply when you use MovieBuddy to book cinema seats in Karachi. By booking you agree to them.
      </p>

      <h2>What MovieBuddy does</h2>
      <p>
        MovieBuddy shows the cinemas' showtimes and seat maps and books seats for you with the cinema. The film, the
        hall and the show itself are run by the cinema, and its own rules (age ratings, food, entry times) apply.
      </p>

      <h2>Booking and holding seats</h2>
      <ul>
        <li>When you choose seats, we hold them for 10 minutes while you pay. If you don't pay in time, they're released.</li>
        <li>Prices shown are the cinema's ticket prices. Any booking fee is shown before you pay.</li>
        <li>You need an account to book. Keep your password to yourself; bookings made from your account are your responsibility.</li>
      </ul>

      <h2>Paying</h2>
      <ul>
        <li>You pay by sending the amount shown to MovieBuddy's Easypaisa or JazzCash account, then telling us the number you paid from and the transaction ID.</li>
        <li>Your booking is confirmed once we've checked that the payment arrived. Until then it shows as being checked.</li>
        <li>Sending a wrong or false transaction ID cancels the booking.</li>
      </ul>

      <h2 id="refunds">Cancellations and refunds</h2>
      <ul>
        <li><strong>Tickets are non-refundable once paid,</strong> as at the cinema's own counter. You can't cancel a confirmed booking.</li>
        <li>If <strong>the cinema cancels the show</strong>, or <strong>your seats were already sold at the cinema</strong> before we could confirm them, we cancel the booking and send your money back to the number you paid from, in full.</li>
        <li>If your payment can't be matched, the booking is cancelled. Contact us if you did pay and we'll sort it out.</li>
        <li>Refunds are sent by hand to your wallet as soon as we can.</li>
      </ul>

      <h2>Collecting your tickets</h2>
      <p>
        Give your name and booking number at the cinema's counter before the show to collect your tickets. Arrive in
        good time: the cinema may not let you in after the film has started.
      </p>

      <h2>Fair use</h2>
      <p>
        Don't misuse MovieBuddy: no fake bookings, reselling tickets, automated scraping or attempts to break the site.
        We may close accounts that do.
      </p>

      <h2>Our responsibility</h2>
      <p>
        We work hard to keep showtimes, prices and seat maps accurate, but they come from the cinemas and can change.
        Our responsibility for a booking is limited to the amount you paid for it. Nothing here takes away rights you
        have under Pakistani law.
      </p>

      <h2>Changes</h2>
      <p>
        We may update these terms; the date at the top shows the latest version. These terms are governed by the laws
        of Pakistan. See also our <Link to="/privacy">Privacy Policy</Link>.
      </p>
    </LegalPage>
  );
}
