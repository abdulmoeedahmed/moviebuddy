import { useEffect, useState } from 'react';

/** Seconds remaining until `isoDeadline` (0 when passed); ticks every second. */
export default function useCountdown(isoDeadline) {
  const calc = () => (isoDeadline ? Math.max(0, Math.round((new Date(isoDeadline) - Date.now()) / 1000)) : 0);
  const [seconds, setSeconds] = useState(calc);

  useEffect(() => {
    setSeconds(calc());
    if (!isoDeadline) return undefined;
    const timer = setInterval(() => setSeconds(calc()), 1000);
    return () => clearInterval(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [isoDeadline]);

  return seconds;
}
