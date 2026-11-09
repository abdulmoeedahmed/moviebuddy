// Small formatting helpers shared across components.

/** 166 -> "2h 46m"; null (not announced yet) -> "Runtime TBA" */
export function formatDuration(minutes) {
  if (minutes == null) return 'Runtime TBA';
  const h = Math.floor(minutes / 60);
  const m = minutes % 60;
  if (!h) return `${m}m`;
  return m ? `${h}h ${m}m` : `${h}h`;
}

/** "2026-12-18" -> "18 Dec 2026" */
export function formatDate(isoDate) {
  return new Date(`${isoDate}T00:00:00`).toLocaleDateString('en-GB', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  });
}

// Showtimes are always displayed in the cinemas' local time, whatever time zone
// the viewer's device is set to (the API sends UTC).
export const CINEMA_TIME_ZONE = import.meta.env.VITE_CINEMA_TIMEZONE || 'Asia/Karachi';

/** ISO timestamp -> "7:30 pm" (cinema time) */
export function formatTime(iso) {
  return new Date(iso).toLocaleTimeString('en-GB', {
    hour: 'numeric', minute: '2-digit', hour12: true, timeZone: CINEMA_TIME_ZONE,
  });
}

/** ISO timestamp -> "Mon, 9 Nov" (cinema time) */
export function formatDay(iso) {
  return new Date(iso).toLocaleDateString('en-GB', {
    weekday: 'short', day: 'numeric', month: 'short', timeZone: CINEMA_TIME_ZONE,
  });
}

/** ISO timestamp -> "Mon, 9 Nov · 7:30 pm" */
export function formatDateTime(iso) {
  return `${formatDay(iso)} · ${formatTime(iso)}`;
}

/** ISO timestamp -> cinema-local "YYYY-MM-DD" (for grouping showtimes by day) */
export function dayKey(iso) {
  return new Date(iso).toLocaleDateString('en-CA', { timeZone: CINEMA_TIME_ZONE }); // en-CA = YYYY-MM-DD
}

/** Offset in ms of CINEMA_TIME_ZONE from UTC at a given instant. */
function zoneOffsetMs(date) {
  const parts = Object.fromEntries(
    new Intl.DateTimeFormat('en-US', {
      timeZone: CINEMA_TIME_ZONE, hourCycle: 'h23',
      year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', second: '2-digit',
    }).formatToParts(date).map((p) => [p.type, p.value])
  );
  const asUtc = Date.UTC(parts.year, parts.month - 1, parts.day, parts.hour, parts.minute, parts.second);
  return asUtc - date.getTime();
}

/** "2026-11-20T19:30" typed as cinema time -> UTC ISO string for the API */
export function cinemaLocalToIso(localValue) {
  const [d, t] = localValue.split('T');
  const [y, m, day] = d.split('-').map(Number);
  const [h, min] = t.split(':').map(Number);
  const guess = Date.UTC(y, m - 1, day, h, min);
  return new Date(guess - zoneOffsetMs(new Date(guess))).toISOString();
}

/** UTC ISO string -> "2026-11-20T19:30" in cinema time (for <input type="datetime-local">) */
export function isoToCinemaLocal(iso) {
  const date = new Date(iso);
  return new Date(date.getTime() + zoneOffsetMs(date)).toISOString().slice(0, 16);
}

/** ["J10", "J9", "A2"] -> "A2, J9, J10" (row, then seat number) */
export function seatList(seats) {
  return seats
    .map((s) => (typeof s === 'string' ? s : s.label))
    .sort((a, b) => {
      const [, ra, na] = a.match(/^([A-Z]+)(\d+)$/) ?? [, a, 0];
      const [, rb, nb] = b.match(/^([A-Z]+)(\d+)$/) ?? [, b, 0];
      return ra.length - rb.length || ra.localeCompare(rb) || Number(na) - Number(nb);
    })
    .join(', ');
}

const HALL_FORMATS = { '3d': '3D', imax: 'IMAX', vip: 'Recliners' };

/** { name: 'The Platinum', hall_type: 'vip' } -> "The Platinum · Recliners"; standard halls show just the name */
export function hallLabel(hall) {
  const format = HALL_FORMATS[hall.hall_type];
  return format ? `${hall.name} · ${format}` : hall.name;
}

/** 1250 -> "Rs 1,250" */
export function formatMoney(amount) {
  return `Rs ${Number(amount).toLocaleString('en-PK', { maximumFractionDigits: 2 })}`;
}
