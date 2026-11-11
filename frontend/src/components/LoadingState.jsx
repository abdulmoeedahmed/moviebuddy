import Button from './Button.jsx';
import './LoadingState.css';
import Icon from './Icon.jsx';

/** Centered spinner with a label, used while API data loads. */
export default function LoadingState({ label = 'Loading…' }) {
  return (
    <div className="state" role="status" aria-live="polite">
      <span className="state__spinner" aria-hidden="true" />
      <p>{label}</p>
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
