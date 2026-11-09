import RequireAuth from './RequireAuth.jsx';
import { ErrorState } from './LoadingState.jsx';
import { useAuth } from '../context/AuthContext.jsx';

/** Like RequireAuth, but also requires the 'admin' role. */
export default function RequireAdmin({ children }) {
  return (
    <RequireAuth>
      <AdminOnly>{children}</AdminOnly>
    </RequireAuth>
  );
}

function AdminOnly({ children }) {
  const { user } = useAuth();
  if (user?.role !== 'admin') {
    return (
      <div className="container page-top">
        <ErrorState title="Admins only" error={{ message: 'Your account does not have access to the admin dashboard.' }} />
      </div>
    );
  }
  return children;
}
