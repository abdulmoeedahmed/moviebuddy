import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { BUSINESS, CINEMA_BRANDS, POLICY_DATE } from '../legal/business.js';
import './Legal.css';

/**
 * Policy pages: /privacy, /terms, /cookies, /refunds.
 * Written to describe what MovieBuddy actually does (data stored, manual
 * wallet payments checked by an admin, 10-minute seat holds, no tracking).
 * If the site changes how it handles data or money, update these too.
 */
const Mail = () => <a href={`mailto:${BUSINESS.email}`}>{BUSINESS.email}</a>;

function LegalPage({ title, children }) {
  useEffect(() => {
    document.title = `${title} | MovieBuddy`;
    return () => {
      document.title = 'MovieBuddy | Cinema Tickets in Karachi';
    };
  }, [title]);

  return (
    <article className="legal container page-top">
      <header className="legal__head">
        <p className="eyebrow">Legal</p>
        <h1 className="legal__title">{title}</h1>
        <p className="legal__date">Last updated {POLICY_DATE}</p>
      </header>
      <div className="legal__body">{children}</div>
      <nav className="legal__nav" aria-label="Policies">
        <Link to="/privacy">Privacy Policy</Link>
        <Link to="/terms">Terms &amp; Conditions</Link>
        <Link to="/cookies">Cookie Policy</Link>
        <Link to="/refunds">Refund Policy</Link>
      </nav>
    </article>
  );
}

function WhoWeAre() {
  return (
    <p>
      {BUSINESS.name} is run by {BUSINESS.owners}, {BUSINESS.about}, based in {BUSINESS.city}. You
      can reach us at <Mail />.
    </p>
  );
}

/* ------------------------------------------------------------------ privacy */
export function PrivacyPolicy() {
  return (
    <LegalPage title="Privacy Policy">
      <p className="legal__lead">
        This policy explains what personal information MovieBuddy collects, why, who it is shared
        with and the choices you have. We collect only what we need to run bookings.
      </p>

      <h2>1. Who we are</h2>
      <WhoWeAre />

      <h2>2. What we collect</h2>
      <ul>
        <li>
          <strong>Your account:</strong> full name, email address, phone number (optional) and a
          password. Passwords are stored only as a one-way hash (bcrypt); we cannot read them.
        </li>
        <li>
          <strong>Your bookings:</strong> the film, cinema, show time, seats, price and booking
          status.
        </li>
        <li>
          <strong>Payment details you give us:</strong> the wallet you paid with (for example
          Easypaisa), the mobile number you paid from and the transaction ID, plus notes our team
          adds when checking the payment. We never ask for or store your wallet PIN, OTP, card
          number or bank login.
        </li>
        <li>
          <strong>Technical information:</strong> like every website, our hosting providers record
          basic request logs (such as IP address, browser type and time of request) to keep the
          service running and secure.
        </li>
        <li>
          <strong>On your device:</strong> a sign-in token, the area you chose and seats you picked
          before signing in. See the <Link to="/cookies">Cookie Policy</Link>.
        </li>
      </ul>
      <p>
        We do <strong>not</strong> use advertising, analytics or tracking tools, and we do not sell
        or rent your information to anyone.
      </p>

      <h2>3. Why we use it</h2>
      <ul>
        <li>To create and secure your account and let you sign in.</li>
        <li>To hold seats, record bookings and show your tickets.</li>
        <li>To check that a payment really arrived before confirming a booking, and to prevent fraud.</li>
        <li>To send refunds back to the wallet you paid from.</li>
        <li>To answer you when you contact us, and to meet legal obligations.</li>
      </ul>

      <h2>4. Who we share it with</h2>
      <p>We share personal information only with services that run the site for us, under their own data protection terms:</p>
      <ul>
        <li><strong>Render</strong> (application server) and <strong>Vercel</strong> (website hosting).</li>
        <li><strong>Neon</strong> (database where accounts and bookings are stored).</li>
      </ul>
      <p>
        These providers may store data on servers outside Pakistan. We may also disclose information
        if the law requires it, for example to comply with a lawful request from authorities. We do
        not share your information with cinemas or advertisers.
      </p>

      <h2>5. How long we keep it</h2>
      <ul>
        <li>Account details: until you ask us to delete your account.</li>
        <li>
          Booking and payment records: up to 2 years after the show, so we can handle refunds,
          disputes and our own records. After that they are deleted or anonymised.
        </li>
        <li>Server logs: kept by our hosting providers for short periods only.</li>
      </ul>

      <h2>6. Your choices and rights</h2>
      <p>
        You can ask us to show you the information we hold about you, correct it, or delete your
        account and its data (except records we must keep for a refund or dispute that is still
        open). Email <Mail /> from the address on your account. We reply within 30 days.
      </p>

      <h2>7. Security</h2>
      <p>
        The site uses encrypted connections (HTTPS), passwords are hashed, sign-in tokens expire after
        an hour, and payment details are visible only to you and our admins. No system is perfectly secure, so please
        use a strong password you do not use elsewhere.
      </p>

      <h2>8. Children</h2>
      <p>
        MovieBuddy is not intended for children under 13. If you are under 18, please use it with a
        parent or guardian&apos;s permission.
      </p>

      <h2>9. Changes</h2>
      <p>
        If we change this policy we will update the date at the top. Significant changes will be
        shown on the site.
      </p>
    </LegalPage>
  );
}

/* -------------------------------------------------------------------- terms */
export function TermsAndConditions() {
  return (
    <LegalPage title="Terms & Conditions">
      <p className="legal__lead">
        These terms apply when you use MovieBuddy or make a booking. By creating an account or making
        a booking you agree to them. Please read them, along with our{' '}
        <Link to="/privacy">Privacy Policy</Link> and <Link to="/refunds">Refund Policy</Link>.
      </p>

      <h2>1. About MovieBuddy</h2>
      <WhoWeAre />
      <p className="legal__notice">
        MovieBuddy is independent. It is <strong>not affiliated with, endorsed by or operated by</strong>{' '}
        {CINEMA_BRANDS} or any other cinema. Cinema names are used only to identify where films are
        shown. Showtimes, prices and seat layouts on MovieBuddy are our own listings: seat layouts
        are approximations of each screen and may differ from the cinema&apos;s own.
      </p>

      <h2>2. Your account</h2>
      <ul>
        <li>Give accurate details and keep them up to date.</li>
        <li>Keep your password private. You are responsible for bookings made from your account.</li>
        <li>Tell us straight away at <Mail /> if you think someone else has used your account.</li>
      </ul>

      <h2>3. Bookings</h2>
      <ul>
        <li>Selecting seats creates a pending booking that holds them for 10 minutes.</li>
        <li>
          A booking is <strong>confirmed only after our team has checked that your payment
          arrived</strong>. Until then it is not confirmed and may be cancelled.
        </li>
        <li>
          Your booking is a record held by MovieBuddy. Before you travel, check your booking page; if
          you have any doubt about entry, contact us before the show.
        </li>
        <li>Prices are in Pakistani Rupees (Rs) and are shown before you pay.</li>
      </ul>

      <h2>4. Payments</h2>
      <ul>
        <li>
          You pay by sending money from your own mobile wallet to the MovieBuddy account shown on the
          payment page, then entering the number you paid from and the transaction ID.
        </li>
        <li>
          Entering false payment details, or another person&apos;s transaction, is not allowed. We
          will reject the booking and may close the account.
        </li>
        <li>We will never ask for your wallet PIN or OTP. Do not share them with anyone.</li>
      </ul>

      <h2>5. Cancellations and refunds</h2>
      <p>
        See the <Link to="/refunds">Refund Policy</Link>.
      </p>

      <h2>6. Acceptable use</h2>
      <p>
        Do not misuse the site: no attempts to break its security, overload it, copy it in bulk,
        hold seats you do not intend to buy, or use it for anything unlawful.
      </p>

      <h2>7. Content and copyright</h2>
      <p>
        The MovieBuddy name, logo, design and code belong to MovieBuddy. Film titles, posters and
        artwork belong to their studios and distributors, and cinema names belong to their owners.
        They are shown only to identify the films and venues listed. If you own content shown here
        and want it removed, email <Mail /> and we will act promptly.
      </p>

      <h2>8. Our responsibility to you</h2>
      <p>
        We work to keep MovieBuddy accurate and available, but we cannot promise it will always be
        error-free or online. If something goes wrong with a booking because of us, our
        responsibility is limited to refunding what you paid for that booking. Nothing in these terms
        removes rights you have under Pakistani consumer protection law.
      </p>

      <h2>9. Changes and ending your use</h2>
      <p>
        We may update these terms; the date at the top shows the latest version. You can stop using
        MovieBuddy and ask us to delete your account at any time.
      </p>

      <h2>10. Law and disputes</h2>
      <p>
        These terms are governed by the laws of Pakistan. Please contact us first so we can try to
        sort out any problem. If we cannot, disputes will be handled by the courts of Karachi.
      </p>
    </LegalPage>
  );
}

/* ------------------------------------------------------------------- cookies */
export function CookiePolicy() {
  return (
    <LegalPage title="Cookie Policy">
      <p className="legal__lead">
        MovieBuddy does not use cookies for tracking, analytics or advertising. It only stores a few
        small items in your browser that are needed for the site to work.
      </p>

      <h2>1. What we store on your device</h2>
      <div className="legal__table-wrap">
        <table className="legal__table">
          <thead>
            <tr><th scope="col">Item</th><th scope="col">Type</th><th scope="col">Why</th><th scope="col">How long</th></tr>
          </thead>
          <tbody>
            <tr>
              <td>Sign-in token</td><td>Browser storage (essential)</td>
              <td>Keeps you signed in so you can book and see your tickets.</td>
              <td>Until you sign out; it stops working after 1 hour.</td>
            </tr>
            <tr>
              <td>Chosen area</td><td>Browser storage (preference)</td>
              <td>Remembers the area you picked on the cinemas page. Only saved when you choose one.</td>
              <td>Until you clear it or your browser data.</td>
            </tr>
            <tr>
              <td>Seats picked before sign-in</td><td>Session storage (essential)</td>
              <td>Keeps your seat choice while you sign in.</td>
              <td>Removed after sign-in or when you close the tab.</td>
            </tr>
          </tbody>
        </table>
      </div>

      <h2>2. Do we need your consent?</h2>
      <p>
        No. Everything above is either strictly necessary for a service you asked for or a preference
        you set yourself, so no cookie banner is needed. If we ever add analytics or advertising
        cookies, we will ask for your consent first.
      </p>

      <h2>3. Third parties</h2>
      <p>
        Our fonts are hosted on MovieBuddy itself. Some film posters are loaded from the image hosts
        where they are published (such as Wikimedia); like any image request, those hosts receive
        your IP address and may set their own cookies under their own policies.
      </p>

      <h2>4. Your control</h2>
      <p>
        You can clear this storage at any time in your browser settings, or by signing out. The site
        will still work, but you will need to sign in again.
      </p>

      <h2>5. Contact</h2>
      <p>Questions? Email <Mail />.</p>
    </LegalPage>
  );
}

/* ------------------------------------------------------------------- refunds */
export function RefundPolicy() {
  return (
    <LegalPage title="Refund Policy">
      <p className="legal__lead">
        Payments on MovieBuddy are wallet transfers that our team checks by hand, so refunds are also
        sent back by hand. This page explains when you get your money back and how.
      </p>

      <h2>1. Before you pay</h2>
      <p>
        A pending booking you have not paid for can be cancelled from your bookings page at any time.
        If you do nothing, the seats are released automatically after 10 minutes. No money is taken.
      </p>

      <h2>2. You get a full refund if</h2>
      <ul>
        <li>The show is cancelled or moved, or we cannot provide the seats you booked.</li>
        <li>We reject your payment but the money did reach our wallet.</li>
        <li>You paid twice or more than the booking price (we return the extra).</li>
        <li>
          You ask us to cancel a confirmed booking at least <strong>3 hours before the show</strong>.
        </li>
      </ul>
      <p>
        Requests made less than 3 hours before the show, or after it starts, are not refunded unless
        the problem was caused by us.
      </p>

      <h2>3. How to ask for a refund</h2>
      <p>
        Email <Mail /> from the address on your account with your booking reference, the number you
        paid from and the transaction ID. Once your payment has been submitted you cannot cancel
        the booking yourself, so please contact us.
      </p>

      <h2>4. How you are paid back</h2>
      <p>
        We send the full amount you paid back to the same wallet number you paid from, normally
        within 7 working days of approving the refund. We do not deduct any fee. Your booking will
        then show as refunded.
      </p>

      <h2>5. Problems</h2>
      <p>
        If a refund has not arrived within 7 working days, email <Mail /> and we will look into it
        straight away. This policy does not affect your rights under Pakistani consumer protection
        law.
      </p>
    </LegalPage>
  );
}
