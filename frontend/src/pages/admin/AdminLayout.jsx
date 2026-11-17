import { useCallback, useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import Toast from '../../components/Toast.jsx';
import './Admin.css';
import Icon from '../../components/Icon.jsx';

const SECTIONS = [
  { to: '/admin', label: 'Overview', icon: 'chart', end: true },
  { to: '/admin/movies', label: 'Movies', icon: 'film' },
  { to: '/admin/cinemas', label: 'Cinemas & Halls', icon: 'building' },
  { to: '/admin/shows', label: 'Shows', icon: 'clock' },
  { to: '/admin/bookings', label: 'Bookings', icon: 'ticket' },
  { to: '/admin/payments', label: 'Payments', icon: 'phone' },
  { to: '/admin/tickets', label: 'Check tickets', icon: 'ticket' },
  { to: '/admin/staff', label: 'Door staff', icon: 'user' },
];

/**
 * Shell for every admin page: section navigation + a shared toast.
 * Child pages get `notify(message)` through the router's outlet context.
 */
export default function AdminLayout() {
  const [toast, setToast] = useState('');
  const notify = useCallback((message) => setToast(message), []);
  const closeToast = useCallback(() => setToast(''), []);

  return (
    <div className="admin container page-top">
      <aside className="admin__nav" aria-label="Admin sections">
        <p className="admin__nav-title">Admin</p>
        <nav>
          {SECTIONS.map((s) => (
            <NavLink key={s.to} to={s.to} end={s.end} className="admin__nav-link">
              <Icon name={s.icon} className="admin__nav-icon" /> {s.label}
            </NavLink>
          ))}
        </nav>
      </aside>
      <section className="admin__main">
        <Outlet context={{ notify }} />
      </section>
      <Toast message={toast} onClose={closeToast} duration={4000} />
    </div>
  );
}
