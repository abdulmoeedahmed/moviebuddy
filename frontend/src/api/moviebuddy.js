// One function per backend endpoint, plus mappers that turn API objects into
// the shape the UI components use (camelCase, poster colours, etc.).
import { api } from './client.js';
import { BUILT_IN_LOGOS, BUILT_IN_POSTERS } from './posters.js';

/**
 * Stable colours for a movie without a poster image, kept inside the site's
 * orange-and-grey palette: an orange tone (hue 12-30) and a near-black grey,
 * varied per movie so neighbouring posters don't look identical.
 */
export function posterColors(seed = '') {
  let hash = 0;
  for (const ch of seed) hash = (hash * 31 + ch.charCodeAt(0)) >>> 0;
  const hue = 12 + (hash % 19);                 // 12-30: red-orange to amber
  const light = 44 + ((hash >> 5) % 14);        // 44-57%
  const grey = 9 + ((hash >> 9) % 8);           // 9-16%
  return [`hsl(${hue} 92% ${light}%)`, `hsl(225 6% ${grey}%)`];
}

/** API movie (or the short movie object inside a show) -> UI movie */
export function toMovie(m) {
  return {
    id: m.slug,
    slug: m.slug,
    title: m.title,
    tagline: m.tagline ?? null,
    synopsis: m.synopsis ?? null,
    genres: m.genres ?? [],
    duration: m.duration_minutes,
    rating: m.rating ?? null,
    certificate: m.certificate,
    language: m.language ?? 'English',
    releaseDate: m.release_date ?? null,
    status: m.status ?? 'now_showing',
    advanceCinemas: m.advance_cinemas ?? [],   // coming soon, but already bookable here
    director: m.director ?? null,
    cast: m.cast_members ?? [],
    poster: m.poster_url || BUILT_IN_POSTERS[m.slug] || null,
    logo: BUILT_IN_LOGOS[m.slug] ?? null,
    trailer: m.trailer_url ?? null,
    colors: posterColors(m.slug),
  };
}

function toShow(s) {
  return { ...s, movie: toMovie(s.movie) };
}

function toBooking(b) {
  return { ...b, show: toShow(b.show) };
}

// ---------------------------------------------------------------- auth --
export const authApi = {
  login: (email, password) => api('/auth/login', { method: 'POST', body: { email, password } }),
  register: (data) => api('/auth/register', { method: 'POST', body: data }),
  me: () => api('/auth/me'),
  forgotPassword: (email) => api('/auth/forgot-password', { method: 'POST', body: { email } }),
  resetPassword: (token, newPassword) =>
    api('/auth/reset-password', { method: 'POST', body: { token, new_password: newPassword } }),
};

// -------------------------------------------------------------- movies --
export const moviesApi = {
  list: async (query) => {
    const page = await api('/movies', { query });
    return { ...page, items: page.items.map(toMovie) };
  },
  get: async (slug) => toMovie(await api(`/movies/${encodeURIComponent(slug)}`)),
  genres: () => api('/movies/genres'),
  suggest: (q, limit = 6, signal) => api('/movies/suggest', { query: { q, limit }, signal }),
  // "Notify me": signed-in customers can leave the e-mail out
  notify: (slug, email) =>
    api(`/movies/${encodeURIComponent(slug)}/notify`, { method: 'POST', body: email ? { email } : {} }),
};

// ------------------------------------------------------------- cinemas --
export const cinemasApi = {
  list: (area) => api('/cinemas', { query: { area } }),
  get: (id) => api(`/cinemas/${id}`),
  areas: () => api('/cinemas/areas'),
};

// ------------------------------------------------------------ waitlist --
export const waitlistApi = {
  // safe to repeat: the same mobile number keeps its first place
  join: (data) => api('/waitlist', { method: 'POST', body: data, retry: true }),
  count: () => api('/waitlist/count'),
};

// --------------------------------------------------------------- shows --
export const showsApi = {
  list: async (query) => {
    const page = await api('/shows', { query });
    return { ...page, items: page.items.map(toShow) };
  },
  // Every page of shows for a query: the API returns at most 100 per request, and a
  // busy film or cinema can have more than that in a week (cutting off the last days).
  listAll: async (query) => {
    const first = await api('/shows', { query: { ...query, page: 1, page_size: 100 } });
    const rest = await Promise.all(
      Array.from({ length: Math.max(0, first.pages - 1) }, (_, i) =>
        api('/shows', { query: { ...query, page: i + 2, page_size: 100 } }))
    );
    const items = [first, ...rest].flatMap((p) => p.items).map(toShow);
    return { ...first, items, page: 1, pages: 1, page_size: items.length };
  },
  get: async (id) => toShow(await api(`/shows/${id}`)),
  seatMap: async (id) => {
    const map = await api(`/shows/${id}/seats`);
    return { ...map, show: toShow(map.show) };
  },
  bestSeats: (id, count, accessible = false) =>
    api(`/shows/${id}/seats/best`, { query: { count, accessible } }),
};

// ------------------------------------------------------------ bookings --
export const bookingsApi = {
  create: async (showId, seatIds, { allowOverlap = false } = {}) =>
    toBooking(await api('/bookings', {
      method: 'POST',
      body: { show_id: showId, seat_ids: seatIds, allow_overlap: allowOverlap },
    })),
  list: async (query) => {
    const page = await api('/bookings', { query });
    return { ...page, items: page.items.map(toBooking) };
  },
  get: async (ref) => toBooking(await api(`/bookings/${ref}`)),
  /** Customer reports a wallet transfer to MovieBuddy; an admin then checks it. */
  submitPayment: async (ref, { method, payerAccount, transactionId }) =>
    toBooking(
      await api(`/bookings/${ref}/payment`, {
        method: 'POST',
        body: { payment_method: method, payer_account: payerAccount, transaction_id: transactionId },
      })
    ),
  /** One wallet transfer for several unpaid bookings (different films). */
  payTogether: async (refs, { method, payerAccount, transactionId }) =>
    (
      await api('/bookings/payment', {
        method: 'POST',
        body: { booking_refs: refs, payment_method: method, payer_account: payerAccount, transaction_id: transactionId },
      })
    ).map(toBooking),
  cancel: async (ref) => toBooking(await api(`/bookings/${ref}/cancel`, { method: 'POST' })),
};

// ------------------------------------------------------------ payments --
/** MovieBuddy's own wallets that customers send money to (active ones only). */
export const paymentsApi = {
  accounts: () => api('/payment-accounts'),
};
