// Admin endpoints. These return the API's raw objects (snake_case) because the
// admin forms edit exactly those fields.
import { api } from './client.js';

export const adminApi = {
  stats: (days = 7) => api('/admin/stats', { query: { days } }),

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

  // Shows
  listShows: (query) => api('/shows', { query }),
  createShow: (data) => api('/shows', { method: 'POST', body: data }),
  updateShow: (id, data) => api(`/shows/${id}`, { method: 'PATCH', body: data }),
  cancelShow: (id) => api(`/shows/${id}/cancel`, { method: 'POST' }),
  deleteShow: (id) => api(`/shows/${id}`, { method: 'DELETE' }),

  // Bookings
  listBookings: (query) => api('/bookings', { query: { ...query, all_users: true } }),
  cancelBooking: (ref) => api(`/bookings/${ref}/cancel`, { method: 'POST' }),
  approvePayment: (ref) => api(`/bookings/${ref}/approve`, { method: 'POST' }),
  rejectPayment: (ref, reason) => api(`/bookings/${ref}/reject`, { method: 'POST', body: { reason } }),

  // Door check: scanned e-ticket QR codes (door staff and admins)
  checkTicket: (code) => api('/door/tickets/check', { method: 'POST', body: { code } }),
  admitTicket: (code) => api('/door/tickets/admit', { method: 'POST', body: { code } }),

  // Door-staff accounts (can only check tickets)
  listStaff: () => api('/admin/staff'),
  createStaff: (data) => api('/admin/staff', { method: 'POST', body: data }),
  setStaffActive: (id, isActive) => api(`/admin/staff/${id}`, { method: 'PATCH', body: { is_active: isActive } }),

  // MovieBuddy's wallets (where customers send money)
  paymentAccounts: () => api('/admin/payment-accounts'),
  savePaymentAccount: (method, data) => api(`/admin/payment-accounts/${method}`, { method: 'PUT', body: data }),
  deletePaymentAccount: (method) => api(`/admin/payment-accounts/${method}`, { method: 'DELETE' }),
};
