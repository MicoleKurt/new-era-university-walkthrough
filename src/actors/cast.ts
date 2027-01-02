import type { EventPerson } from '../types';
import { ROLES } from './mingle';

/*
 * Few bodies, many people: everybody at an event may wear the head of another look, so that twenty looks make some two hundred people.
 * Heads of the same sex stand on the same neck. What still differs, the tone of the skin, is evened out in the shader.
 */

/** Mean colour of the skin on the hands of each look, in linear light. The heads of their files are of the same tone. */
export const TONES: Record<string, [number, number, number]> = {
  f2: [0.231, 0.133, 0.076], f3: [0.392, 0.246, 0.156], f4: [0.376, 0.235, 0.147], f5: [0.283, 0.165, 0.095], f6: [0.356, 0.216, 0.136], f7: [0.366, 0.227, 0.141],
  f8: [0.332, 0.202, 0.122], f9: [0.216, 0.127, 0.072], f10: [0.275, 0.159, 0.091], f11: [0.209, 0.12, 0.067], f12: [0.296, 0.175, 0.102],
  m2: [0.22, 0.125, 0.072], m3: [0.381, 0.238, 0.15], m4: [0.392, 0.242, 0.156], m5: [0.299, 0.173, 0.101], m6: [0.27, 0.156, 0.089], m7: [0.348, 0.207, 0.127],
  m8: [0.268, 0.161, 0.092], m9: [0.288, 0.167, 0.097], m10: [0.371, 0.227, 0.141], m11: [0.275, 0.165, 0.091], m12: [0.314, 0.184, 0.109],
};
/** Looks that share a file. The heads of all files go onto the bodies of the first one, those of the others stay among themselves, which saves draw calls. */
const FILES = ['f2 f3 f4 f5', 'f6 f7 f8 f9', 'f10 f11 f12', 'm2 m3 m4 m5', 'm6 m7 m8 m9', 'm10 m11 m12'].map((names) => names.split(' '));
/** He has one body and one head of his own. */
const ALONE = 'm12';
/** People further apart than this are not compared by anybody. */
const REACH = 7;

/** Heads that glasses were made for. On others the arms would end in the air. */
const WEARS = new Set(['f6', 'm4', 'm11']);

/** The look whose head somebody has. */
export interface Actor extends EventPerson {
  head: string;
  glasses: boolean;
}

/** Heads that fit a body. */
export function headsFor(model: string): string[] {
  const file = FILES.findIndex((names) => names.includes(model));
  if (file < 0 || model === ALONE) return [model];
  const pool = file % 3 === 0 ? FILES.slice(file, file + 3).flat() : FILES[file];
  return pool.filter((name) => name !== ALONE);
}

/** Gives heads to the people of one event, the same ones every time, so that two with the same face sit far apart. */
export function cast(people: readonly EventPerson[], salt = 0): Actor[] {
  const pools = people.map((p) => (ROLES.has(p.model) || p.acts.some(([, act]) => act.startsWith('Volley')) ? [p.model] : headsFor(p.model)));
  const near = people.map((p, i) =>
    people.flatMap((q, j) => {
      const d = Math.hypot(p.position[0] - q.position[0], (p.position[1] - q.position[1]) * 2, p.position[2] - q.position[2]);
      return i !== j && d < REACH ? [{ j, weight: 1 / (0.15 + d * d) }] : [];
    }),
  );
  const heads: (string | null)[] = pools.map((pool) => (pool.length === 1 ? pool[0] : null));
  const used = new Map<string, number>();
  const count = (head: string, by: number): void => void used.set(head, (used.get(head) ?? 0) + by);
  heads.forEach((head) => head && count(head, 1));
  const chance = (i: number, k: number): number => {
    const v = Math.sin((i + salt * 57) * 12.9898 + k * 78.233) * 43758.5453;
    return v - Math.floor(v);
  };
  for (let pass = 0; pass < 3; pass++) {
    people.forEach((_, i) => {
      if (pools[i].length === 1) return;
      const old = heads[i];
      if (old) count(old, -1);
      let best = pools[i][0];
      let least = Infinity;
      pools[i].forEach((head, k) => {
        const cost = near[i].reduce((sum, { j, weight }) => (heads[j] === head ? sum + weight : sum), 0) + (used.get(head) ?? 0) * 0.03 + chance(i, k) * 0.05;
        if (cost >= least) return;
        least = cost;
        best = head;
      });
      heads[i] = best;
      count(best, 1);
    });
  }
  return people.map((p, i) => ({ ...p, head: heads[i] ?? p.model, glasses: WEARS.has(heads[i] ?? p.model) && chance(i, 41) < 0.8 }));
}
