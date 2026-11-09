import useApi from '../hooks/useApi.js';
import { cinemasApi } from '../api/moviebuddy.js';

/** Row of Karachi area chips (GET /cinemas/areas), plus "All Karachi". */
export default function AreaPicker({ value, onChange }) {
  const { data: areas } = useApi(() => cinemasApi.areas(), []);
  if (!areas || areas.length < 2) return null;

  return (
    <div className="genre-filter" role="group" aria-label="Choose an area of Karachi">
      {['', ...areas].map((a) => (
        <button
          key={a || 'all'}
          type="button"
          className={`genre-chip ${value === a ? 'is-active' : ''}`}
          aria-pressed={value === a}
          onClick={() => onChange(a)}
        >
          {a || 'All Karachi'}
        </button>
      ))}
    </div>
  );
}
