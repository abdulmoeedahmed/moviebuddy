import { useEffect } from 'react';
import { BrowserRouter, Navigate, Route, Routes, useLocation } from 'react-router-dom';
import Navbar from './components/Navbar.jsx';
import Footer from './components/Footer.jsx';
import RequireAuth from './components/RequireAuth.jsx';
import BasketBar from './components/BasketBar.jsx';
import { AuthProvider, useAuth } from './context/AuthContext.jsx';
import { OPEN_BEFORE_LAUNCH, PRELAUNCH, hasPreview, rememberPreview } from './config/site.js';
import Home from './pages/Home.jsx';
import MovieDetails from './pages/MovieDetails.jsx';
import Cinemas from './pages/Cinemas.jsx';
import CinemaDetails from './pages/CinemaDetails.jsx';
import SeatSelection from './pages/SeatSelection.jsx';
import BookingDetails from './pages/BookingDetails.jsx';
import MyBookings from './pages/MyBookings.jsx';
import Login from './pages/Login.jsx';
import ForgotPassword from './pages/ForgotPassword.jsx';
import ResetPassword from './pages/ResetPassword.jsx';
import NotFound from './pages/NotFound.jsx';
import Waitlist from './pages/Waitlist.jsx';
import { Privacy, Terms } from './pages/Legal.jsx';
import RequireAdmin from './components/RequireAdmin.jsx';
import AdminLayout from './pages/admin/AdminLayout.jsx';
import AdminOverview from './pages/admin/AdminOverview.jsx';
import AdminMovies from './pages/admin/AdminMovies.jsx';
import AdminCinemas from './pages/admin/AdminCinemas.jsx';
import AdminShows from './pages/admin/AdminShows.jsx';
import AdminBookings from './pages/admin/AdminBookings.jsx';
import AdminPayments from './pages/admin/AdminPayments.jsx';
import AdminWaitlist from './pages/admin/AdminWaitlist.jsx';
import AdminAdvance from './pages/admin/AdminAdvance.jsx';
import AdminListings from './pages/admin/AdminListings.jsx';

/**
 * App shell: router + auth provider + the layout every page shares.
 *
 *   /                    Home (movies from the API, search, genres)
 *   /movies/:slug        Movie details + showtimes (filter by city)
 *   /cinemas             Cinema selection (by city)
 *   /cinemas/:cinemaId   One cinema's showtimes
 *   /shows/:showId       Seat selection
 *   /bookings            My bookings            (sign-in required)
 *   /bookings/:ref       Payment / e-ticket     (sign-in required)
 *   /login               Sign in / create account
 *   /waitlist            Join the waitlist      (no navbar/footer: the page Instagram links to)
 *   /admin/*             Admin dashboard        (admin role required)
 */
export default function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <ScrollManager />
        <div className="app">
          <Chrome><Navbar /></Chrome>
          <main id="main">
            <Gate>
            <Routes>
              <Route path="/" element={<Home />} />
              <Route path="/movies/:slug" element={<MovieDetails />} />
              <Route path="/cinemas" element={<Cinemas />} />
              <Route path="/cinemas/:cinemaId" element={<CinemaDetails />} />
              <Route path="/shows/:showId" element={<SeatSelection />} />
              <Route path="/bookings" element={<RequireAuth><MyBookings /></RequireAuth>} />
              <Route path="/bookings/:ref" element={<RequireAuth><BookingDetails /></RequireAuth>} />
              <Route path="/login" element={<Login />} />
              <Route path="/waitlist" element={<Waitlist />} />
              <Route path="/privacy" element={<Privacy />} />
              <Route path="/terms" element={<Terms />} />
              <Route path="/forgot-password" element={<ForgotPassword />} />
              <Route path="/reset-password" element={<ResetPassword />} />
              <Route path="/admin" element={<RequireAdmin><AdminLayout /></RequireAdmin>}>
                <Route index element={<AdminOverview />} />
                <Route path="movies" element={<AdminMovies />} />
                <Route path="cinemas" element={<AdminCinemas />} />
                <Route path="shows" element={<AdminShows />} />
                <Route path="advance" element={<AdminAdvance />} />
                <Route path="listings" element={<AdminListings />} />
                <Route path="bookings" element={<AdminBookings />} />
                <Route path="payments" element={<AdminPayments />} />
                <Route path="waitlist" element={<AdminWaitlist />} />
              </Route>
              <Route path="*" element={<NotFound />} />
            </Routes>
            </Gate>
          </main>
          <Chrome><Footer /><BasketBar /></Chrome>
        </div>
      </AuthProvider>
    </BrowserRouter>
  );
}

/**
 * Scrolls to the top on page changes, or to #section links
 * (retrying briefly while the page's data is still loading).
 */
// Main address shown on Google (the same site is also served from Render).
const CANONICAL_ORIGIN = 'https://moviebuddypk.vercel.app';

function ScrollManager() {
  const { pathname, hash } = useLocation();

  // Tell search engines the main address of the page being shown
  useEffect(() => {
    const link = document.querySelector('link[rel="canonical"]');
    if (link) link.href = CANONICAL_ORIGIN + pathname;
  }, [pathname]);

  useEffect(() => {
    if (!hash) {
      window.scrollTo(0, 0);
      return undefined;
    }
    let tries = 0;
    const timer = setInterval(() => {
      const el = document.getElementById(hash.slice(1));
      if (el || ++tries > 30) {
        clearInterval(timer);
        el?.scrollIntoView({ behavior: 'smooth' });
      }
    }, 100);
    return () => clearInterval(timer);
  }, [pathname, hash]);

  return null;
}

/** Before launch: is this visitor shut out of the full site? (Admins and team previews aren't.) */
function useLockedOut() {
  const { user, checking } = useAuth();
  const { search } = useLocation();
  rememberPreview(search);
  if (!PRELAUNCH || hasPreview()) return { locked: false, checking: false };
  return { locked: user?.role !== 'admin', checking };
}

/** Before launch, sends visitors from every page except the open ones to /waitlist. */
function Gate({ children }) {
  const { pathname, search } = useLocation();
  const { locked, checking } = useLockedOut();
  if (!locked) return children;
  if (checking) return null;                      // wait to see if it's an admin signing in
  if (OPEN_BEFORE_LAUNCH.includes(pathname)) return children;
  const ref = new URLSearchParams(search).get('ref');
  return <Navigate to={ref ? `/waitlist?ref=${encodeURIComponent(ref)}` : '/waitlist'} replace />;
}

/** The navbar, footer and basket bar: hidden on the waitlist, and on every page before launch. */
const STANDALONE = new Set(['/waitlist']);
function Chrome({ children }) {
  const { pathname } = useLocation();
  const { locked } = useLockedOut();
  return locked || STANDALONE.has(pathname) ? null : children;
}
