import { useState } from 'react';
import './PasswordInput.css';

/**
 * Password box with a Show/Hide button. Accepts the same props as <input>
 * (FormField passes id / aria-* through), so it drops into any form field.
 */
export default function PasswordInput(props) {
  const [visible, setVisible] = useState(false);

  return (
    <div className="password-input">
      <input {...props} type={visible ? 'text' : 'password'} />
      <button
        type="button"
        className="password-input__toggle"
        onClick={() => setVisible((v) => !v)}
        aria-label={visible ? 'Hide password' : 'Show password'}
        aria-pressed={visible}
        aria-controls={props.id}
      >
        {visible ? 'Hide' : 'Show'}
      </button>
    </div>
  );
}
