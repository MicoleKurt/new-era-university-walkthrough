import type { EventPerson } from '../types';

/** Looks that stand for a role: players, sellers and the cook. They and whoever plays stay where they are. */
export const ROLES = new Set(['f8', 'm8', 'm9', 'm10', 'f11', 'f12', 'm12']);
/** People further apart than this are not compared by anybody. */
const REACH = 4;

/**
 * Lets people of one event trade places until nobody has a double next to them. How many there are of each look stays the same, and
 * so does what is done at each place. The same list always gives the same answer.
 */
export function mingle(people: readonly EventPerson[]): EventPerson[] {
  const out = people.map((p) => ({ ...p }));
  const free = out.map((p) => !ROLES.has(p.model) && !p.acts.some(([, act]) => act.startsWith('Volley')));
  const near = out.map((p, i) =>
    out.flatMap((q, j) => {
      const d = Math.hypot(p.position[0] - q.position[0], (p.position[1] - q.position[1]) * 2, p.position[2] - q.position[2]);
      return i !== j && d < REACH ? [{ j, weight: 1 / (0.2 + d * d) }] : [];
    }),
  );
  /** How badly a look fits a place. `but`: somebody who is about to leave. */
  const clash = (i: number, model: string, but: number): number =>
    near[i].reduce((sum, { j, weight }) => (j !== but && out[j].model === model ? sum + weight : sum), 0);
  for (let pass = 0; pass < 4; pass++) {
    let moved = false;
    for (let i = 0; i < out.length; i++) {
      const own = free[i] ? clash(i, out[i].model, -1) : 0;
      if (own === 0) continue;
      let best = -1;
      let gain = 1e-6;
      for (let j = 0; j < out.length; j++) {
        if (!free[j] || out[j].model === out[i].model || out[j].model[0] !== out[i].model[0]) continue;
        const better = own + clash(j, out[j].model, -1) - clash(i, out[j].model, j) - clash(j, out[i].model, i);
        if (better > gain) {
          gain = better;
          best = j;
        }
      }
      if (best < 0) continue;
      const [a, b] = [out[i], out[best]];
      [a.model, b.model] = [b.model, a.model];
      [a.tint, b.tint] = [b.tint, a.tint];
      moved = true;
    }
    if (!moved) break;
  }
  return out;
}
