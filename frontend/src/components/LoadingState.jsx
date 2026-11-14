import { useSyncExternalStore } from 'react';
import Button from './Button.jsx';
import { serverWaking } from '../api/client.js';
import './LoadingState.css';
import Icon from './Icon.jsx';

/** Centered spinner with a label, used while API data loads. While the server is
 *  waking up from sleep (free hosting), it explains the wait instead. */
export default function LoadingState({ label = 'Loading…' }) {
  const waking = useSyncExternalStore(serverWaking.subscribe, serverWaking.get);
  return (
    <div className="state" role="status" aria-live="polite">
      <span className="state__spinner" aria-hidden="true" />
      {waking ? (
        <>
          <p>Waking up the server…</p>
          <p className="state__hint">This can take up to a minute on the first visit. Thanks for waiting.</p>
        </>
      ) : (
        <p>{label}</p>
      )}
    </div>
  );
}

/** Error message with an optional "Try again" button. */
export function ErrorState({ error, onRetry, title = 'Something went wrong' }) {
  return (
    <div className="state state--error" role="alert">
      <Icon name="alert" className="state__icon" />
      <h2 className="state__title">{title}</h2>
      <p>{error?.message ?? String(error)}</p>
      {onRetry && (
        <Button variant="secondary" size="sm" onClick={onRetry}>
          Try again
        </Button>
      )}
    </div>
  );
}
