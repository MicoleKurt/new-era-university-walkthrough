/** Single views to look around with: [x, y, z, x, y, z of what is looked at, angle from top to bottom]. */
const view = (time, camera, more = {}) => ({ time, camera: [camera], ...more });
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
export const SHOTS = [];
