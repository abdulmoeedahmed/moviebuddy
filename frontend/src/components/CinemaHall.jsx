import { useEffect, useRef } from 'react';

/**
 * The waitlist's opening: a dark 3D cinema hall drawn on a canvas. The camera glides
 * from the back towards the screen, seats fill in, and one seat (the visitor's) lights
 * up orange. `skipped` jumps to the end; people who ask
 * their device for less motion see the end straight away.
 */
const INTRO = 6;          // seconds until the camera settles
const ROWS = 20;

const ease = (t) => (t <= 0 ? 0 : t >= 1 ? 1 : 1 - (1 - t) ** 3);
const inout = (t) => (t <= 0 ? 0 : t >= 1 ? 1 : t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);

function buildHall() {
  const seats = [];
  let seed = 7;
  const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
  for (let r = 0; r < ROWS; r++) {
    const radius = 9 + r * 1.05;
    const n = Math.floor(14 + r * 1.6);
    const span = 0.95;
    for (let i = 0; i < n; i++) {
      const a = -span + (2 * span * i) / (n - 1);
      if (Math.abs(a) < 0.035) continue;                       // the centre aisle
      seats.push({ x: radius * Math.sin(a), z: radius * Math.cos(a), y: r * 0.2, r, fill: rand() });
    }
  }
  const mine = seats.reduce((best, s) => {
    const d = Math.abs(s.r - 6) * 3 + Math.abs(s.x - 1.2);
    return d < best.d ? { s, d } : best;
  }, { d: Infinity }).s;
  return { seats, mine };
}

// the screen: 15 wide, from 0.45 to 6.75 high, curved so its edges come towards the audience
const SCREEN = { half: 7.5, bottom: 0.45, top: 6.75, mid: 3.6, z: -1.5, curve: 1.1 };

/** Points along the curved screen at height y (u from -1 to 1 across), projected. */
function edge(proj, y, grow = 0) {
  const pts = [];
  for (let i = 0; i <= 16; i++) {
    const u = -1 + i / 8;
    const p = proj(u * (SCREEN.half + grow), y, SCREEN.z + SCREEN.curve * u * u);
    if (!p) return null;
    pts.push(p);
  }
  return pts;
}

function screenPath(ctx, top, bottom) {
  ctx.beginPath();
  top.forEach((p, i) => (i ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y)));
  for (let i = bottom.length - 1; i >= 0; i--) ctx.lineTo(bottom[i].x, bottom[i].y);
  ctx.closePath();
}

/** Curtains, stage, the curved screen (with its black border) and what's playing on it. */
// the MovieBuddy reel logo, shown next to the name on the screen
const LOGO = typeof Image !== 'undefined' ? Object.assign(new Image(), { src: '/favicon.svg' }) : null;

function drawFront(ctx, proj, sc, t, glow, W, H) {
  const { half, bottom: yb, top: yt, z, curve } = SCREEN;

  // light from the screen spilling into the dark room
  const spill = ctx.createRadialGradient(sc.x, sc.y, 0, sc.x, sc.y, sc.s * 26);
  spill.addColorStop(0, `rgba(255,214,176,${0.13 * glow})`); spill.addColorStop(1, 'rgba(255,214,176,0)');
  ctx.fillStyle = spill; ctx.fillRect(0, 0, W, H);

  // velvet curtains either side, in folds, lit from the screen's edge
  for (const side of [-1, 1]) {
    const folds = 9, x0 = half + 0.5, x1 = half + 4.2;
    for (let i = 0; i < folds; i++) {
      const a = x0 + ((x1 - x0) * i) / folds, b = x0 + ((x1 - x0) * (i + 1)) / folds;
      const zz = z + curve + 0.3 + i * 0.12;
      const c = [proj(side * a, -0.4, zz), proj(side * b, -0.4, zz), proj(side * b, yt + 2.2, zz), proj(side * a, yt + 2.2, zz)];
      if (c.some((p) => !p)) continue;
      const near = 1 - i / folds, fold = 0.55 + 0.45 * Math.sin(i * 2.1);
      const v = (14 + 44 * near * fold) * glow + 6;
      ctx.fillStyle = `rgb(${(v * 1.5) | 0},${(v * 0.55) | 0},${(v * 0.45) | 0})`;
      ctx.beginPath(); c.forEach((p, k) => (k ? ctx.lineTo(p.x, p.y) : ctx.moveTo(p.x, p.y))); ctx.closePath(); ctx.fill();
    }
  }

  // the stage under the screen, catching a little light
  const s1 = proj(-half - 0.6, 0, z + curve + 0.4), s2 = proj(half + 0.6, 0, z + curve + 0.4), s3 = proj(half + 0.6, -0.5, z + curve + 0.9), s4 = proj(-half - 0.6, -0.5, z + curve + 0.9);
  if (s1 && s2 && s3 && s4) {
    const sg = ctx.createLinearGradient(0, s1.y, 0, s3.y);
    sg.addColorStop(0, `rgba(120,92,72,${0.55 * glow})`); sg.addColorStop(1, 'rgba(20,16,14,0.9)');
    ctx.fillStyle = sg; ctx.beginPath(); ctx.moveTo(s1.x, s1.y); ctx.lineTo(s2.x, s2.y); ctx.lineTo(s3.x, s3.y); ctx.lineTo(s4.x, s4.y); ctx.closePath(); ctx.fill();
  }

  const top = edge(proj, yt), bottom = edge(proj, yb);
  if (!top || !bottom) return;
  const w = top[16].x - top[0].x, h = bottom[8].y - top[8].y, cxm = top[8].x, cym = (top[8].y + bottom[8].y) / 2;

  // the black border (masking) round the screen
  const ft = edge(proj, yt + 0.35, 0.35), fb = edge(proj, yb - 0.35, 0.35);
  if (ft && fb) { screenPath(ctx, ft, fb); ctx.fillStyle = '#050505'; ctx.fill(); }

  // the picture: the old 3-2-1 film leader while the camera glides in, then the title
  ctx.save();
  screenPath(ctx, top, bottom); ctx.clip();
  const title = ease((t - 4.3) / 1.2);
  const base = ctx.createLinearGradient(0, cym - h / 2, 0, cym + h / 2);
  const mix = (a, b) => (a + (b - a) * title) | 0;
  base.addColorStop(0, `rgb(${mix(214, 58)},${mix(208, 30)},${mix(198, 20)})`);
  base.addColorStop(1, `rgb(${mix(176, 22)},${mix(170, 14)},${mix(162, 12)})`);
  ctx.globalAlpha = glow; ctx.fillStyle = base; ctx.fillRect(cxm - w, cym - h, w * 2, h * 2);

  if (title < 1) {                                            // the leader
    const leaderT = t - 1.2, n = 3 - Math.floor(Math.max(0, leaderT));
    ctx.globalAlpha = glow * (1 - title);
    const r = h * 0.34;
    ctx.strokeStyle = 'rgba(40,36,32,.55)'; ctx.lineWidth = Math.max(1, h * 0.008);
    ctx.beginPath(); ctx.moveTo(cxm - w / 2, cym); ctx.lineTo(cxm + w / 2, cym); ctx.moveTo(cxm, cym - h / 2); ctx.lineTo(cxm, cym + h / 2); ctx.stroke();
    ctx.beginPath(); ctx.arc(cxm, cym, r, 0, 7); ctx.stroke();
    ctx.beginPath(); ctx.arc(cxm, cym, r * 0.82, 0, 7); ctx.stroke();
    if (leaderT > 0 && n >= 1) {
      const sweep = (leaderT % 1) * Math.PI * 2;
      ctx.fillStyle = 'rgba(40,36,32,.16)'; ctx.beginPath(); ctx.moveTo(cxm, cym); ctx.arc(cxm, cym, r * 0.82, -Math.PI / 2, -Math.PI / 2 + sweep); ctx.closePath(); ctx.fill();
      ctx.fillStyle = 'rgba(30,27,24,.8)'; ctx.font = `500 ${(r * 1.05) | 0}px Inter, sans-serif`; ctx.textAlign = 'center'; ctx.textBaseline = 'middle';
      ctx.fillText(String(n), cxm, cym + r * 0.05);
    }
  }
  if (title > 0) {                                            // the title card
    ctx.globalAlpha = glow * title;
    const hl = ctx.createRadialGradient(cxm, cym + h * 0.1, 0, cxm, cym, w * 0.55);
    hl.addColorStop(0, 'rgba(255,91,31,.35)'); hl.addColorStop(1, 'rgba(255,91,31,0)');
    ctx.fillStyle = hl; ctx.fillRect(cxm - w, cym - h, w * 2, h * 2);
    // same as the navbar logo: reel mark + MOVIEBUDDY in light, spaced capitals
    const size = w * 0.06;
    ctx.font = `600 ${size | 0}px Manrope, sans-serif`; ctx.textBaseline = 'middle'; ctx.textAlign = 'left';
    if ('letterSpacing' in ctx) ctx.letterSpacing = `${(size * 0.14).toFixed(1)}px`;
    const word = ctx.measureText('MOVIEBUDDY').width;
    const lg = LOGO && LOGO.complete && LOGO.naturalWidth ? size * 1.5 : 0, gap = lg ? size * 0.55 : 0;
    const x0 = cxm - (lg + gap + word) / 2 + lg + gap;
    if (lg) ctx.drawImage(LOGO, x0 - gap - lg, cym - size * 0.15 - lg / 2, lg, lg);
    ctx.fillStyle = '#ece6df'; ctx.fillText('MOVIEBUDDY', x0, cym - size * 0.15);
    if ('letterSpacing' in ctx) ctx.letterSpacing = '0px';
    ctx.font = `italic 400 ${(size * 0.6) | 0}px "Cormorant Garamond", serif`; ctx.textAlign = 'center'; ctx.fillStyle = 'rgba(236,230,223,.75)';
    ctx.fillText('Entertainment made easy', cxm, cym + size * 1.05);
  }
  // a soft sheen, brighter in the middle like a real projected picture
  ctx.globalAlpha = glow;
  const sheen = ctx.createRadialGradient(cxm, cym, 0, cxm, cym, w * 0.6);
  sheen.addColorStop(0, 'rgba(255,240,225,.10)'); sheen.addColorStop(1, 'rgba(0,0,0,.28)');
  ctx.fillStyle = sheen; ctx.fillRect(cxm - w, cym - h, w * 2, h * 2);
  ctx.restore();
  ctx.globalAlpha = 1;
}

export default function CinemaHall({ skipped = false }) {
  const canvasRef = useRef(null);
  const skipRef = useRef(skipped);
  skipRef.current = skipped;

  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas.getContext('2d');
    const { seats, mine } = buildHall();
    const reduced = window.matchMedia?.('(prefers-reduced-motion: reduce)').matches;
    let W = 0, H = 0, raf = 0, offset = reduced ? INTRO + 2 : 0;
    let mx = 0, my = 0, tmx = 0, tmy = 0;
    const start = performance.now();

    const size = () => {
      const dpr = Math.min(2, window.devicePixelRatio || 1);
      W = canvas.clientWidth; H = canvas.clientHeight;
      canvas.width = W * dpr; canvas.height = H * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    const onMove = (e) => { tmx = e.clientX / W - 0.5; tmy = e.clientY / H - 0.5; };
    size();
    window.addEventListener('resize', size);
    window.addEventListener('pointermove', onMove);

    const draw = () => {
      if (skipRef.current && offset === 0) offset = Math.max(0, INTRO + 1.5 - (performance.now() - start) / 1000);
      const t = (performance.now() - start) / 1000 + offset;
      mx += (tmx - mx) * 0.04; my += (tmy - my) * 0.04;

      // camera: high at the back of the hall, gliding down towards the screen
      const k = inout((t - 0.6) / 5.2);
      const camZ = 72 - 31 * k, camY = 27 - 13 * k + my * 0.8;
      const camX = Math.sin(t * 0.12) * 1.5 * (1 - k) + mx * 2.5;
      const f = W < 700 ? W * 1.45 : Math.min(W * 0.85, H * 0.95);
      const screenY = H * 0.2 + 24;
      const pitch = (H * 0.52 - screenY) / f - (3.6 - camY) / (camZ + 1.5);
      const proj = (x, y, z) => {
        const d = camZ - z;
        if (d < 1) return null;
        return { x: W / 2 + (f * (x - camX)) / d, y: H * 0.52 - f * ((y - camY) / d + pitch), s: f / d, d };
      };

      ctx.fillStyle = '#0b0b0b';
      ctx.fillRect(0, 0, W, H);

      // the front of the hall: curtains, a small stage and a curved screen playing a film
      const glow = ease((t - 0.2) / 2.2) * (0.95 + 0.05 * Math.sin(t * 7) * Math.sin(t * 3.1));
      const sc = proj(0, SCREEN.mid, SCREEN.z);
      if (sc) drawFront(ctx, proj, sc, t, glow, W, H);

      // the seats, back to front; grey ones fill in as people "arrive"
      const list = [];
      for (const s of seats) { if (s === mine) continue; const p = proj(s.x, s.y, s.z); if (p) list.push([s, p]); }
      list.sort((a, b) => b[1].d - a[1].d);
      const filled = ease((t - 1.6) / 3.2) * 0.55;
      for (const [s, p] of list) {
        const w = p.s * 0.62, h = p.s * 0.5;
        if (p.x < -w || p.x > W + w || p.y < -h * 2 || p.y > H + h) continue;
        const light = Math.max(0, 1 - (s.z + s.y * 0.4) / 30) * glow;
        const v = s.fill < filled ? 120 + 90 * light : 46 + 70 * light;
        ctx.fillStyle = `rgb(${(v * 1.05) | 0},${(v * 0.98) | 0},${(v * 0.92) | 0})`;
        const rr = Math.min(w, h) * 0.28;
        ctx.beginPath(); ctx.roundRect(p.x - w / 2, p.y - h, w, h * 0.62, [rr, rr, rr * 0.4, rr * 0.4]); ctx.fill();
        ctx.globalAlpha = 0.55; ctx.beginPath(); ctx.roundRect(p.x - w / 2, p.y - h * 0.36, w, h * 0.3, rr * 0.4); ctx.fill(); ctx.globalAlpha = 1;
      }

      // the projector beam from behind the audience, with dust in it
      const pb = proj(0, 9.5, 34);
      if (pb && sc && glow > 0) {
        ctx.globalCompositeOperation = 'lighter';
        const bg = ctx.createLinearGradient(pb.x, pb.y, sc.x, sc.y);
        bg.addColorStop(0, `rgba(255,230,200,${0.1 * glow})`); bg.addColorStop(1, `rgba(255,230,200,${0.015 * glow})`);
        ctx.fillStyle = bg; ctx.beginPath();
        ctx.moveTo(pb.x - 2, pb.y); ctx.lineTo(sc.x - sc.s * 7.5, sc.y - sc.s * 3.1); ctx.lineTo(sc.x + sc.s * 7.5, sc.y + sc.s * 3.1); ctx.closePath();
        ctx.moveTo(pb.x + 2, pb.y); ctx.lineTo(sc.x + sc.s * 7.5, sc.y - sc.s * 3.1); ctx.lineTo(sc.x - sc.s * 7.5, sc.y + sc.s * 3.1); ctx.fill();
        for (let i = 0; i < 40; i++) {
          const u = (i * 0.618 + t * 0.02) % 1, v = Math.sin(i * 12.9 + t * 0.3) * 0.5;
          const x = pb.x + (sc.x - pb.x) * u + v * sc.s * 6 * u, y = pb.y + (sc.y - pb.y) * u + Math.cos(i * 7.3 + t * 0.2) * sc.s * 2.5 * u;
          ctx.fillStyle = `rgba(255,235,210,${0.25 * glow * Math.sin(u * Math.PI)})`; ctx.fillRect(x, y, 1.2, 1.2);
        }
        ctx.globalCompositeOperation = 'source-over';
      }

      // vignette, and darkness under the words and the form
      const vg = ctx.createRadialGradient(W / 2, H * 0.45, Math.min(W, H) * 0.2, W / 2, H * 0.5, Math.max(W, H) * 0.75);
      vg.addColorStop(0, 'rgba(11,11,11,0)'); vg.addColorStop(1, 'rgba(11,11,11,.85)');
      ctx.fillStyle = vg; ctx.fillRect(0, 0, W, H);
      const dark = 0.94 * ease((t - 4.6) / 1.5);
      const lo = ctx.createLinearGradient(0, H * 0.4, 0, H * 0.64);
      lo.addColorStop(0, 'rgba(11,11,11,0)'); lo.addColorStop(1, `rgba(11,11,11,${dark})`);
      ctx.fillStyle = lo; ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = `rgba(11,11,11,${dark})`; ctx.fillRect(0, H * 0.64 - 1, W, H * 0.37);

      // one seat glowing orange (you, in the cinema soon), drawn last so nothing hides it
      const mp = proj(mine.x, mine.y, mine.z), on = ease((t - 3.6) / 1.4);
      if (mp && on > 0) {
        const w = mp.s * 0.62, h = mp.s * 0.5, rr = Math.min(w, h) * 0.28, ph = (t * 0.55) % 1;
        const lg = ctx.createRadialGradient(mp.x, mp.y - h * 0.4, 0, mp.x, mp.y - h * 0.4, w * 7);
        lg.addColorStop(0, `rgba(255,91,31,${0.35 * on})`); lg.addColorStop(1, 'rgba(255,91,31,0)');
        ctx.fillStyle = lg; ctx.fillRect(mp.x - w * 7, mp.y - w * 7, w * 14, w * 14);
        ctx.beginPath(); ctx.ellipse(mp.x, mp.y - h * 0.4, w * (1 + ph * 2.2), w * (1 + ph * 2.2) * 0.55, 0, 0, 7);
        ctx.strokeStyle = `rgba(255,91,31,${0.6 * on * (1 - ph)})`; ctx.lineWidth = 1; ctx.stroke();
        ctx.fillStyle = `rgba(255,91,31,${on})`; ctx.shadowColor = 'rgba(255,91,31,.9)'; ctx.shadowBlur = 14 * on;
        ctx.beginPath(); ctx.roundRect(mp.x - w / 2, mp.y - h, w, h * 0.62, [rr, rr, rr * 0.4, rr * 0.4]); ctx.fill();
        ctx.beginPath(); ctx.roundRect(mp.x - w / 2, mp.y - h * 0.36, w, h * 0.3, rr * 0.4); ctx.fill(); ctx.shadowBlur = 0;
      }

      // keep a slow drift going (the browser pauses this while the tab is hidden)
      raf = requestAnimationFrame(draw);
    };
    raf = requestAnimationFrame(draw);

    return () => {
      cancelAnimationFrame(raf);
      window.removeEventListener('resize', size);
      window.removeEventListener('pointermove', onMove);
    };
  }, []);

  return <canvas ref={canvasRef} className="hall" aria-hidden="true" />;
}

export { INTRO };
