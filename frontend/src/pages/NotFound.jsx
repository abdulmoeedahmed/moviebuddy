import Button from '../components/Button.jsx';
import Icon from '../components/Icon.jsx';

/** Shown for any URL that doesn't match a route. */
export default function NotFound() {
  return (
    <div className="container page-top" style={{ textAlign: 'center', padding: '120px 16px 40px' }}>
      <p style={{ color: 'var(--accent)', marginBottom: 12 }}><Icon name="film" size={52} /></p>
      <h1 style={{ fontSize: '1.6rem', fontWeight: 600 }}>This page isn’t showing</h1>
      <p style={{ color: 'var(--muted)', margin: '8px 0 20px' }}>The link may be broken or the page may have moved.</p>
      <Button to="/">Back to movies</Button>
    </div>
  );
}
