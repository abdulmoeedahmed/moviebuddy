import { useState } from 'react';
import Reveal from './Reveal.jsx';
import './Founders.css';

/**
 * The people behind MovieBuddy. To use a real photo, put it in
 * frontend/public/founders/ and set `photo: '/founders/<file>.jpg'`.
 * Until then (or if the image fails to load) a monogram frame is shown.
 */
const FOUNDERS = [
  {
    name: 'Ayan Siddiqui',
    role: 'Co-founder',
    bio: 'Builds across the stack, from the booking engine and database to the screens you tap.',
    photo: '/founders/ayan.jpg',
  },
  {
    name: 'Abdul Moeed',
    role: 'Co-founder',
    bio: 'Shapes how MovieBuddy looks and works, from live seat maps to payments and deployment.',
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
    <Reveal as="article" className="founder" delay={index * 120}>
      <div className={`founder__frame ${showPhoto ? 'has-photo' : ''}`}>
        {showPhoto ? (
          <img
            className="founder__photo"
            src={founder.photo}
            alt={founder.name}
            loading="lazy"
            onError={() => setPhotoFailed(true)}
          />
        ) : (
          <span className="founder__monogram" aria-hidden="true">{initials(founder.name)}</span>
        )}
        <span className="founder__tag" aria-hidden="true">({String(index + 1).padStart(2, '0')})</span>
        <span className="founder__strip" aria-hidden="true">MovieBuddy · Karachi</span>
      </div>

      <div className="founder__body">
        <p className="founder__role">{founder.role}</p>
        <h3 className="founder__name">{founder.name}</h3>
        <p className="founder__bio">{founder.bio}</p>
        <p className="founder__meta">BS Electrical Engineering · FAST-NUCES Karachi</p>
      </div>
    </Reveal>
  );
}
