import { useLayoutEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import { NAV_LINKS } from './Navbar.jsx';
import { BUSINESS, CINEMA_BRANDS } from '../legal/business.js';
import './Footer.css';

/** Minimal footer: link columns, a giant wordmark and a slim meta row. */
export default function Footer() {
  const year = new Date().getFullYear();
  const markRef = useRef(null);

  // Size the giant wordmark so it spans the full width, edge to edge (minus the
  // page gutter), whatever the screen size. Re-fit on resize and once the
  // headline font has loaded (its width differs from the fallback font).
  useLayoutEffect(() => {
    const box = markRef.current;
    const text = box?.firstElementChild;
    if (!box || !text) return undefined;
    const fit = () => {
      const avail = box.clientWidth - parseFloat(getComputedStyle(box).paddingLeft) * 2;
      text.style.fontSize = '100px';
      const w = text.getBoundingClientRect().width;
      if (w > 0 && avail > 0) text.style.fontSize = `${(100 * avail) / w}px`;
    };
    fit();
    document.fonts?.ready.then(fit);
    const ro = new ResizeObserver(fit);
    ro.observe(box);
    return () => ro.disconnect();
  }, []);

  return (
    <footer className="footer">
      <div className="footer__inner container">
        <div className="footer__blurb">
          <p>Showtimes, seat maps and tickets for Karachi’s cinemas, in one place.</p>
          <address className="footer__business">
            {BUSINESS.name} is run by {BUSINESS.owners}, {BUSINESS.about}.<br />
            {BUSINESS.city} · <a href={`mailto:${BUSINESS.email}`}>{BUSINESS.email}</a>
          </address>
          <p className="footer__disclaimer">
            Independent site, not affiliated with {CINEMA_BRANDS}. Film titles and artwork belong to
            their owners.
          </p>
        </div>

        <nav aria-label="Footer" className="footer__col">
          <h2 className="footer__heading">Explore</h2>
          <ul className="footer__list">
            {NAV_LINKS.map((link) => (
              <li key={link.to}>
                <Link to={link.to}>{link.label}</Link>
              </li>
            ))}
          </ul>
        </nav>

        <nav aria-label="Legal" className="footer__col">
          <h2 className="footer__heading">Legal</h2>
          <ul className="footer__list">
            <li><Link to="/privacy">Privacy policy</Link></li>
            <li><Link to="/terms">Terms &amp; conditions</Link></li>
            <li><Link to="/cookies">Cookie policy</Link></li>
            <li><Link to="/refunds">Refund policy</Link></li>
          </ul>
        </nav>

        <div className="footer__col">
          <h2 className="footer__heading">Account</h2>
          <ul className="footer__list">
            <li><Link to="/bookings">My bookings</Link></li>
            <li><Link to="/login">Sign in</Link></li>
            <li><Link to="/login?mode=register">Create account</Link></li>
          </ul>
        </div>
      </div>

      <div className="footer__wordmark" ref={markRef} aria-hidden="true">
        <span className="footer__fit">
          Movie<span>Buddy</span>
        </span>
      </div>

      <div className="footer__meta container">
        <span>© {year} MovieBuddy</span>
        <span>Karachi, Pakistan</span>
        <button type="button" className="footer__top" onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}>
          Back to top ↑
        </button>
      </div>
    </footer>
  );
}
