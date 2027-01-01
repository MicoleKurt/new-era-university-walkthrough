import { isOneOf, load } from './storage';
import type { Ground, QualityLevel, TimeOfDay } from '../types';

const params = new URLSearchParams(location.search);
const pick = <T extends string>(name: string, options: readonly T[]): T | null => {
  const value = params.get(name) as T | null;
  return value !== null && options.includes(value) ? value : null;
};

/** Test assets are served by the dev and preview servers only. In a real build the switch is off. */
const fixturesAllowed = import.meta.env.DEV || import.meta.env.MODE === 'fixture';

export const PARAMS = {
  assetBase: fixturesAllowed && params.get('fixture') === '1' ? './__fixtures__/' : './',
  quality: pick<QualityLevel>('quality', ['low', 'medium', 'high']),
  time: pick<TimeOfDay>('time', ['morning', 'golden', 'night']),
  /** Numbers about the speed in a corner. */
  stats: params.get('stats') === '1',
  ground: pick<Ground>('ground', ['dry', 'wet', 'rain']),
};

/** The time of day that the walk begins at. */
export const firstTime = (): TimeOfDay => PARAMS.time ?? load('time', 'morning', isOneOf('morning', 'golden', 'night'));
