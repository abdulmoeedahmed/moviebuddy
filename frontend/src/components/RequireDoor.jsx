import RequireAuth from './RequireAuth.jsx';
import { ErrorState } from './LoadingState.jsx';
import { useAuth } from '../context/AuthContext.jsx';

/** Like RequireAuth, but for door staff and admins only. */
export default function RequireDoor({ children }) {
  return (
    <RequireAuth>
      <DoorOnly>{children}</DoorOnly>
    </RequireAuth>
  );
}

function DoorOnly({ children }) {
  const { user } = useAuth();
  if (user?.role !== 'admin' && user?.role !== 'staff') {
    return (
      <div className="container page-top">
        <ErrorState title="Cinema staff only" error={{ message: 'Your account cannot check tickets.' }} />
      </div>
    );
  }
  return children;
}
