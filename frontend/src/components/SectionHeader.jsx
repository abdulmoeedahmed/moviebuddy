import Reveal from './Reveal.jsx';
import './SectionHeader.css';

/**
 * Editorial section heading: a hairline, a large index number on the left and a
 * large uppercase title on the right (e.g. "05 ... NOW SHOWING").
 * `action` is an optional element shown under the subtitle.
 */
export default function SectionHeader({ index, title, subtitle, action, id }) {
  return (
    <Reveal as="header" className="section-header">
      {index != null && (
        <span className="section-header__index" aria-hidden="true">
          {String(index).padStart(2, '0')}
        </span>
      )}
      <div className="section-header__main">
        <h2 className="section-header__title" id={id}>
          {title}
        </h2>
        {subtitle && <p className="section-header__subtitle">{subtitle}</p>}
        {action && <div className="section-header__action">{action}</div>}
      </div>
    </Reveal>
  );
}
