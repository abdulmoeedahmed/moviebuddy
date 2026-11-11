import Reveal from './Reveal.jsx';
import './Founders.css';

/**
 * Meet the founders: two cut-out portraits (transparent WebP, no frame) at
 * either end, with the story between them.
 * Photos: frontend/public/founders/ayan.webp and moeed.webp.
 */
const AYAN = {
  name: 'Ayan Siddiqui',
  role: 'Co-founder',
  bio: 'Booking engine, database and the algorithms that sell every seat exactly once.',
  photo: '/founders/ayan.webp',
  width: 760,
  height: 945,
};
const MOEED = {
  name: 'Abdul Moeed',
  role: 'Co-founder',
  bio: 'Interface, live seat maps, wallet payments and the cloud behind the site.',
  photo: '/founders/moeed.webp',
  width: 366,
  height: 408,
};

export default function Founders() {
  return (
    <div className="founders">
      <Founder person={AYAN} side="left" />

      <Reveal className="founders__story" delay={120}>
        <p className="founders__eyebrow">The story</p>
        <p className="founders__lead">
          We wanted booking a movie in Karachi to be as easy as watching one.
        </p>
        <p className="founders__text">
          MovieBuddy started as our engineering project at FAST-NUCES Karachi. It puts the
          city's cinemas, showtimes and real seat maps in one place. We design, build and run
          all of it ourselves, from the database to the seat you tap.
        </p>
      </Reveal>

      <Founder person={MOEED} side="right" />
    </div>
  );
}

function Founder({ person, side }) {
  return (
    <Reveal as="figure" className={`founder founder--${side}`} delay={side === 'left' ? 0 : 200}>
      <div className="founder__portrait">
        <img
          className="founder__photo"
          src={person.photo}
          alt={`Portrait of ${person.name}`}
          width={person.width}
          height={person.height}
          decoding="async"
        />
      </div>
      <figcaption className="founder__caption">
        <span className="founder__role">{person.role}</span>
        <span className="founder__name">{person.name}</span>
        <span className="founder__bio">{person.bio}</span>
      </figcaption>
    </Reveal>
  );
}
