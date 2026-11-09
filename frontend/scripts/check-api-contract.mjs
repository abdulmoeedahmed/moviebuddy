// API contract check: does the running backend still accept every request the
// frontend sends and return every field the frontend reads?
//
//   node scripts/check-api-contract.mjs                 read-only checks
//   node scripts/check-api-contract.mjs --with-booking  also registers a throw-away
//                                                       customer and books/pays/cancels
//                                                       (leaves that user + a refunded booking)
//
// Env: API_URL (default http://127.0.0.1:8000)

const BASE = (process.env.API_URL ?? 'http://127.0.0.1:8000') + '/api/v1';
const WITH_BOOKING = process.argv.includes('--with-booking');

let failures = 0;
let checks = 0;
const ok = (cond, msg) => {
  checks++;
  if (!cond) {
    failures++;
    console.log(`  ✗ ${msg}`);
  }
  return cond;
};
const section = (name) => console.log(`\n${name}`);

async function call(path, { method = 'GET', body, token, query } = {}) {
  const url = new URL(BASE + path);
  Object.entries(query ?? {}).forEach(([k, v]) => v !== undefined && url.searchParams.set(k, v));
  const res = await fetch(url, {
    method,
    headers: {
      Accept: 'application/json',
      ...(body ? { 'Content-Type': 'application/json' } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = res.status === 204 ? null : await res.json().catch(() => null);
  return { status: res.status, data };
}

// ---- Field types the frontend relies on (src/api/moviebuddy.js, pages/*) ----
const T = {
  str: (v) => typeof v === 'string',
  num: (v) => typeof v === 'number',
  bool: (v) => typeof v === 'boolean',
  arr: Array.isArray,
  obj: (v) => v !== null && typeof v === 'object' && !Array.isArray(v),
  strOrNull: (v) => v === null || typeof v === 'string',
  numOrNull: (v) => v === null || typeof v === 'number',
  iso: (v) => typeof v === 'string' && !Number.isNaN(Date.parse(v)),
  isoOrNull: (v) => v === null || (typeof v === 'string' && !Number.isNaN(Date.parse(v))),
};

const SHAPES = {
  page: { items: T.arr, total: T.num, page: T.num, page_size: T.num, pages: T.num },
  movie: {
    slug: T.str, title: T.str, tagline: T.strOrNull, synopsis: T.strOrNull, genres: T.arr,
    duration_minutes: T.numOrNull, rating: T.numOrNull, certificate: T.str, language: T.str,
    release_date: T.str, status: T.str, director: T.strOrNull, cast_members: T.arr,
    poster_url: T.strOrNull, trailer_url: T.strOrNull,
  },
  movieBrief: { slug: T.str, title: T.str, duration_minutes: T.num, certificate: T.str, genres: T.arr, poster_url: T.strOrNull }, // shows always have a runtime
  cinema: { id: T.num, name: T.str, address: T.str, area: T.str, city: T.str, phone: T.strOrNull, is_active: T.bool, halls: T.arr },
  hallSummary: { id: T.num, name: T.str, hall_type: T.str, is_active: T.bool, capacity: T.num },
  show: {
    id: T.num, starts_at: T.iso, ends_at: T.iso, base_price: T.num, status: T.str,
    movie: T.obj, cinema: T.obj, hall: T.obj, capacity: T.num, seats_left: T.num,
  },
  cinemaBrief: { id: T.num, name: T.str, area: T.str, city: T.str },
  hallBrief: { id: T.num, name: T.str, hall_type: T.str },
  seatMap: { show: T.obj, rows: T.arr },
  seatRow: { row_label: T.str, seats: T.arr },
  seat: { id: T.num, label: T.str, seat_number: T.num, seat_type: T.str, price: T.num, status: T.str },
  best: { show_id: T.num, count: T.num, options: T.arr },
  bestOption: { seats: T.arr, total: T.num, score: T.num },
  suggestion: { slug: T.str, title: T.str },
  token: { access_token: T.str, token_type: T.str, expires_in: T.num, user: T.obj },
  user: { id: T.num, full_name: T.str, email: T.str, phone: T.strOrNull, role: T.str, is_active: T.bool },
  booking: {
    booking_ref: T.str, status: T.str, total_amount: T.num, payment_method: T.strOrNull,
    seats: T.arr, show: T.obj, expires_at: T.isoOrNull, confirmed_at: T.isoOrNull,
    cancelled_at: T.isoOrNull, created_at: T.iso, can_cancel: T.bool, customer: T.obj,
  },
  bookedSeat: { seat_id: T.num, label: T.str, seat_type: T.str, price: T.num },
  error: { error: T.obj },
};

function shape(name, value, where) {
  if (!ok(T.obj(value), `${where}: expected an object`)) return false;
  let good = true;
  for (const [field, test] of Object.entries(SHAPES[name])) {
    good = ok(field in value && test(value[field]), `${where}.${field} missing or wrong type (got ${JSON.stringify(value[field])})`) && good;
  }
  return good;
}

// ---- 1. Requests: the OpenAPI schema must accept what the frontend sends -----
async function checkRequests() {
  section('1. Request formats (OpenAPI)');
  const spec = await (await fetch(BASE.replace('/api/v1', '') + '/openapi.json')).json();
  const schemas = spec.components.schemas;
  const bodies = {
    UserLogin: ['email', 'password'],
    UserRegister: ['full_name', 'email', 'phone', 'password'],
    BookingCreate: ['show_id', 'seat_ids'],
    BookingConfirm: ['payment_method'],
  };
  for (const [schema, fields] of Object.entries(bodies)) {
    const props = Object.keys(schemas[schema]?.properties ?? {});
    for (const f of fields) ok(props.includes(f), `request body ${schema} has no field '${f}'`);
  }
  const params = {
    'get /api/v1/movies': ['q', 'genre', 'status', 'sort', 'page', 'page_size'],
    'get /api/v1/movies/suggest': ['q', 'limit'],
    'get /api/v1/cinemas': ['area'],
    'get /api/v1/shows': ['movie', 'cinema_id', 'area', 'date', 'page', 'page_size'],
    'get /api/v1/shows/{show_id}/seats/best': ['count', 'accessible'],
    'get /api/v1/bookings': ['status', 'page', 'page_size'],
  };
  for (const [key, names] of Object.entries(params)) {
    const [method, path] = key.split(' ');
    const op = spec.paths[path]?.[method];
    if (!ok(op, `endpoint ${key} not found`)) continue;
    const known = (op.parameters ?? []).map((p) => p.name);
    for (const n of names) ok(known.includes(n), `${key} has no query parameter '${n}'`);
  }
  const enums = {
    PaymentMethod: ['easypaisa', 'jazzcash', 'nayapay', 'sadapay'],
  };
  const confirmEnum = schemas.BookingConfirm.properties.payment_method.enum ?? [];
  for (const v of enums.PaymentMethod) ok(confirmEnum.includes(v), `payment_method does not accept '${v}'`);
  console.log(`  checked ${Object.keys(bodies).length} request bodies, ${Object.keys(params).length} endpoints' query parameters`);
}

// ---- 2. Read-only responses -------------------------------------------------
async function checkReads() {
  section('2. Response formats (public endpoints)');

  const movies = await call('/movies', { query: { page_size: 100, sort: '-rating' } });
  ok(movies.status === 200, `GET /movies -> ${movies.status}`);
  shape('page', movies.data, 'GET /movies');
  movies.data.items.forEach((m, i) => shape('movie', m, `GET /movies items[${i}]`));

  // Search by a cast member of the first listed movie, so the check follows the catalogue.
  const castName = movies.data.items.find((m) => m.cast_members.length)?.cast_members[0] ?? movies.data.items[0].title;
  const term = castName.split(' ').pop();
  const search = await call('/movies', { query: { q: term } });
  ok(search.status === 200 && search.data.items.length > 0, `GET /movies?q=${term} returns results`);
  const genres = await call('/movies/genres');
  ok(genres.status === 200 && genres.data.every(T.str), 'GET /movies/genres -> string[]');
  const suggest = await call('/movies/suggest', { query: { q: 'du' } });
  ok(suggest.status === 200, `GET /movies/suggest -> ${suggest.status}`);
  suggest.data.forEach((s, i) => shape('suggestion', s, `GET /movies/suggest[${i}]`));
  const one = await call(`/movies/${movies.data.items[0].slug}`);
  shape('movie', one.data, 'GET /movies/{slug}');
  const missing = await call('/movies/no-such-movie');
  ok(missing.status === 404 && shape('error', missing.data, '404 body'), 'GET /movies/{missing} -> 404 + error body');

  const areas = await call('/cinemas/areas');
  ok(areas.status === 200 && areas.data.length > 0 && areas.data.every(T.str), 'GET /cinemas/areas -> string[]');
  const area = areas.data[0];
  const cinemas = await call('/cinemas', { query: { area } });
  ok(cinemas.status === 200 && cinemas.data.length > 0, 'GET /cinemas?area= returns cinemas');
  cinemas.data.forEach((c, i) => {
    shape('cinema', c, `GET /cinemas[${i}]`);
    ok(c.area === area, `GET /cinemas?area=${area} returned a cinema in ${c.area}`);
    c.halls.forEach((h, j) => shape('hallSummary', h, `GET /cinemas[${i}].halls[${j}]`));
  });
  const cinema = await call(`/cinemas/${cinemas.data[0].id}`);
  shape('cinema', cinema.data, 'GET /cinemas/{id}');

  const shows = await call('/shows', { query: { page_size: 100 } });
  shape('page', shows.data, 'GET /shows');
  shows.data.items.forEach((s, i) => {
    shape('show', s, `GET /shows items[${i}]`);
    shape('movieBrief', s.movie, `GET /shows items[${i}].movie`);
    shape('cinemaBrief', s.cinema, `GET /shows items[${i}].cinema`);
    shape('hallBrief', s.hall, `GET /shows items[${i}].hall`);
  });
  const byCinema = await call('/shows', { query: { cinema_id: cinemas.data[0].id } });
  ok(byCinema.data.items.every((s) => s.cinema.id === cinemas.data[0].id), 'GET /shows?cinema_id= filters by cinema');
  const byArea = await call('/shows', { query: { area } });
  ok(byArea.data.items.length > 0 && byArea.data.items.every((s) => s.cinema.area === area), 'GET /shows?area= filters by area');

  const show = shows.data.items.find((s) => s.seats_left > 4) ?? shows.data.items[0];
  const map = await call(`/shows/${show.id}/seats`);
  shape('seatMap', map.data, 'GET /shows/{id}/seats');
  shape('show', map.data.show, 'GET /shows/{id}/seats .show');
  map.data.rows.forEach((r, i) => {
    shape('seatRow', r, `seat map rows[${i}]`);
    r.seats.forEach((s, j) => shape('seat', s, `seat map rows[${i}].seats[${j}]`));
  });
  const available = map.data.rows.flatMap((r) => r.seats).filter((s) => s.status === 'available').length;
  ok(available === map.data.show.seats_left, `seat map available (${available}) == show.seats_left (${map.data.show.seats_left})`);

  const best = await call(`/shows/${show.id}/seats/best`, { query: { count: 2 } });
  shape('best', best.data, 'GET /shows/{id}/seats/best');
  best.data.options.forEach((o, i) => shape('bestOption', o, `best.options[${i}]`));

  console.log(`  ${movies.data.items.length} movies, ${cinemas.data.length} cinema(s) in ${area}, ${shows.data.items.length} shows, ${map.data.rows.length} seat rows checked`);
  return show;
}

// ---- 3. Booking workflow (writes) ---------------------------------------------
async function checkBookingFlow(show) {
  section('3. Booking workflow (register -> hold -> pay -> history -> cancel)');
  const email = `contract.check.${Date.now()}@example.com`;
  const reg = await call('/auth/register', {
    method: 'POST',
    body: { full_name: 'Contract Check', email, phone: null, password: `Check${Date.now()}` },
  });
  ok(reg.status === 201, `POST /auth/register -> ${reg.status}`);
  shape('token', reg.data, 'register');
  shape('user', reg.data.user, 'register.user');
  const token = reg.data.access_token;
  const me = await call('/auth/me', { token });
  shape('user', me.data, 'GET /auth/me');

  const best = await call(`/shows/${show.id}/seats/best`, { query: { count: 2 } });
  const seatIds = best.data.options[0].seats.map((s) => s.id);
  const created = await call('/bookings', { method: 'POST', token, body: { show_id: show.id, seat_ids: seatIds } });
  ok(created.status === 201, `POST /bookings -> ${created.status} ${JSON.stringify(created.data?.error ?? '')}`);
  shape('booking', created.data, 'POST /bookings');
  created.data.seats.forEach((s, i) => shape('bookedSeat', s, `booking.seats[${i}]`));
  ok(created.data.status === 'pending' && created.data.expires_at, 'new booking is pending with expires_at');
  ok(created.data.total_amount === best.data.options[0].total, 'booking total matches the seat prices shown');
  const ref = created.data.booking_ref;

  const again = await call('/bookings', { method: 'POST', token, body: { show_id: show.id, seat_ids: seatIds } });
  ok(again.status === 409 && T.arr(again.data.error.details?.seats), 'booking the same seats again -> 409 with details.seats');

  const after = await call(`/shows/${show.id}/seats`);
  const taken = after.data.rows.flatMap((r) => r.seats).filter((s) => seatIds.includes(s.id));
  ok(taken.every((s) => s.status === 'taken'), 'held seats show as taken on the seat map');

  const paid = await call(`/bookings/${ref}/confirm`, { method: 'POST', token, body: { payment_method: 'jazzcash' } });
  ok(paid.status === 200 && paid.data.status === 'confirmed' && paid.data.payment_method === 'jazzcash', 'POST /confirm -> confirmed');

  const history = await call('/bookings', { token, query: { page_size: 50 } });
  shape('page', history.data, 'GET /bookings');
  ok(history.data.items.some((b) => b.booking_ref === ref && b.status === 'confirmed'), 'booking appears in history as confirmed');
  const filtered = await call('/bookings', { token, query: { status: 'confirmed' } });
  ok(filtered.data.items.every((b) => b.status === 'confirmed'), 'GET /bookings?status=confirmed filters');
  const detail = await call(`/bookings/${ref}`, { token });
  shape('booking', detail.data, 'GET /bookings/{ref}');

  const cancelled = await call(`/bookings/${ref}/cancel`, { method: 'POST', token });
  ok(cancelled.status === 200 && cancelled.data.status === 'refunded', 'POST /cancel on a paid booking -> refunded');
  const freed = await call(`/shows/${show.id}/seats`);
  ok(
    freed.data.rows.flatMap((r) => r.seats).filter((s) => seatIds.includes(s.id)).every((s) => s.status === 'available'),
    'cancelled seats are available again'
  );
  const unauth = await call('/bookings');
  ok(unauth.status === 401 && shape('error', unauth.data, '401 body'), 'GET /bookings without token -> 401');
  console.log(`  booking ${ref} for ${email} (seats released; delete this test user when done)`);
  return email;
}

try {
  await checkRequests();
  const show = await checkReads();
  if (WITH_BOOKING) await checkBookingFlow(show);
  else console.log('\n3. Booking workflow skipped (run with --with-booking)');
} catch (err) {
  failures++;
  console.log(`\n✗ Aborted: ${err.message}`);
}

console.log(`\n${failures ? '✗' : '✓'} ${checks - failures}/${checks} checks passed`);
process.exit(failures ? 1 : 0);
