const PREFIX = 'neu-walk:';

/** localStorage that never throws: private mode, blocked cookies and full quotas fall back to `fallback`. */
export function load<T>(key: string, fallback: T, valid: (v: unknown) => v is T): T {
  try {
    const raw = localStorage.getItem(PREFIX + key);
    if (raw === null) return fallback;
    const value: unknown = JSON.parse(raw);
    return valid(value) ? value : fallback;
  } catch {
    return fallback;
  }
}

export function save(key: string, value: unknown): void {
  try {
    localStorage.setItem(PREFIX + key, JSON.stringify(value));
  } catch {
    // Progress is a convenience. Losing it must not interrupt the walk.
  }
}

const PLACE = `${PREFIX}place`;

/** Remembers x, y, z and yaw for the next time this tab loads the page. */
export function leavePlace(place: [number, number, number, number]): void {
  try {
    sessionStorage.setItem(PLACE, JSON.stringify(place));
  } catch {
    // Then the walk starts at the gate.
  }
}

/** The place that was left, once. */
export function takePlace(): [number, number, number, number] | null {
  try {
    const place: unknown = JSON.parse(sessionStorage.getItem(PLACE) ?? 'null');
    sessionStorage.removeItem(PLACE);
    return Array.isArray(place) && place.length === 4 && place.every(Number.isFinite) ? (place as [number, number, number, number]) : null;
  } catch {
    return null;
  }
}

export const isStringArray = (v: unknown): v is string[] => Array.isArray(v) && v.every((x) => typeof x === 'string');
export const isOneOf =
  <T extends string>(...options: T[]) =>
  (v: unknown): v is T =>
    options.includes(v as T);
