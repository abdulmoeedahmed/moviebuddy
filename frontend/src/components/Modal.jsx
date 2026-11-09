import { useEffect, useRef } from 'react';
import './Modal.css';

/**
 * Accessible dialog built on <dialog>: focus is trapped by the browser,
 * Escape and the ✕ button close it, the page behind can't be scrolled.
 */
export default function Modal({ open, title, onClose, children, footer, wide = false }) {
  const ref = useRef(null);

  useEffect(() => {
    const dialog = ref.current;
    if (!dialog) return;
    if (open && !dialog.open) dialog.showModal();
    if (!open && dialog.open) dialog.close();
  }, [open]);

  return (
    <dialog
      ref={ref}
      className={`modal ${wide ? 'modal--wide' : ''}`}
      onCancel={(e) => {
        e.preventDefault();
        onClose();
      }}
      aria-labelledby="modal-title"
    >
      {open && (
        <>
          <header className="modal__header">
            <h2 id="modal-title">{title}</h2>
            <button type="button" className="modal__close" onClick={onClose} aria-label="Close">
              ✕
            </button>
          </header>
          <div className="modal__body">{children}</div>
          {footer && <footer className="modal__footer">{footer}</footer>}
        </>
      )}
    </dialog>
  );
}
