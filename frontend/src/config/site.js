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
