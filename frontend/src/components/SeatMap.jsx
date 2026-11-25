import { useEffect, useRef } from 'react';
import { formatMoney } from '../utils/format.js';
import './SeatMap.css';

const LEGEND = [
  { type: 'standard', label: 'Available' },
  { type: 'premium', label: 'Premium' },
  { type: 'recliner', label: 'Recliner' },
  { type: 'gallery', label: 'Gallery' },
  { type: 'wheelchair', label: 'Wheelchair' },
];

/**
 * Interactive seat map for one show (data from GET /shows/{id}/seats).
 * Each seat sits in its own grid column (`seat.col`), so aisles and centred
 * front rows appear exactly as in the real screen; `colCount` is the width.
 * Controlled: `selected` is a Set of seat ids; `onToggle(seat)` is called on click.
 */
export default function SeatMap({ rows, colCount, selected, onToggle, maxReached }) {
  const seats = rows.flatMap((r) => r.seats);
  const width = colCount || Math.max(0, ...seats.map((s) => s.col ?? s.seat_number));
  const types = new Set(seats.map((s) => s.seat_type));
  const allRecliners = seats.length > 0 && seats.every((s) => s.seat_type === 'recliner');
  // label | seat columns | label
  const gridColumns = `var(--label) repeat(${width}, var(--seat)) var(--label)`;

  // Wide halls on a phone: start scrolled to the middle of the screen
  const scroller = useRef(null);
  useEffect(() => {
    const el = scroller.current;
    if (el && el.scrollWidth > el.clientWidth) el.scrollLeft = (el.scrollWidth - el.clientWidth) / 2;
  }, [width]);

  return (
    <div className={`seat-map ${allRecliners ? 'seat-map--lux' : ''}`}>
      <div className="seat-map__scroller" ref={scroller}>
        <div className="seat-map__stage">
          <div className="seat-map__screen" aria-hidden="true">Screen</div>

          <div className="seat-map__grid" role="group" aria-label="Seats">
            {rows.map((row) => (
              <div key={row.row_label} className="seat-map__row" style={{ gridTemplateColumns: gridColumns }}>
                <span className="seat-map__label" aria-hidden="true" style={{ gridColumn: 1 }}>{row.row_label}</span>
                {row.seats.map((seat) => {
                  const isSelected = selected.has(seat.id);
                  const disabled = seat.status !== 'available' || (maxReached && !isSelected);
                  return (
                    <button
                      key={seat.id}
                      type="button"
                      style={{ gridColumn: (seat.col ?? seat.seat_number) + 1 }}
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
                <span className="seat-map__label" aria-hidden="true" style={{ gridColumn: width + 2 }}>
                  {row.row_label}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      <ul className="seat-map__legend">
        {LEGEND.filter((l) => types.has(l.type)).map((l) => (
          <li key={l.type}><span className={`seat seat--${l.type}`} /> {l.label}</li>
        ))}
        <li><span className="seat is-selected" /> Selected</li>
        <li><span className="seat seat--taken" /> Taken</li>
        {seats.some((s) => s.status === 'unavailable') && (
          <li><span className="seat seat--unavailable" /> Not sold online (e.g. VIP boxes)</li>
        )}
      </ul>
    </div>
  );
}
