import { useState } from 'react';
import Reveal from './Reveal.jsx';
import './Founders.css';

/**
 * The people behind MovieBuddy: tall low-key portraits, then role, name, bio.
 * Photos live in frontend/public/founders/ (600 x 800): cut out of their
 * original backgrounds and placed on the page colour, black and white.
 * If a photo is missing, a monogram is shown in its place.
 */
const FOUNDERS = [
  {
    name: 'Ayan Siddiqui',
    role: 'Co-founder',
    bio: 'An electrical engineering student at FAST-NUCES Karachi who builds across the stack: the booking engine, the PostgreSQL database and the algorithms that make sure every seat is sold exactly once.',
    photo: '/founders/ayan.jpg',
  },
  {
    name: 'Abdul Moeed',
    role: 'Co-founder',
    bio: 'An electrical engineering student at FAST-NUCES Karachi focused on how MovieBuddy looks and runs: the interface, live seat maps, wallet payments and the cloud deployment behind the site.',
    photo: '/founders/moeed.jpg',
  },
];

const initials = (name) => name.split(' ').map((w) => w[0]).join('').slice(0, 2).toUpperCase();

export default function Founders() {
  return (
    <div className="founders">
      {FOUNDERS.map((f, i) => (
        <FounderCard key={f.name} founder={f} index={i} />
      ))}
    </div>
  );
}

function FounderCard({ founder, index }) {
  const [photoFailed, setPhotoFailed] = useState(false);
  const showPhoto = founder.photo && !photoFailed;

  return (
    <Reveal as="article" className="founder" delay={index * 140}>
      <div className="founder__frame">
        {showPhoto ? (
          <img
            className="founder__photo"
            src={founder.photo}
            alt={`Portrait of ${founder.name}`}
            width="600"
            height="800"
            loading="lazy"
            onError={() => setPhotoFailed(true)}
          />
        ) : (
          <span className="founder__monogram" aria-hidden="true">{initials(founder.name)}</span>
        )}
      </div>

      <div className="founder__body">
        <p className="founder__role">{founder.role}</p>
        <h3 className="founder__name">{founder.name}</h3>
        <p className="founder__bio">{founder.bio}</p>
      </div>
    </Reveal>
  );
}
