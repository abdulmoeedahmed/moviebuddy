import { useCallback, useState } from 'react';
import { NavLink, Outlet } from 'react-router-dom';
import Toast from '../../components/Toast.jsx';
import './Admin.css';

const SECTIONS = [
  { to: '/admin', label: 'Overview', icon: '📊', end: true },
  { to: '/admin/movies', label: 'Movies', icon: '🎬' },
  { to: '/admin/cinemas', label: 'Cinemas & Halls', icon: '🏛' },
  { to: '/admin/shows', label: 'Shows', icon: '🕒' },
  { to: '/admin/bookings', label: 'Bookings', icon: '🎟' },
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
              <span aria-hidden="true">{s.icon}</span> {s.label}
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
