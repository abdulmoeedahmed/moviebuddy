import { useEffect, useState } from 'react';
import { Link, NavLink, useLocation, useNavigate } from 'react-router-dom';
import Button from './Button.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import './Navbar.css';

// Navigation items. Hash links scroll to sections on the home page.
export const NAV_LINKS = [
  { label: 'Home', to: '/' },
  { label: 'Now Showing', to: '/#now-showing' },
  { label: 'Coming Soon', to: '/#coming-soon' },
  { label: 'Karachi Cinemas', to: '/cinemas' },
];

/**
 * Sticky top navigation bar.
 * - Turns solid after the user scrolls a little.
 * - Shows Sign In, or the user's name, My Bookings and Sign out.
 * - Collapses into a hamburger menu below 860px.
 */
export default function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  const { user, checking, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 20);
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  // Close the menu on navigation or Escape.
  useEffect(() => setMenuOpen(false), [location.pathname, location.hash]);
  useEffect(() => {
    if (!menuOpen) return;
    const onKey = (e) => e.key === 'Escape' && setMenuOpen(false);
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [menuOpen]);

  const signOut = () => {
    logout();
    navigate('/');
  };

  const loginTo = `/login?next=${encodeURIComponent(location.pathname + location.search)}`;
  const firstName = user?.full_name.split(' ')[0];

  return (
    <header className={`navbar ${scrolled || menuOpen ? 'is-solid' : ''}`}>
      <nav className="navbar__inner container" aria-label="Main">
        <Link to="/" className="navbar__logo" aria-label="MovieBuddy home">
          {/* small 35mm film reel, turning slowly (same reel as the home hero) */}
          <svg className="navbar__reel" viewBox="-20 -20 40 40" aria-hidden="true">
            <defs>
              <mask id="navbar-reel-holes">
                <rect x="-20" y="-20" width="40" height="40" fill="#fff" />
                {[0, 1, 2, 3, 4, 5].map((k) => (
                  <circle
                    key={k}
                    cx={(Math.cos((k * Math.PI) / 3 - Math.PI / 2) * 11.5).toFixed(2)}
                    cy={(Math.sin((k * Math.PI) / 3 - Math.PI / 2) * 11.5).toFixed(2)}
                    r="4.6"
                    fill="#000"
                  />
                ))}
                <circle r="2.2" fill="#000" />
              </mask>
            </defs>
            <circle r="19" fill="currentColor" mask="url(#navbar-reel-holes)" />
          </svg>
          MovieBuddy
        </Link>

        <ul id="nav-menu" className={`navbar__links ${menuOpen ? 'is-open' : ''}`}>
          {NAV_LINKS.map((link) => (
            <li key={link.to}>
              <Link to={link.to} className="navbar__link">
                {link.label}
              </Link>
            </li>
          ))}
          {user && (
            <li>
              <NavLink to="/bookings" className="navbar__link">
                My Bookings
              </NavLink>
            </li>
          )}
          {user?.role === 'admin' && (
            <li>
              <NavLink to="/admin" className="navbar__link">
                Admin
              </NavLink>
            </li>
          )}
          <li className="navbar__mobile-cta">
            {user ? (
              <Button variant="secondary" onClick={signOut}>
                Sign out ({firstName})
              </Button>
            ) : (
              <Button to={loginTo}>Sign In</Button>
            )}
          </li>
        </ul>

        <div className="navbar__actions">
          {checking ? null : user ? (
            <div className="navbar__user">
              <span className="navbar__avatar" aria-hidden="true">{firstName.charAt(0)}</span>
              <span className="navbar__name">{firstName}</span>
              <Button variant="ghost" size="sm" onClick={signOut}>
                Sign out
              </Button>
            </div>
          ) : (
            <Button size="sm" className="navbar__signin" to={loginTo}>
              Sign In
            </Button>
          )}
          <button
            type="button"
            className={`navbar__toggle ${menuOpen ? 'is-open' : ''}`}
            aria-label={menuOpen ? 'Close menu' : 'Open menu'}
            aria-expanded={menuOpen}
            aria-controls="nav-menu"
            onClick={() => setMenuOpen((open) => !open)}
          >
            <span />
            <span />
            <span />
          </button>
        </div>
      </nav>
    </header>
  );
}
