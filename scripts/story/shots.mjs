/** Single views to look around with: [x, y, z, x, y, z of what is looked at, angle from top to bottom]. */
const view = (time, camera, more = {}) => ({ time, camera: [camera], before: 1, ...more });
export const VIEWS = {
  g1: view('morning', [5.3, 3.6, 187, -10.85, 6.2, 178.2, 62]), g2: view('morning', [2, 3.6, 188.5, -7, 5.6, 176, 66]), g3: view('morning', [14, 3.8, 190, -4, 6, 174, 66]),
  w1: view('morning', [10.5, 1.2, 100, 10.5, 0.7, 80, 60]), w2: view('morning', [10.5, 3.3, 140, 10.6, 2.2, 120, 60]), w3: view('morning', [6, 1.0, 92, 11, 0.8, 75, 60]),
  r1: view('morning', [8, 0.3, 52, 0, 5, 20, 66]), r2: view('morning', [-9, 0.3, 50, -2, 5, 20, 66]), r3: view('morning', [0, 1.5, 32, -1, 7, 10, 70]), r4: view('morning', [12, 0.3, 40, -4, 6, 20, 66]),
  m1: view('morning', [-14, 1.6, 24, 0, 7.5, 0, 70]), m2: view('morning', [0, 1.7, 26, 0, 7.5, 0, 72]), m3: view('morning', [0, 2.2, 20, 0, 8, 0, 76]), m4: view('morning', [11, 1.7, 22, 0, 7, 0, 70]),
  s1: view('morning', [11, 1.6, 21, 5.9, 1.2, 17, 50]), s2: view('morning', [-22, 1.0, 17, -5, 1.5, 15, 55]), s3: view('morning', [3, 1.7, 21, 5.9, 1.2, 16, 55]),
  c1: view('morning', [-15, 0.5, -29, -45, 4, -18, 70]), c2: view('morning', [-20, 0.5, -20, -50, 5, -24, 72]), c3: view('morning', [-58, 0.5, -28, -30, 5, -18, 72]),
  v1: view('morning', [-97, 0.4, -53, -76, 1.2, -62, 60]), v2: view('morning', [-92, 0.3, -56, -76, 1.3, -62, 60]), v3: view('morning', [-68.5, 0.4, -57, -84, 1.2, -62, 60]), v4: view('morning', [-80, 0.3, -54, -81, 1, -66, 66]),
  f1: view('morning', [-186, 1.6, -129, -186, 2.2, -108, 60]), f2: view('morning', [-176, 1.7, -127, -187, 2, -108, 60]), f3: view('morning', [-200, 1.8, -130, -184, 2.2, -108, 60]),
  u1: view('morning', [-127, 6.4, 187.9, -119, 6.4, 175, 66]), u2: view('morning', [-120, 6.3, 186, -125.5, 5.9, 179, 60]), u3: view('morning', [-119, 6.3, 180, -125, 5.9, 181, 56]), u4: view('morning', [-131, 6.4, 187, -125, 6.2, 178, 64]),
  h1: view('morning', [-96.75, 6.3, 143.5, -96.95, 5.85, 130, 62]), h2: view('morning', [-96.8, 6.5, 147, -97, 6, 130, 66]), h3: view('morning', [-92, 6.3, 140, -98, 5.7, 125, 60]),
  a1: view('morning', [0.7, -85.71, -11, 0, -88.7, -29, 62]), a2: view('morning', [-5, -87.8, -12, 1, -88.7, -28, 62]), a3: view('morning', [0, -87.5, -16, 2, -88.3, -28, 60]),
  l1: view('golden', [-189, 5.45, 88, -184.5, 11, 66, 74]), l2: view('golden', [-178, 5.4, 96, -185, 12, 66, 70]), l3: view('golden', [-200, 5.4, 96, -185, 12, 66, 70]), l4: view('golden', [-185, 5.4, 104, -185, 13, 66, 66]),
  n1: view('night', [0, 1.7, 26, 0, 7.5, 0, 72]), n2: view('night', [-14, 1.6, 24, 0, 7.5, 0, 70]), n3: view('night', [2, 0.3, 50, 0, 6, 10, 66]),
  q1: view('morning', [6, 3.6, 187, -8, 5.6, 176, 66], { ground: 'rain' }), q2: view('morning', [8, 0.3, 52, 0, 4, 20, 66], { ground: 'rain' }), q3: view('morning', [-22, 1.2, 17, -5, 2.5, 13, 60], { ground: 'rain' }), q4: view('golden', [0, 1.7, 26, 0, 6.5, 0, 72], { ground: 'rain' }),
};

/*
 * The film: 60 seconds are 34 half bars of the music, and every cut falls on one. "halves" says how many a shot lasts.
 * camera: where it stands, what it looks at and the angle from top to bottom, from the first to the last moment. walkers: how far a student has
 * come on the way round (campus.json, npcs) when the shot begins; numbers 17, 20, 22, 25 and 27 lead small groups in front of the Main Building.
 * events: the moment of an event, in its own seconds. led: the moment of the LED wall, where 0 begins the first slide.
 * People stay 3 metres or more from the lens, seen from behind or from the side.
 */
const HALVES = 34, FRAMES = 1800;
const apart = { 20: 60, 22: 90, 25: 120, 27: 140 };
const plan = [
  { id: 'gate', halves: 4, time: 'morning', led: 0, camera: [[3.4, 3.55, 185.0, -10.6, 6.9, 178.3, 62], [0.9, 3.6, 183.7, -10.75, 6.75, 178.25, 58]] },
  { id: 'walk', halves: 3, time: 'morning', walk: 1.9, soft: 0.1, hand: 0.6, walkers: { ...apart, 17: 162.4 },
    camera: [[-31.9, 0.12, 17.0, -20, 1.35, 14.6, 58], [-25.4, 0.32, 17.0, -12, 2.2, 13.6, 58]] },
  { id: 'flags', halves: 3, time: 'morning', walkers: { ...apart, 17: 10 }, camera: [[-10.4, 0.35, 50.2, -1.6, 6.3, 20, 58], [-6.6, 1.25, 49.6, -0.6, 6.5, 20, 57]] },
  { id: 'plaza', halves: 2, time: 'morning', walkers: { ...apart, 17: 14 }, camera: [[11.9, 1.6, 21.3, 5.7, 1.45, 16.6, 54], [10.9, 1.58, 22.0, 5.6, 1.5, 16.6, 53]] },
  { id: 'hero', halves: 3, time: 'morning', walkers: { 17: 189.5, 20: 11, 22: 60, 25: 90, 27: 165 }, camera: [[0.9, 1.65, 22.2, 0.1, 7.4, 0, 73], [0, 2.5, 19.6, 0, 8.0, 0, 74]] },
  { id: 'courtyard', halves: 2, time: 'morning', camera: [[-15, 0.45, -29, -45, 7.5, -19, 72], [-18, 0.75, -28.2, -47, 7.8, -19, 72]] },
  { id: 'volleyball', halves: 3, time: 'morning', events: { volleyball: 9.1 }, camera: [[-68.6, 0.45, -56.9, -82, 1.7, -61, 56], [-69.7, 0.3, -57.6, -82, 1.6, -61, 54]] },
  { id: 'field', halves: 2, time: 'morning', events: { program: 12 }, camera: [[-177, 1.7, -129.6, -186.5, 2.6, -108, 58], [-178.6, 3.5, -128.6, -186.8, 2.9, -108, 57]] },
  { id: 'grill', halves: 2, time: 'morning', camera: [[-122.9, 6.35, 187.4, -124.0, 6.2, 177, 62], [-121.6, 6.3, 186.2, -124.2, 6.15, 177, 60]] },
  { id: 'forum', halves: 2, time: 'morning', events: { forum: 30.2 }, camera: [[0.5, -85.6, -10.6, 0.1, -88.4, -29, 60], [0.2, -86.4, -13.4, 0.1, -88.3, -29, 60]] },
  { id: 'rain', halves: 2, time: 'morning', ground: 'rain', walkers: { 3: 12, 17: 15.5, 20: 9.5, 22: 60, 25: 90, 27: 186 }, camera: [[-23.2, 0.45, 17.7, -6, 2.5, 13.6, 56], [-22.2, 0.5, 17.9, -6, 2.5, 13.6, 56]] },
  { id: 'lokal', halves: 2, time: 'golden', ground: 'wet', camera: [[-179.2, 5.5, 91.5, -185.6, 12.6, 66, 68], [-180.6, 5.9, 89.2, -185.6, 13.0, 66, 68]] },
  { id: 'night', halves: 4, time: 'night', walkers: { 17: 189, 20: 30, 22: 60, 25: 90, 27: 150 }, camera: [[-3.2, 1.7, 19.6, -0.2, 8.4, 0, 74], [-0.6, 2.2, 22.4, 0, 9.5, 0, 74]] },
];
let half = 0;
export const SHOTS = plan.map((shot) => {
  const first = Math.round((half * FRAMES) / HALVES);
  half += shot.halves;
  const frames = Math.round((half * FRAMES) / HALVES) - first;
  return { ...shot, first, frames, seconds: frames / 30 };
});
