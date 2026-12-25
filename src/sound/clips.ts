// Written by the script that cuts the recordings (see NOTICE.md). Moments and lengths are in seconds.

export const LOOPS = {
  motorcycle: { file: 'motorcycle.mp3', start: 0.1, length: 5.0 },
  car: { file: 'car.mp3', start: 0.1, length: 6.0 },
  speaker: { file: 'speaker.mp3', start: 0.1, length: 24.0 },
  talk: { file: 'talk.mp3', start: 0.1, length: 18.0 },
  sizzle: { file: 'sizzle.mp3', start: 0.1, length: 11.0 },
  air: { file: 'air.mp3', start: 0.1, length: 10.0 },
  night: { file: 'night.mp3', start: 0.1, length: 18.0 },
  leaves: { file: 'leaves.mp3', start: 0.1, length: 14.0 },
  avenue: { file: 'avenue.mp3', start: 0.1, length: 20.0 },
  jeepney: { file: 'jeepney.mp3', start: 0.1, length: 6.0 },
} as const;
export type LoopName = keyof typeof LOOPS;

export type ShotName =
  | 'concrete' | 'paver' | 'tile' | 'grass' | 'serve' | 'dig' | 'set' | 'bounce' | 'squeak' | 'whistle' | 'horn' | 'plate' | 'applause' | 'cheer' | 'sparrow' | 'bulbul' | 'dove';

/** Where the variants of each short sound begin, and how long they are. */
export const SHOTS: Record<ShotName, { file: string; at: [number, number][] }> = {
  concrete: { file: 'steps.mp3', at: [[0.2, 0.36], [0.64, 0.36], [1.08, 0.36], [1.52, 0.36], [1.96, 0.36], [2.4, 0.36]] },
  paver: { file: 'steps.mp3', at: [[2.84, 0.36], [3.28, 0.36], [3.72, 0.36], [4.16, 0.36], [4.6, 0.36], [5.04, 0.36]] },
  tile: { file: 'steps.mp3', at: [[5.48, 0.36], [5.92, 0.36], [6.36, 0.36], [6.8, 0.36], [7.24, 0.36], [7.68, 0.36]] },
  grass: { file: 'steps.mp3', at: [[8.12, 0.42], [8.62, 0.42], [9.12, 0.42], [9.62, 0.42], [10.12, 0.42], [10.62, 0.42]] },
  serve: { file: 'court.mp3', at: [[0.2, 0.42], [0.7, 0.42], [1.2, 0.42], [1.7, 0.42]] },
  dig: { file: 'court.mp3', at: [[2.2, 0.42], [2.7, 0.42], [3.2, 0.42], [3.7, 0.42]] },
  set: { file: 'court.mp3', at: [[4.2, 0.42], [4.7, 0.42], [5.2, 0.42], [5.7, 0.42]] },
  bounce: { file: 'court.mp3', at: [[6.2, 0.42], [6.7, 0.42], [7.2, 0.42]] },
  squeak: { file: 'court.mp3', at: [[7.7, 0.436], [8.216, 0.5092], [8.8053, 0.4913], [9.3765, 0.4562], [9.9128, 0.4475], [10.4403, 0.463]] },
  whistle: { file: 'court.mp3', at: [[10.9832, 1.2002], [12.2634, 1.2772]] },
  horn: { file: 'court.mp3', at: [[13.6206, 1.25], [14.9506, 1.29], [16.3206, 1.2], [17.6006, 1.72]] },
  plate: { file: 'plates.mp3', at: [[0.2, 0.16], [0.44, 0.45], [0.97, 0.55], [1.6, 0.4], [2.08, 0.4], [2.56, 0.4], [3.04, 0.4], [3.52, 0.4]] },
  applause: { file: 'applause.mp3', at: [[0.2, 5.5], [5.78, 4.9]] },
  cheer: { file: 'cheer.mp3', at: [[0.2, 3.0]] },
  sparrow: { file: 'sparrows.mp3', at: [[0.2, 1.4114], [1.6914, 1.6943], [3.4657, 1.283], [4.8286, 1.0226], [5.9313, 1.2837], [7.295, 1.7549], [9.1298, 1.7128], [10.9226, 1.7833]] },
  bulbul: { file: 'bulbul.mp3', at: [[0.2, 1.2956], [1.5756, 1.5777], [3.2334, 1.3583]] },
  dove: { file: 'dove.mp3', at: [[0.2, 1.3245], [1.6045, 2.0312]] },
};

/** Pieces of music, in the order in which they follow each other. */
export const MUSIC = ['music-1.mp3', 'music-2.mp3', 'music-3.mp3'] as const;
