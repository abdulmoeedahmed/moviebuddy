import { Link } from 'react-router-dom';
import './Button.css';

/**
 * Reusable button.
 * - variant: 'primary' | 'secondary' | 'ghost'
 * - size:    'sm' | 'md' | 'lg'
 * - to:      if given, renders a router <Link> (in-app navigation)
 * - href:    if given, renders a plain <a> (external links)
 */
export default function Button({
  children,
  variant = 'primary',
  size = 'md',
  to,
  href,
  icon,
  className = '',
  ...rest
}) {
  const classes = `btn btn--${variant} btn--${size} ${className}`.trim();

  const content = (
    <>
      {icon && <span className="btn__icon" aria-hidden="true">{icon}</span>}
      <span>{children}</span>
    </>
  );

  if (to) {
    return (
      <Link to={to} className={classes} {...rest}>
        {content}
      </Link>
    );
  }

  if (href) {
    return (
      <a href={href} className={classes} {...rest}>
        {content}
      </a>
    );
  }

  return (
    <button type="button" className={classes} {...rest}>
      {content}
    </button>
  );
}
