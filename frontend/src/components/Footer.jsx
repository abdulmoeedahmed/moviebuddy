import { useLayoutEffect, useRef } from 'react';
import { Link } from 'react-router-dom';
import { NAV_LINKS } from './Navbar.jsx';
import { CONTACT, whatsappLink } from '../config/site.js';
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
        <p className="footer__blurb">
          Showtimes, seat maps and tickets for Karachi’s cinemas, in one place.
        </p>

        <nav aria-label="Footer" className="footer__col">
          <h3 className="footer__heading">Explore</h3>
          <ul className="footer__list">
            {NAV_LINKS.map((link) => (
              <li key={link.to}>
                <Link to={link.to}>{link.label}</Link>
              </li>
            ))}
          </ul>
        </nav>

        <div className="footer__col">
          <h3 className="footer__heading">Account</h3>
          <ul className="footer__list">
            <li><Link to="/bookings">My bookings</Link></li>
            <li><Link to="/login">Sign in</Link></li>
            <li><Link to="/login?mode=register">Create account</Link></li>
          </ul>
        </div>

        <div className="footer__col">
          <h3 className="footer__heading">Help</h3>
          <ul className="footer__list">
            {CONTACT.whatsapp && <li><a href={whatsappLink(CONTACT.whatsapp)} target="_blank" rel="noreferrer">WhatsApp us</a></li>}
            {CONTACT.email && <li><a href={`mailto:${CONTACT.email}`}>E-mail us</a></li>}
            {CONTACT.instagram && <li><a href={`https://instagram.com/${CONTACT.instagram}`} target="_blank" rel="noreferrer">Instagram</a></li>}
            <li><Link to="/terms#refunds">Refunds</Link></li>
            <li><Link to="/privacy">Privacy Policy</Link></li>
            <li><Link to="/terms">Terms of Use</Link></li>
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
