import { useCallback, useEffect, useId, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import Icon from './Icon.jsx';
import { cinemasApi } from '../api/moviebuddy.js';
import './HeroBanner.css';

/**
 * Home hero: the first impression of MovieBuddy, not a list of films.
 * A 35mm film reel turns in the centre with a strip of film running behind it.
 * The reel steps through four chapters of what MovieBuddy does (now showing,
 * pick your seat, pay your way, your ticket); each chapter tints the reel and
 * brings its own notes (bottom left), a big figure and a button (bottom right)
 * and an italic line (bottom centre). The other chapters peek in from the edges
 * as dark reels; dots, arrow keys and swipes switch chapters.
 * Figures come from the live data (cinemas, screens, seats, films this week).
 * `children` renders in a slim strip under the stage (the home page puts search there).
 */

const AUTO_MS = 7000;

function chapters({ cinemas, screens, seats, films, areas }) {
  const n = (v, fallback) => (v ? v.toLocaleString('en-PK') : fallback);
  return [
    {
      key: 'showing',
      title: 'Now showing',
      tint: '#ff5b1f',
      hook: 'Every film in Karachi, every showtime, in one place.',
      notes: [
        ['Cinemas', cinemas ? `${cinemas} cinemas across Karachi` : 'The big cinemas of Karachi'],
        ['Areas', areas.length ? areas.slice(0, 3).join(', ') : 'Clifton, DHA and more'],
        ['Screens', `${n(screens, 'Dozens of')} screens, one search`],
      ],
      meta: 'This week',
      figure: films ? `${films} films` : 'All films',
      cta: { label: 'Browse films', href: '#now-showing' },
    },
    {
      key: 'seat',
      title: 'Pick your seat',
      tint: '#e9a23b',
      hook: 'Not just a ticket. The exact seat you want.',
      notes: [
        ['Seat maps', 'Real layouts, screen by screen'],
        ['Halls', 'Standard to Platinum recliners'],
        ['Finder', 'The best seats, picked in a tap'],
      ],
      meta: 'Seats to choose from',
      figure: n(seats, 'Thousands'),
      cta: { label: 'Find a cinema', to: '/cinemas' },
    },
    {
      key: 'pay',
      title: 'Pay your way',
      tint: '#1fa38f',
      hook: 'Pay from your phone. We keep your seats warm.',
      notes: [
        ['Wallets', 'Easypaisa, JazzCash'],
        ['Checked', 'Every payment verified'],
        ['Held', 'Your seats wait while you pay'],
      ],
      meta: 'Seats held for you',
      figure: '10 min',
      cta: { label: 'Create account', to: '/login?mode=register' },
    },
    {
      key: 'ticket',
      title: 'Your ticket',
      tint: '#5a8fd8',
      hook: 'Skip the queue. Your ticket is already in your pocket.',
      notes: [
        ['Ticket', 'On your phone, no printing'],
        ['Entry', 'Show it at the cinema door'],
        ['Bookings', 'Every ticket in one place'],
      ],
      meta: 'At the counter',
      figure: 'No queues',
      cta: { label: 'My bookings', to: '/bookings' },
    },
  ];
}

const pad = (v) => String(v).padStart(2, '0');

export default function HeroBanner({ movies = [], children }) {
  // Live figures: cinemas, screens and seats from the cinemas list
  const [stats, setStats] = useState({ cinemas: 0, screens: 0, seats: 0, areas: [] });
  useEffect(() => {
    let alive = true;
    cinemasApi
      .list()
      .then((list) => {
        if (!alive || !Array.isArray(list)) return;
        const active = list.filter((c) => c.is_active !== false);
        const halls = active.flatMap((c) => (c.halls ?? []).filter((h) => h.is_active !== false));
        setStats({
          cinemas: active.length,
          screens: halls.length,
          seats: halls.reduce((sum, h) => sum + (h.capacity ?? 0), 0),
          areas: [...new Set(active.map((c) => c.area).filter(Boolean))],
        });
      })
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, []);

  const list = chapters({ ...stats, films: movies.length });
  const n = list.length;
  const [sel, setSel] = useState(0);
  const [turns, setTurns] = useState(0); // the reel winds on a little with every change
  const [auto, setAuto] = useState(true);
  const ch = list[sel];

  const go = useCallback(
    (i, byUser = true) => {
      setSel((cur) => {
        const nextIdx = ((i % n) + n) % n;
        if (nextIdx !== cur) setTurns((t) => t + (i > cur ? 1 : -1));
        return nextIdx;
      });
      if (byUser) setAuto(false);
    },
    [n]
  );

  // Gentle auto-advance until the visitor takes over (never with reduced motion)
  const reduced = useRef(
    typeof window !== 'undefined' && window.matchMedia?.('(prefers-reduced-motion: reduce)').matches
  );
  useEffect(() => {
    if (!auto || reduced.current) return undefined;
    const t = setInterval(() => {
      if (!document.hidden) go(sel + 1, false);
    }, AUTO_MS);
    return () => clearInterval(t);
  }, [auto, go, sel]);

  // Arrow keys (not while typing) and swipes
  useEffect(() => {
    const onKey = (e) => {
      if (e.target.closest?.('input, textarea, select, [contenteditable]')) return;
      if (e.key === 'ArrowLeft') go(sel - 1);
      if (e.key === 'ArrowRight') go(sel + 1);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [go, sel]);
  const touch = useRef(null);
  const onPointerDown = (e) => {
    if (e.pointerType !== 'mouse') touch.current = e.clientX;
  };
  const onPointerUp = (e) => {
    if (touch.current == null) return;
    const dx = e.clientX - touch.current;
    touch.current = null;
    if (Math.abs(dx) > 50) go(sel + (dx < 0 ? 1 : -1));
  };

  const prevIdx = (sel - 1 + n) % n;
  const nextIdx = (sel + 1) % n;
  const Cta = ch.cta.to ? Link : 'a';
  const ctaProps = ch.cta.to ? { to: ch.cta.to } : { href: ch.cta.href };

  return (
    <section
      className="hero"
      id="top"
      aria-label="MovieBuddy"
      style={{ '--tint': ch.tint }}
      onMouseEnter={() => setAuto(false)}
    >
      <div className="hero__main">
        <p className="hero__eyebrow">
          <span className="hero__dot" aria-hidden="true" /> Cinema tickets · Karachi
        </p>

        {/* film running behind the reel */}
        <div className="hero__strip" aria-hidden="true">
          <span className="hero__strip-film" />
        </div>

        <EdgeReel side="left" index={prevIdx} title={list[prevIdx].title} onClick={() => go(sel - 1)} />
        <EdgeReel side="right" index={nextIdx} title={list[nextIdx].title} onClick={() => go(sel + 1)} />

        <div className="hero__stage" onPointerDown={onPointerDown} onPointerUp={onPointerUp}>
          <div className="reel" style={{ '--turns': turns }}>
            <span className="reel__film" />
            <Reel className="reel__flange" />
          </div>
          <div className="reel__label">
            <span className="reel__label-in" key={ch.key}>
              <span className="reel__no">Nº {pad(sel + 1)}</span>
              <span className="reel__title">{ch.title}</span>
              <span className="reel__hole" aria-hidden="true" />
            </span>
          </div>
        </div>

        <dl className="hero__notes" key={`notes-${ch.key}`}>
          <dt className="hero__notes-head">MovieBuddy</dt>
          <dd />
          {ch.notes.map(([k, v]) => (
            <div className="hero__note" key={k}>
              <dt>{k}</dt>
              <dd>{v}</dd>
            </div>
          ))}
        </dl>

        <div className="hero__buy" key={`buy-${ch.key}`}>
          <p className="hero__buy-meta">{ch.meta}</p>
          <p className="hero__figure">{ch.figure}</p>
          <Cta className="hero__cta" {...ctaProps}>
            {ch.cta.label} <span aria-hidden="true">→</span>
          </Cta>
        </div>

        <p className="hero__count">
          {pad(sel + 1)} / {pad(n)}
        </p>
        <p className="hero__hook" key={`hook-${ch.key}`}>
          {ch.hook}
        </p>
        <div className="hero__dots" role="tablist" aria-label="MovieBuddy in four steps">
          {list.map((c, i) => (
            <button
              key={c.key}
              type="button"
              role="tab"
              aria-selected={i === sel}
              aria-label={c.title}
              title={c.title}
              className={`hero__dot-btn ${i === sel ? 'is-active' : ''}`}
              style={{ '--c': c.tint }}
              onClick={() => go(i)}
            />
          ))}
        </div>
      </div>

      {children && <div className="hero__search container">{children}</div>}
    </section>
  );
}

/** Metal reel flange: a disc with six cut-outs, rings and bolts. Colour from --tint. */
function Reel({ className = '' }) {
  const id = useId().replace(/:/g, '');
  const holes = Array.from({ length: 6 }, (_, k) => {
    const a = (k * Math.PI) / 3 - Math.PI / 2;
    return { x: Math.cos(a) * 128, y: Math.sin(a) * 128 };
  });
  return (
    <svg className={className} viewBox="-200 -200 400 400" aria-hidden="true">
      <defs>
        <linearGradient id={`m${id}`} x1="0" y1="0" x2="1" y2="1">
          <stop offset="0%" style={{ stopColor: 'color-mix(in srgb, var(--tint) 45%, #fff)' }} />
          <stop offset="38%" style={{ stopColor: 'var(--tint)' }} />
          <stop offset="62%" style={{ stopColor: 'color-mix(in srgb, var(--tint) 70%, #000)' }} />
          <stop offset="100%" style={{ stopColor: 'color-mix(in srgb, var(--tint) 35%, #000)' }} />
        </linearGradient>
        <mask id={`h${id}`}>
          <rect x="-200" y="-200" width="400" height="400" fill="#fff" />
          {holes.map((h, k) => (
            <circle key={k} cx={h.x} cy={h.y} r="47" fill="#000" />
          ))}
        </mask>
      </defs>
      <circle r="197" fill={`url(#m${id})`} mask={`url(#h${id})`} />
      {/* rims around the cut-outs and the edge */}
      {holes.map((h, k) => (
        <circle key={k} cx={h.x} cy={h.y} r="47" fill="none" stroke="rgba(255,255,255,.16)" strokeWidth="1.2" />
      ))}
      <circle r="194" fill="none" stroke="rgba(255,255,255,.22)" strokeWidth="1.2" />
      <circle r="186" fill="none" stroke="rgba(0,0,0,.25)" strokeWidth="2" />
      {/* bolts between the cut-outs */}
      {holes.map((h, k) => {
        const a = (k * Math.PI) / 3 - Math.PI / 2 + Math.PI / 6;
        return <circle key={k} cx={Math.cos(a) * 168} cy={Math.sin(a) * 168} r="3.2" fill="rgba(0,0,0,.35)" />;
      })}
    </svg>
  );
}

/** A dark reel half off the page edge with the chapter written up the side. */
function EdgeReel({ side, index, title, onClick }) {
  return (
    <button
      type="button"
      className={`edge edge--${side}`}
      onClick={onClick}
      aria-label={`${side === 'left' ? 'Previous' : 'Next'}: ${title}`}
    >
      <span className="edge__reel">
        <span className="reel__film" />
        <Reel className="reel__flange" />
      </span>
      <span className="edge__text" key={title}>
        {pad(index + 1)} — {title}
      </span>
      <span className="edge__tick" aria-hidden="true" />
      <Icon name={side === 'left' ? 'chevron-left' : 'chevron-right'} className="edge__arrow" />
    </button>
  );
}
