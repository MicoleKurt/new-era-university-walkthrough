// Writes the list of jobs for the runners from ask.json: {"look":"ends"|"film","shots":["all"] or ids,"jobs":how many,"size":[w,h],...}
import { readFileSync } from 'node:fs';
import { SHOTS, VIEWS } from './shots.mjs';

const { shots: asked = [], jobs: count = 20, pieces = {}, fetch, extra = [], ...rest } = JSON.parse(readFileSync(new URL('ask.json', import.meta.url), 'utf8'));
const ids = asked.flatMap((a) => (a === 'all' ? SHOTS.map((s) => s.id) : a === 'views' ? Object.keys(VIEWS) : [a]));
let jobs;
if (rest.look === 'film') {
  // One job for a shot, or more where `pieces` says so: {"hero": 2}.
  jobs = ids.flatMap((id) => {
    const total = Math.round(SHOTS.find((s) => s.id === id).seconds * (rest.fps ?? 30));
    const n = pieces[id] ?? pieces.all ?? 1;
    return Array.from({ length: n }, (_, k) => ({ ...rest, name: n > 1 ? `${id}-${k}` : id, shots: [id], ...(n > 1 && { slice: [Math.round((k * total) / n), Math.round(((k + 1) * total) / n)] }) }));
  });
} else {
  const n = Math.min(count, ids.length);
  jobs = Array.from({ length: n }, (_, k) => ({ ...rest, name: `look-${k}`, shots: ids.filter((_, i) => i % n === k) }));
}
jobs.push(...extra);
if (fetch) console.log(`run=${fetch}`); // Only brings back what an earlier run made.
console.log(`jobs=${JSON.stringify(jobs)}`);
