import { useCallback, useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import Icon from './Icon.jsx';
import { showsApi } from '../api/moviebuddy.js';
import { formatDuration } from '../utils/format.js';
import './HeroBanner.css';

/**
 * Home hero, in the style of a record shop: the selected film is a big record
 * in the centre (its colours set the mood, its title sits on the label), the
 * previous and next films peek in from the edges, film details sit bottom
 * left, the lowest ticket price and "Book tickets" bottom right, and a row of
 * colour dots along the bottom picks a film. No posters.
 * `children` renders in a slim strip under the stage (the home page puts search there).
 */

/** Disc colours per film: [deep, mid, light highlight, label]. */
const PALETTES = {
  clayface: ['#3d0a10', '#b3202b', '#e9b9a0', '#2e7d96'],
  'drummer-boy': ['#3a2410', '#b8742c', '#f1d6a3', '#1f3a5f'],
  'ghost-school': ['#1d2733', '#5f7f99', '#e4e1d8', '#ff5b1f'],
  hope: ['#05201f', '#14706a', '#a6e3d4', '#ff5b1f'],
  'street-fighter': ['#4a1204', '#ff5b1f', '#ffd27a', '#161616'],
  'the-cat-in-the-hat': ['#5b0d12', '#d8262f', '#f6efe4', '#3a8fd6'],
};
/** Fallback by first genre for films without their own palette. */
const GENRE_PALETTES = {
  Horror: ['#2a070b', '#8f1b24', '#d9a48f', '#2e7d96'],
  Thriller: ['#14181f', '#4b5563', '#cfd4dc', '#ff5b1f'],
  Action: ['#3d1004', '#e2511a', '#ffc97a', '#161616'],
  Drama: ['#2b1d12', '#9b6a3c', '#ecd8b8', '#1f3a5f'],
  Comedy: ['#4a3a05', '#e0b422', '#fff1b8', '#d8262f'],
  Animation: ['#0d2b4d', '#2f7fd1', '#cfe6ff', '#ff5b1f'],
  Family: ['#0d2b4d', '#2f7fd1', '#cfe6ff', '#ff5b1f'],
  'Sci-Fi': ['#05201f', '#14706a', '#a6e3d4', '#ff5b1f'],
  Romance: ['#3d0a1f', '#c2416b', '#f6c9d6', '#1f3a5f'],
};
const DEFAULT_PALETTE = ['#1f1f1f', '#ff5b1f', '#ffc2a3', '#161616'];

/** A one-line hook per film (our own words), shown in italics under the record. */
const HOOKS = {
  clayface: 'A face that was never his, and a city that will not forget it.',
  'drummer-boy': 'One boy, one drum, and a war that needed a heartbeat.',
  'ghost-school': 'An empty classroom, a curious girl, and the rumours that keep it empty.',
  hope: 'Something has come out of the forest, and the town is not ready.',
  'street-fighter': 'Old rivals, one tournament, and nobody walks away clean.',
  'the-cat-in-the-hat': 'A rainy afternoon, two bored kids, and one very tall hat.',
};

const paletteFor = (m) => PALETTES[m.slug] ?? GENRE_PALETTES[m.genres?.[0]] ?? DEFAULT_PALETTE;
const hookFor = (m) =>
  HOOKS[m.slug] ?? m.tagline ?? (m.synopsis ? `${m.synopsis.split(/(?<=[.!?])\s/)[0]}` : 'Now showing in Karachi.');
const pad = (n) => String(n).padStart(2, '0');

/** Title size on the label: long titles and long words get smaller. */
function titleScale(title) {
  const words = title.split(/\s+/);
  const longest = Math.max(...words.map((w) => w.length));
  return Math.min(0.2, 1.15 / longest, 2.3 / title.length);
}

export default function HeroBanner({ movies, onBook, children }) {
  // Films with a real poster first (they are the ones people know), release order otherwise
  const films = [...movies].sort((a, b) => Boolean(b.poster) - Boolean(a.poster)).slice(0, 8);
  const n = films.length;
  const [sel, setSel] = useState(0);
  const film = films[sel] ?? films[0];

  const go = useCallback((i) => setSel(((i % n) + n) % n), [n]);
  const prev = films[(sel - 1 + n) % n];
  const next = films[(sel + 1) % n];

  // Lowest ticket price, number of shows and cinemas for the selected film (cached)
  const [info, setInfo] = useState({});
  useEffect(() => {
    if (!film || info[film.slug]) return undefined;
    let alive = true;
    showsApi
      .list({ movie: film.slug, page_size: 100 })
      .then((page) => {
        if (!alive) return;
        const prices = page.items.map((s) => s.base_price).filter((p) => p != null);
        setInfo((old) => ({
          ...old,
          [film.slug]: {
            from: prices.length ? Math.min(...prices) : null,
            shows: page.total ?? page.items.length,
            cinemas: new Set(page.items.map((s) => s.cinema?.id)).size,
          },
        }));
      })
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, [film, info]);

  // Left / right arrow keys switch films (not while typing in a field)
  useEffect(() => {
    const onKey = (e) => {
      if (e.target.closest?.('input, textarea, select, [contenteditable]')) return;
      if (e.key === 'ArrowLeft') go(sel - 1);
      if (e.key === 'ArrowRight') go(sel + 1);
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, [go, sel]);

  // Swipe on touch screens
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

  if (!film) return null;
  const facts = info[film.slug];
  const [, mid] = paletteFor(film);

  return (
    <section className="hero" id="top" aria-label="Now showing" style={{ '--mood': mid }}>
      <div className="hero__main">
        <p className="hero__eyebrow">
          <span className="hero__dot" aria-hidden="true" /> Now showing · Karachi
        </p>

        {/* previous / next films peeking in from the edges */}
        {n > 1 && (
          <>
            <EdgeDisc side="left" film={prev} index={(sel - 1 + n) % n} onClick={() => go(sel - 1)} />
            <EdgeDisc side="right" film={next} index={(sel + 1) % n} onClick={() => go(sel + 1)} />
          </>
        )}

        {/* the records: all stacked, the selected one shown */}
        <div className="hero__stage" onPointerDown={onPointerDown} onPointerUp={onPointerUp}>
          {films.map((m, i) => {
            const [deep, mood, light, label] = paletteFor(m);
            return (
              <div
                key={m.slug}
                className={`disc ${i === sel ? 'is-active' : ''}`}
                aria-hidden={i !== sel}
                style={{ '--deep': deep, '--mid': mood, '--light': light, '--label': label }}
              >
                <div className="disc__vinyl" />
              </div>
            );
          })}
          <Link
            to={`/movies/${film.slug}`}
            className="disc__label"
            style={{ '--label': paletteFor(film)[3], '--t': titleScale(film.title) }}
            aria-label={`${film.title}: details and showtimes`}
          >
            <span className="disc__label-in" key={film.slug}>
              <span className="disc__no">Nº {sel + 1}</span>
              <span className="disc__title">{film.title}</span>
              <span className="disc__hole" aria-hidden="true" />
            </span>
          </Link>
        </div>

        {/* film details, like the "notes" of a perfume */}
        <dl className="hero__notes" key={`notes-${film.slug}`}>
          <dt className="hero__notes-head">Details</dt>
          <dd />
          <dt>Genre</dt>
          <dd>{film.genres.join(', ') || 'Feature film'}</dd>
          {film.director && (
            <>
              <dt>Director</dt>
              <dd>{film.director}</dd>
            </>
          )}
          {film.cast.length > 0 && (
            <>
              <dt>Starring</dt>
              <dd>{film.cast.slice(0, 2).join(', ')}</dd>
            </>
          )}
        </dl>

        {/* price and booking, like "€140 / Add to bag" */}
        <div className="hero__buy" key={`buy-${film.slug}`}>
          <p className="hero__buy-meta">
            {film.language} · {formatDuration(film.duration)}
            {film.certificate ? ` · ${film.certificate}` : ''}
          </p>
          <p className="hero__price">
            {facts?.from != null ? (
              <>
                <span>From</span> Rs {Math.round(facts.from).toLocaleString('en-PK')}
              </>
            ) : (
              <span className="hero__price-wait">&nbsp;</span>
            )}
          </p>
          {facts && facts.shows > 0 && (
            <p className="hero__buy-meta">
              {facts.shows} shows · {facts.cinemas} {facts.cinemas === 1 ? 'cinema' : 'cinemas'}
            </p>
          )}
          <button type="button" className="hero__book" onClick={() => onBook?.(film)}>
            Book tickets <span aria-hidden="true">→</span>
          </button>
        </div>

        {/* bottom row: counter, the film's hook, colour dots */}
        <p className="hero__count">
          {pad(sel + 1)} / {pad(n)}
        </p>
        <p className="hero__hook" key={`hook-${film.slug}`}>
          {hookFor(film)}
        </p>
        <div className="hero__dots" role="tablist" aria-label="Choose a film">
          {films.map((m, i) => (
            <button
              key={m.slug}
              type="button"
              role="tab"
              aria-selected={i === sel}
              aria-label={m.title}
              title={m.title}
              className={`hero__dot-btn ${i === sel ? 'is-active' : ''}`}
              style={{ '--c': paletteFor(m)[1] }}
              onClick={() => go(i)}
            />
          ))}
        </div>
      </div>

      {children && <div className="hero__search container">{children}</div>}
    </section>
  );
}

/** A dark record half off the page edge with its title written up the side. */
function EdgeDisc({ side, film, index, onClick }) {
  return (
    <button
      type="button"
      className={`edge edge--${side}`}
      onClick={onClick}
      aria-label={`${side === 'left' ? 'Previous' : 'Next'} film: ${film.title}`}
    >
      <span className="edge__disc" />
      <span className="edge__text" key={film.slug}>
        {pad(index + 1)} — {film.title}
      </span>
      <span className="edge__tick" aria-hidden="true" />
      <Icon name={side === 'left' ? 'chevron-left' : 'chevron-right'} className="edge__arrow" />
    </button>
  );
}
