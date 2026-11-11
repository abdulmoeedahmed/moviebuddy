import { useEffect } from 'react';
import './Toast.css';
import Icon from './Icon.jsx';

/**
 * Temporary notification shown at the bottom of the screen.
 * Auto-dismisses after `duration` ms by calling onClose.
 */
export default function Toast({ message, onClose, duration = 3000 }) {
  // message: plain text, or { icon, text } to show a line icon beside it
  useEffect(() => {
    if (!message) return;
    const timer = setTimeout(onClose, duration);
    return () => clearTimeout(timer);
  }, [message, onClose, duration]);

  if (!message) return null;

  const text = typeof message === 'string' ? message : message.text;
  const icon = typeof message === 'string' ? null : message.icon;
  return (
    <div className="toast" role="status" aria-live="polite">
      {icon && <Icon name={icon} className="toast__icon" />}
      <span>{text}</span>
    </div>
  );
}
