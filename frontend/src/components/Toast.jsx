import { useEffect } from 'react';
import './Toast.css';

/**
 * Temporary notification shown at the bottom of the screen.
 * Auto-dismisses after `duration` ms by calling onClose.
 */
export default function Toast({ message, onClose, duration = 3000 }) {
  useEffect(() => {
    if (!message) return;
    const timer = setTimeout(onClose, duration);
    return () => clearTimeout(timer);
  }, [message, onClose, duration]);

  if (!message) return null;

  return (
    <div className="toast" role="status" aria-live="polite">
      {message}
    </div>
  );
}
