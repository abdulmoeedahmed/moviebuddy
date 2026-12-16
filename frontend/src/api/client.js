// Low-level HTTP client for the MovieBuddy API.
// - Adds the JSON headers and the bearer token
// - Turns the backend's error format {error:{code,message,details}} into ApiError
// - Reports 401s on authenticated requests so the app can sign the user out
// - Waits for a sleeping server: Render's free plan sleeps after 15 minutes and
//   takes up to a minute to wake. Until then the Vercel proxy answers 502/503/504
//   (or the connection fails), so read requests (GET) keep retrying until the
//   server answers (the owner never wants a "Request failed (502)" error), and the
//   "waking up" state is shared so the loading spinner can explain the wait.

// On the Vercel copy of the site the browser calls the Render API directly:
// Render's Cloudflare shields started blocking Vercel's forwarding servers
// ("Just a moment..." challenge, HTTP 429), so the /api rewrite can't be relied on.
const RENDER_API = 'https://moviebuddy-q17t.onrender.com';
const API_ORIGIN =
  import.meta.env.VITE_API_URL ??
  (typeof window !== 'undefined' && window.location.hostname.endsWith('.vercel.app') ? RENDER_API : '');
const BASE_URL = `${API_ORIGIN}/api/v1`;

let authToken = null;
let onUnauthorized = null;

// ------------------------------------------------ server waking-up state --
const WAKE_STATUSES = new Set([502, 503, 504]);
// A request that gets no answer at all (it can hang while the server starts) is
// dropped after this long and retried, so one stuck request can't hold the page.
const ATTEMPT_TIMEOUT_MS = 20000;
// waits between retries; after the last one it keeps retrying every 10 s
const WAKE_DELAYS_MS = [1500, 3000, 5000, 5000, 7000, 7000, 8000, 8000, 10000];
let waking = false;
const wakeListeners = new Set();
function setWaking(value) {
  if (waking === value) return;
  waking = value;
  wakeListeners.forEach((fn) => fn());
}
/** For useSyncExternalStore: is the API currently waking up? */
export const serverWaking = {
  subscribe(fn) {
    wakeListeners.add(fn);
    return () => wakeListeners.delete(fn);
  },
  get: () => waking,
};

const sleep = (ms, signal) =>
  new Promise((resolve, reject) => {
    const t = setTimeout(resolve, ms);
    signal?.addEventListener('abort', () => {
      clearTimeout(t);
      reject(new DOMException('Aborted', 'AbortError'));
    }, { once: true });
  });

export function setAuthToken(token) {
  authToken = token;
}

export function setUnauthorizedHandler(handler) {
  onUnauthorized = handler;
}

export class ApiError extends Error {
  constructor(status, code, message, details) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.code = code;
    this.details = details;
  }

  /** Field-level validation messages: { email: '...', password: '...' } */
  get fieldErrors() {
    if (this.code !== 'VALIDATION_ERROR' || !Array.isArray(this.details)) return {};
    return Object.fromEntries(
      this.details.map((d) => [d.field || '_form', d.message.replace(/^Value error, /, '')])
    );
  }
}

export async function api(path, { method = 'GET', body, query, signal, retry = false } = {}) {
  const url = new URL(BASE_URL + path, window.location.origin);
  Object.entries(query ?? {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') url.searchParams.set(key, value);
  });

  const headers = { Accept: 'application/json' };
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  if (authToken) headers.Authorization = `Bearer ${authToken}`;

  // Only read requests are retried: repeating a booking or payment could do it twice.
  // `retry: true` marks a write that is safe to repeat (e.g. joining the waitlist).
  const canRetry = method === 'GET' || retry;
  let response;
  for (let attempt = 0; ; attempt += 1) {
    let failed = false;
    // Per-attempt time limit for read requests, linked to the caller's own signal
    const attemptCtl = canRetry ? new AbortController() : null;
    const onAbort = () => attemptCtl?.abort();
    signal?.addEventListener('abort', onAbort, { once: true });
    const timer = attemptCtl ? setTimeout(() => attemptCtl.abort(), ATTEMPT_TIMEOUT_MS) : null;
    try {
      response = await fetch(url, {
        method,
        headers,
        body: body === undefined ? undefined : JSON.stringify(body),
        signal: attemptCtl ? attemptCtl.signal : signal,
      });
      failed = WAKE_STATUSES.has(response.status);
    } catch (err) {
      if (signal?.aborted) throw err;            // the page cancelled the request
      if (err.name === 'AbortError' && !attemptCtl) throw err;
      failed = true;                             // network error or attempt timed out
      response = null;
    } finally {
      clearTimeout(timer);
      signal?.removeEventListener('abort', onAbort);
    }
    if (!failed) break;
    if (!canRetry) {
      throw new ApiError(
        response?.status ?? 0,
        'SERVER_WAKING',
        'The MovieBuddy server is just starting up. Please wait a few seconds and try again.'
      );
    }
    setWaking(true);
    await sleep(WAKE_DELAYS_MS[Math.min(attempt, WAKE_DELAYS_MS.length - 1)], signal);
  }
  setWaking(false);

  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const error = data?.error;
    if (response.status === 401 && authToken && onUnauthorized) onUnauthorized();
    throw new ApiError(
      response.status,
      error?.code ?? 'HTTP_ERROR',
      error?.message ?? `Request failed (${response.status})`,
      error?.details
    );
  }
  return data;
}
