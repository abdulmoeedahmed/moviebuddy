// Admin endpoints. These return the API's raw objects (snake_case) because the
// admin forms edit exactly those fields.
import { api } from './client.js';

export const adminApi = {
  stats: (days = 7) => api('/admin/stats', { query: { days } }),
  waitlist: () => api('/admin/waitlist'),
  // launch day: "MovieBuddy is open" to everyone not e-mailed yet (400 per press)
  launchEmail: () => api('/admin/waitlist/launch-email', { method: 'POST' }),

  // Advance booking: coming-soon films, opened cinema by cinema
  advanceBooking: () => api('/admin/advance-booking'),
  openAdvance: (slug, cinemaId) => api(`/admin/advance-booking/${slug}/${cinemaId}`, { method: 'PUT' }),
  closeAdvance: (slug, cinemaId) => api(`/admin/advance-booking/${slug}/${cinemaId}`, { method: 'DELETE' }),
  // Cinema listings: showtimes read from the cinemas' websites every morning
  listings: () => api('/admin/listings'),
  checkListings: () => api('/admin/listings/run', { method: 'POST' }),
  linkTitle: (titleKey, movieSlug) => api('/admin/listings/titles/link', { method: 'POST', body: { title_key: titleKey, movie_slug: movieSlug } }),
  ignoreTitle: (titleKey) => api('/admin/listings/titles/ignore', { method: 'POST', body: { title_key: titleKey } }),
  addFilmFromTitle: (titleKey, title, certificate) =>
    api('/admin/listings/titles/create', { method: 'POST', body: { title_key: titleKey, title, certificate } }),

  // Movies
  listMovies: (query) => api('/movies', { query }),
  createMovie: (data) => api('/movies', { method: 'POST', body: data }),
  updateMovie: (slug, data) => api(`/movies/${slug}`, { method: 'PATCH', body: data }),
  deleteMovie: (slug) => api(`/movies/${slug}`, { method: 'DELETE' }),

  // Cinemas & halls
  listCinemas: () => api('/cinemas', { query: { include_inactive: true } }),
  getCinema: (id) => api(`/cinemas/${id}`),
  createCinema: (data) => api('/cinemas', { method: 'POST', body: data }),
  updateCinema: (id, data) => api(`/cinemas/${id}`, { method: 'PATCH', body: data }),
  deleteCinema: (id) => api(`/cinemas/${id}`, { method: 'DELETE' }),
  createHall: (cinemaId, data) => api(`/cinemas/${cinemaId}/halls`, { method: 'POST', body: data }),
  updateHall: (id, data) => api(`/halls/${id}`, { method: 'PATCH', body: data }),
  deleteHall: (id) => api(`/halls/${id}`, { method: 'DELETE' }),
  getHall: (id) => api(`/halls/${id}`),
  getSeatBlock: (id) => api(`/halls/${id}/seat-block`),
  setSeatBlock: (id, data) => api(`/halls/${id}/seat-block`, { method: 'PUT', body: data }),

  // Shows
  listShows: (query) => api('/shows', { query }),
  createShow: (data) => api('/shows', { method: 'POST', body: data }),
  updateShow: (id, data) => api(`/shows/${id}`, { method: 'PATCH', body: data }),
  cancelShow: (id) => api(`/shows/${id}/cancel`, { method: 'POST' }),
  deleteShow: (id) => api(`/shows/${id}`, { method: 'DELETE' }),

  // Bookings
  listBookings: (query) => api('/bookings', { query: { ...query, all_users: true } }),
  cancelBooking: (ref) => api(`/bookings/${ref}/cancel`, { method: 'POST' }),
  // the admin has reserved these exact seats with the cinema before approving
  approvePayment: (ref) =>
    api(`/bookings/${ref}/approve`, { method: 'POST', body: { seats_confirmed_with_cinema: true } }),
  // soldSeatIds: seats the cinema already sold at its counter (shown as taken from now on);
  // the customer picks other seats
  rejectPayment: (ref, reason, soldSeatIds = null) =>
    api(`/bookings/${ref}/reject`, {
      method: 'POST',
      body: soldSeatIds ? { seats_sold_at_cinema: true, sold_seat_ids: soldSeatIds } : { reason },
    }),

  // MovieBuddy's wallets (where customers send money)
  paymentAccounts: () => api('/admin/payment-accounts'),
  savePaymentAccount: (method, data) => api(`/admin/payment-accounts/${method}`, { method: 'PUT', body: data }),
  deletePaymentAccount: (method) => api(`/admin/payment-accounts/${method}`, { method: 'DELETE' }),
};
