import { useCallback, useEffect, useRef, useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import Toast from '../../components/Toast.jsx';
import { adminApi } from '../../api/admin.js';
import './Admin.css';
import Icon from '../../components/Icon.jsx';

const SECTIONS = [
  { to: '/admin', label: 'Overview', icon: 'chart', end: true },
  { to: '/admin/movies', label: 'Movies', icon: 'film' },
  { to: '/admin/cinemas', label: 'Cinemas & Halls', icon: 'building' },
  { to: '/admin/shows', label: 'Shows', icon: 'clock' },
  { to: '/admin/advance', label: 'Advance booking', icon: 'calendar' },
  { to: '/admin/listings', label: 'Cinema listings', icon: 'refresh' },
  { to: '/admin/bookings', label: 'Bookings', icon: 'ticket', badge: true },
  { to: '/admin/payments', label: 'Payments', icon: 'phone' },
  { to: '/admin/waitlist', label: 'Waitlist', icon: 'star' },
];

// How often to look for new customer payments while the admin page is open
const PAYMENT_CHECK_MS = 10000;

/**
 * Shell for every admin page: section navigation + a shared toast.
 * Child pages get `notify(message)` and `paymentsVersion` through the router's
 * outlet context. Every few seconds it counts the payments waiting to be
 * checked: the count shows as a badge on "Bookings", a new payment pops up a
 * message, and `paymentsVersion` changes so the bookings list refreshes itself.
 */
export default function AdminLayout() {
  const [toast, setToast] = useState('');
  const notify = useCallback((message) => setToast(message), []);
  const closeToast = useCallback(() => setToast(''), []);

  const [waiting, setWaiting] = useState(null); // payments to check, null until first look
  const [paymentsVersion, setPaymentsVersion] = useState(0);
  const last = useRef(null);

  useEffect(() => {
    let busy = false;
    const look = async () => {
      if (busy || document.hidden) return;
      busy = true;
      try {
        const { total } = await adminApi.listBookings({ payment: 'submitted', page_size: 1 });
        if (last.current !== null && total !== last.current) {
          setPaymentsVersion((v) => v + 1);
          if (total > last.current) {
            const n = total - last.current;
            setToast({ icon: 'bell', text: n === 1 ? 'New payment to check' : `${n} new payments to check` });
          }
        }
        last.current = total;
        setWaiting(total);
      } catch {
        /* try again next time */
      } finally {
        busy = false;
      }
    };
    look();
    const t = setInterval(look, PAYMENT_CHECK_MS);
    const onVisible = () => !document.hidden && look();
    document.addEventListener('visibilitychange', onVisible);
    window.addEventListener('focus', onVisible);
    return () => {
      clearInterval(t);
      document.removeEventListener('visibilitychange', onVisible);
      window.removeEventListener('focus', onVisible);
    };
  }, []);

  return (
    <div className="admin container page-top">
      <aside className="admin__nav" aria-label="Admin sections">
        <p className="admin__nav-title">Admin</p>
        <nav>
          {SECTIONS.map((s) => (
            <NavLink key={s.to} to={s.to} end={s.end} className="admin__nav-link">
              <Icon name={s.icon} className="admin__nav-icon" /> {s.label}
              {s.badge && waiting > 0 && (
                <span className="admin__badge" aria-label={`${waiting} payments to check`}>{waiting}</span>
              )}
            </NavLink>
          ))}
        </nav>
      </aside>
      <section className="admin__main">
        <Outlet context={{ notify, paymentsVersion }} />
      </section>
      <Toast message={toast} onClose={closeToast} duration={4000} />
    </div>
  );
}
