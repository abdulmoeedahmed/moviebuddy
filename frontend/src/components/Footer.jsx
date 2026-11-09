import { Link } from 'react-router-dom';
import { NAV_LINKS } from './Navbar.jsx';
import './Footer.css';

/** Minimal footer: link columns, a giant wordmark and a slim meta row. */
export default function Footer() {
  const year = new Date().getFullYear();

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
      </div>

      <div className="footer__wordmark container" aria-hidden="true">
        Movie<span>Buddy</span>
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
