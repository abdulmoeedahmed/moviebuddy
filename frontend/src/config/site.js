// How customers reach MovieBuddy. Shown in the footer, the legal pages and the waitlist.
// Leave a value null to hide it.
export const CONTACT = {
  email: null,                 // e.g. 'hello@moviebuddy.pk'
  whatsapp: null,              // e.g. '03001234567' (shown as a WhatsApp link)
  instagram: 'moviebuddypk',
};

export const LEGAL_UPDATED = '16 December 2026';

export function whatsappLink(number) {
  const digits = String(number).replace(/\D/g, '');
  return `https://wa.me/${digits.startsWith('0') ? `92${digits.slice(1)}` : digits}`;
}

/**
 * Before launch only the waitlist is public. Every other page sends visitors to /waitlist,
 * except Privacy/Terms and sign-in (for admins). Admins see everything. Set PRELAUNCH to
 * false on launch day.
 *
 * Team preview: open /team once (or any page with ?preview=<PREVIEW_CODE>) and that browser
 * sees the full site (?preview=off turns it off). Not a real lock (the code is in this public repo),
 * just keeps ordinary visitors on the waitlist.
 */
export const PRELAUNCH = true;
// Changing this code shuts out every browser that had the old one (they go back to the waitlist).
export const PREVIEW_CODE = 'mb-27e4e64a';
const PREVIEW_KEY = 'moviebuddy.preview';

export function enablePreview() {
  try { localStorage.setItem(PREVIEW_KEY, PREVIEW_CODE); } catch { /* private mode: ignore */ }
}

export function hasPreview() {
  try { return localStorage.getItem(PREVIEW_KEY) === PREVIEW_CODE; } catch { return false; }
}

/** Reads ?preview= from the address and remembers it in this browser. */
export function rememberPreview(search) {
  const v = new URLSearchParams(search).get('preview');
  if (v == null) return;
  try {
    if (v === PREVIEW_CODE) localStorage.setItem(PREVIEW_KEY, PREVIEW_CODE);
    else if (v === 'off') localStorage.removeItem(PREVIEW_KEY);
  } catch { /* private mode: ignore */ }
}

/** Pages anyone may open before launch. */
export const OPEN_BEFORE_LAUNCH = ['/waitlist', '/privacy', '/terms', '/login', '/forgot-password', '/reset-password'];
