import { useCallback, useState } from 'react';

const KEY = 'moviebuddy.area';

function read() {
  try {
    return localStorage.getItem(KEY) ?? '';
  } catch {
    return '';
  }
}

/**
 * The Karachi area the visitor last picked ('' = all areas), remembered in this
 * browser so cinema lists and showtimes open on it next time.
 */
export default function usePreferredArea() {
  const [area, setAreaState] = useState(read);
  const setArea = useCallback((value) => {
    setAreaState(value);
    try {
      if (value) localStorage.setItem(KEY, value);
      else localStorage.removeItem(KEY);
    } catch {
      /* storage unavailable - choice lasts for this page only */
    }
  }, []);
  return [area, setArea];
}
