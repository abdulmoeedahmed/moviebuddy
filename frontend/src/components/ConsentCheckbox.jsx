import { useEffect, useId, useRef } from 'react';
import './ConsentCheckbox.css';

/**
 * A required "I agree" checkbox for forms. Native checkbox (works with the
 * keyboard: Tab to it, Space to tick), the whole label is clickable, and an
 * error is announced by screen readers through aria-describedby.
 * Links inside the label should open in a new tab so the form is not lost.
 */
export default function ConsentCheckbox({ checked, onChange, error, children }) {
  const id = useId();
  const errorId = `${id}-error`;
  const box = useRef(null);
  // When the form is submitted without agreeing, move focus to the box
  useEffect(() => {
    if (error) box.current?.focus();
  }, [error]);
  return (
    <div className={`consent ${error ? 'has-error' : ''}`}>
      <input
        ref={box}
        id={id}
        type="checkbox"
        className="consent__box"
        checked={checked}
        onChange={(e) => onChange(e.target.checked)}
        required
        aria-invalid={error ? true : undefined}
        aria-describedby={error ? errorId : undefined}
      />
      <label htmlFor={id} className="consent__label">
        {children}
      </label>
      {error && (
        <p id={errorId} className="consent__error" role="alert">
          {error}
        </p>
      )}
    </div>
  );
}

/** Link for use inside a consent label: opens in a new tab so the form keeps its values. */
export function PolicyLink({ to, children }) {
  return (
    <a href={to} target="_blank" rel="noopener noreferrer">
      {children}
      <span className="sr-only"> (opens in a new tab)</span>
    </a>
  );
}
