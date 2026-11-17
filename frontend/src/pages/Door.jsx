import AdminTickets from './admin/AdminTickets.jsx';
import './admin/Admin.css';

/** /door: the only page a door-staff account needs. */
export default function Door() {
  return (
    <section className="container page-top door-page">
      <AdminTickets />
    </section>
  );
}
