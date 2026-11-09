import { Link } from 'react-router-dom';
import { NAV_LINKS } from './Navbar.jsx';
import './Footer.css';

/** Site footer with brand blurb, quick links and copyright. */
export default function Footer() {
  const year = new Date().getFullYear();

  return (
    <footer className="footer">
      <div className="footer__inner container">
        <div className="footer__brand">
          <p className="footer__logo">
            Movie<strong>Buddy</strong>
          </p>
          <p className="footer__blurb">
            Browse what’s playing, pick your seats and book cinema tickets in seconds.
          </p>
        </div>

        <nav aria-label="Footer">
          <h3 className="footer__heading">Explore</h3>
          <ul className="footer__list">
            {NAV_LINKS.map((link) => (
              <li key={link.to}>
                <Link to={link.to}>{link.label}</Link>
              </li>
            ))}
            <li>
              <Link to="/#features">Why MovieBuddy</Link>
            </li>
          </ul>
        </nav>

        <div>
          <h3 className="footer__heading">Account</h3>
          <ul className="footer__list">
            <li>
              <Link to="/bookings">My Bookings</Link>
            </li>
            <li>
              <Link to="/login">Sign in</Link>
            </li>
            <li>
              <Link to="/login?mode=register">Create account</Link>
            </li>
          </ul>
        </div>
      </div>

      <p className="footer__copy container">© {year} MovieBuddy. All rights reserved.</p>
    </footer>
  );
}
