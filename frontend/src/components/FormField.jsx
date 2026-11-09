import { cloneElement, useId } from 'react';
import './FormField.css';

/**
 * Label + input + error/hint, wired up for screen readers.
 * Pass exactly one input/select/textarea as the child.
 */
export default function FormField({ label, error, hint, children, className = '' }) {
  const id = useId();
  const messageId = `${id}-msg`;
  return (
    <div className={`field ${error ? 'has-error' : ''} ${className}`}>
      <label htmlFor={id}>{label}</label>
      {cloneElement(children, {
        id,
        'aria-invalid': Boolean(error),
        'aria-describedby': error || hint ? messageId : undefined,
      })}
      {error ? (
        <span className="field__error" id={messageId}>{capitalize(error)}</span>
      ) : (
        hint && <span className="field__hint" id={messageId}>{hint}</span>
      )}
    </div>
  );
}

const capitalize = (s) => String(s).charAt(0).toUpperCase() + String(s).slice(1);
