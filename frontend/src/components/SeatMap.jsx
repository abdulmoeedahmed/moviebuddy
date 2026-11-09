import { formatMoney } from '../utils/format.js';
import './SeatMap.css';

/**
 * Interactive seat map for one show (data from GET /shows/{id}/seats).
 * Controlled: `selected` is a Set of seat ids; `onToggle(seat)` is called on click.
 */
export default function SeatMap({ rows, selected, onToggle, maxReached }) {
  return (
    <div className="seat-map">
      <div className="seat-map__screen" aria-hidden="true">Screen</div>

      <div className="seat-map__scroller">
        <div className="seat-map__grid" role="group" aria-label="Seats">
          {rows.map((row) => (
            <div key={row.row_label} className="seat-map__row">
              <span className="seat-map__label" aria-hidden="true">{row.row_label}</span>
              {row.seats.map((seat) => {
                const isSelected = selected.has(seat.id);
                const disabled = seat.status !== 'available' || (maxReached && !isSelected);
                return (
                  <button
                    key={seat.id}
                    type="button"
                    className={`seat seat--${seat.seat_type} seat--${seat.status} ${isSelected ? 'is-selected' : ''}`}
                    disabled={disabled}
                    aria-pressed={isSelected}
                    aria-label={`${seat.label}, ${seat.seat_type}, ${formatMoney(seat.price)}, ${
                      isSelected ? 'selected' : seat.status
                    }`}
                    title={`${seat.label} · ${seat.seat_type} · ${formatMoney(seat.price)}`}
                    onClick={() => onToggle(seat)}
                  >
                    {seat.seat_number}
                  </button>
                );
              })}
              <span className="seat-map__label" aria-hidden="true">{row.row_label}</span>
            </div>
          ))}
        </div>
      </div>

      <ul className="seat-map__legend">
        <li><span className="seat seat--standard" /> Available</li>
        <li><span className="seat seat--premium" /> Premium</li>
        <li><span className="seat seat--recliner" /> Recliner</li>
        <li><span className="seat seat--wheelchair" /> Wheelchair</li>
        <li><span className="seat is-selected" /> Selected</li>
        <li><span className="seat seat--taken" /> Taken</li>
      </ul>
    </div>
  );
}
