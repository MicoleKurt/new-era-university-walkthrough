import { BoxGeometry, Group, Mesh, RGBA_ASTC_4x4_Format, RGBAFormat, type Texture, UnsignedByteType } from 'three';
import { describe, expect, it } from 'vitest';
import { Endings } from '../../src/core/endings';
import { Pace, pictureSize, sceneBytes } from '../../src/core/stats';
import { AutoQuality, firstStep, pictureBytes, settingsOf, sharpness, stepsFor, type Tuning } from '../../src/core/quality';

const MEDIUM: Tuning = { level: 'medium', scale: 1 };
const LOW: Tuning = { level: 'low', scale: 1 };
const IN_HAND: Tuning = { level: 'medium', scale: 0.72 };

/** Feeds frames until `seconds` have gone by. `cost`: what a frame takes at each tuning. Returns every tuning on the way. */
function walk(q: AutoQuality, seconds: number, cost: (t: Tuning, second: number) => number, loading = false): Tuning[] {
  const way = [q.tuning];
  for (let t = 0; t < seconds * 1000; ) {
    const ms = cost(q.tuning, t / 1000);
    t += ms;
    if (q.sample(ms, loading)) way.push(q.tuning);
  }
  return way;
}
const fixed = (ms: number) => () => ms;
/** A screen that shows a new picture 60 times a second, or every second, third ... time when drawing takes longer. */
const paced = (ms: number, rhythm = 1000 / 60): number => Math.ceil(ms / rhythm - 0.02) * rhythm;

describe('AutoQuality', () => {
  it('goes up on a fast device, and back when that step is too slow', () => {
    const q = new AutoQuality(MEDIUM);
    walk(q, 6.4, fixed(16));
    expect(q.tuning).toEqual({ level: 'medium', scale: 1, bridge: true });
    expect(q.next).toEqual({ level: 'high', scale: 0.75 });
    walk(q, 4.4, fixed(40));
    expect(q.tuning).toEqual(MEDIUM);
  });
  it('makes the picture finer before it puts more into it', () => {
    const q = new AutoQuality(firstStep({ gpu: 'Apple GPU', touch: true, strong: true }), 'small');
    expect(walk(q, 60, fixed(16.7)).map((t) => `${t.level} ${t.scale}${t.bridge ? ' +' : ''}`)).toEqual(['medium 0.72', 'medium 0.85', 'medium 1', 'medium 1 +']);
    expect(q.next).toBeNull();
  });
  it('reaches the same on a screen with 120 pictures a second', () => {
    const q = new AutoQuality(IN_HAND, 'small');
    walk(q, 60, fixed(8.33));
    expect(q.tuning.bridge).toBe(true);
  });
  it('stays modest after the page broke off for want of memory', () => {
    const q = new AutoQuality(LOW, 'careful');
    walk(q, 200, fixed(8.33));
    expect(q.tuning).toEqual(IN_HAND);
  });
  it('recovers after a slow start', () => {
    const q = new AutoQuality(MEDIUM);
    walk(q, 11, fixed(50));
    expect(q.tuning.level).toBe('low');
    walk(q, 100, fixed(16));
    expect(q.tuning).toEqual({ level: 'high', scale: 1 });
  });
  it('gives up no quality while the campus still loads, unless it hardly moves', () => {
    const q = new AutoQuality(MEDIUM);
    walk(q, 30, fixed(50), true);
    expect(q.tuning).toEqual(MEDIUM);
    walk(q, 22, fixed(200), true);
    expect(q.tuning).toEqual(IN_HAND);
  });
  it('lowers the picture when that helps', () => {
    const q = new AutoQuality(MEDIUM);
    walk(q, 90, (t) => (t.level === 'low' ? 30 : 45));
    expect(q.tuning).toEqual(LOW);
  });
  it('shows the best picture again when a plainer one is no faster, and leaves it at that', () => {
    const q = new AutoQuality(MEDIUM);
    const way = walk(q, 200, fixed(45));
    expect(q.tuning).toEqual(MEDIUM);
    expect(way.length).toBeLessThan(10);
  });
  it('is not moved by single long frames', () => {
    const q = new AutoQuality(MEDIUM);
    for (let i = 0; i < 300; i++) q.sample(i % 10 === 0 ? 200 : 24);
    expect(q.tuning).toEqual(MEDIUM);
  });

  it('keeps a phone smooth that has shown that it can be', () => {
    // Medium at full sharpness takes 26 milliseconds, a little less sharp 15.
    const q = new AutoQuality(IN_HAND, 'small');
    const cost = (t: Tuning): number => paced(t.level === 'low' ? 8 : 26 * t.scale ** 2);
    const way = walk(q, 600, cost);
    expect(cost(q.tuning)).toBeLessThan(17);
    // It tries the finer picture now and then, and more and more seldom.
    expect(way.filter((t) => t.scale === 1).length).toBeLessThanOrEqual(5);
  });
  it('steps down when the phone gets hot, and only tries again a few times', () => {
    const q = new AutoQuality(IN_HAND, 'small');
    walk(q, 60, (t) => paced(t.bridge ? 30 : 14 * t.scale ** 2));
    expect(q.tuning).toEqual(MEDIUM);
    const way = walk(q, 600, (t) => paced(25 * t.scale ** 2));
    expect(q.tuning.scale).toBeLessThan(1);
    expect(way.length).toBeLessThan(14);
  });
  it('does not take low power mode for a slow phone', () => {
    const q = new AutoQuality(IN_HAND, 'small');
    walk(q, 300, fixed(33.33));
    expect(q.tuning).toEqual(MEDIUM);
    // At twice the cost of what fits, it goes back.
    const weak = new AutoQuality(IN_HAND, 'small');
    walk(weak, 300, (t) => paced(44 * t.scale ** 2, 33.33));
    expect(weak.tuning).toEqual({ level: 'medium', scale: 0.85 });
  });
  it('keeps the picture when low power mode is switched on during the walk', () => {
    const q = new AutoQuality(IN_HAND, 'small');
    walk(q, 60, fixed(16.7));
    const before = q.tuning;
    const way = walk(q, 300, fixed(33.33));
    expect(q.tuning).toEqual(before);
    expect(way.length).toBeLessThan(7);
    walk(q, 10, fixed(16.7));
    expect(q.tuning).toEqual(before);
  });
  describe('on a laptop with an ordinary graphics chip', () => {
    const steps = stepsFor(1);
    const start = firstStep({ gpu: 'ANGLE (Intel, Intel(R) UHD Graphics 620 Direct3D11 vs_5_0 ps_5_0, D3D11)', touch: false }, steps);
    it('starts with every point of the screen', () => {
      expect(start).toEqual(MEDIUM);
      expect(firstStep({ gpu: 'ANGLE (AMD, AMD Radeon(TM) Graphics Direct3D11)', touch: false }, stepsFor(1.25))).toEqual(MEDIUM);
    });
    it('climbs without ever getting softer on the way', () => {
      const way = walk(new AutoQuality(start, 'large', steps), 60, fixed(16.7));
      expect(way.at(-1)).toEqual({ level: 'high', scale: 1 });
      expect(way.every((t) => t.scale === 1)).toBe(true);
    });
    it('uses the time that is left at 50 pictures a second', () => {
      const q = new AutoQuality(start, 'large', steps);
      walk(q, 60, (t) => (t.bridge ? 27 : t.level === 'high' ? 40 : 20));
      expect(q.tuning.bridge).toBe(true);
    });
    it('keeps the better picture at 30 pictures a second', () => {
      const q = new AutoQuality(start, 'large', steps);
      const way = walk(q, 120, (t, s) => (s < 20 ? 17 : t.level === 'high' ? 32 : 20));
      expect(way.at(-1)).toEqual({ level: 'high', scale: 1 });
    });
    it('comes back after another program was busy for minutes', () => {
      const q = new AutoQuality(start, 'large', steps);
      walk(q, 100, fixed(70));
      walk(q, 120, (t) => (t.level === 'low' ? 30 : 70));
      expect(q.tuning.level).toBe('low');
      walk(q, 1500, fixed(16.7));
      expect(q.tuning).toEqual({ level: 'high', scale: 1 });
    });
  });
  it('never swings for long, whatever a step costs', () => {
    for (let ms = 6; ms < 90; ms += 1.7) {
      for (const rhythm of [1000 / 120, 1000 / 60, 1000 / 30]) {
        for (const small of [true, false]) {
          const q = new AutoQuality(small ? IN_HAND : MEDIUM, small ? 'small' : 'large');
          const cost = (t: Tuning): number => paced(5 + (ms * t.scale ** 2 * { low: 0.5, medium: 1, high: 1.7 }[t.level]) * (t.bridge ? 1.3 : 1), rhythm);
          walk(q, 300, cost);
          expect(walk(q, 300, cost).length, `${ms} ${rhythm}`).toBeLessThanOrEqual(5);
        }
      }
    }
  });
});

describe('the first guess', () => {
  it('goes by the graphics chip', () => {
    expect(firstStep({ gpu: 'ANGLE (NVIDIA, NVIDIA GeForce RTX 3060)', touch: false })).toEqual({ level: 'high', scale: 1 });
    expect(firstStep({ gpu: 'ANGLE (Intel, Intel(R) UHD Graphics)', touch: false })).toEqual(MEDIUM);
    expect(firstStep({ gpu: 'Google SwiftShader', touch: false })).toEqual(LOW);
    expect(firstStep({ gpu: 'Apple GPU', touch: false })).toEqual(MEDIUM);
  });
  it('starts a phone plainly, and a newer iPhone a little above that', () => {
    expect(firstStep({ gpu: 'Apple GPU', touch: true })).toEqual(LOW);
    expect(firstStep({ gpu: 'Apple GPU', touch: true, strong: true })).toEqual(IN_HAND);
    expect(firstStep({ gpu: 'Google SwiftShader', touch: true, strong: true })).toEqual(LOW);
  });
});

describe('the memory for the picture', () => {
  const phones: [string, number, number, number][] = [
    ['iPhone SE', 375, 667, 2], ['iPhone', 390, 844, 3], ['iPhone Pro Max', 440, 956, 3], ['iPhone on its side', 844, 390, 3],
  ];
  const tablets: [string, number, number, number][] = [['iPad', 820, 1180, 2], ['iPad Pro', 1024, 1366, 2]];
  it.each([['phone', phones, 150], ['tablet', tablets, 300]] as const)('stays small on a %s, also where somebody asks for high', (kind, devices, most) => {
    for (const [name, w, h, dpr] of devices) {
      for (const tuning of [LOW, IN_HAND, MEDIUM, { ...MEDIUM, bridge: true }, { level: 'high', scale: 1 } as Tuning]) {
        const settings = settingsOf(tuning, true);
        const { screen, share } = sharpness(w, h, dpr, settings.pixelRatio, tuning.scale, kind);
        const canvas = w * h * screen ** 2;
        expect(pictureBytes(canvas, canvas * share ** 2, settings) / 1048576, `${name} ${tuning.level}`).toBeLessThan(most);
        expect(canvas).toBeLessThan(16.7e6); // More than that Safari refuses.
      }
    }
  });
  it('draws an iPhone as sharply as before', () => {
    const { screen, share } = sharpness(390, 844, 3, settingsOf(MEDIUM, true).pixelRatio, 1, 'phone');
    expect(screen).toBe(2);
    expect(share).toBeCloseTo(0.75);
  });
  it('leaves computers alone up to a screen of eight million points', () => {
    expect(sharpness(1440, 900, 2, 2, 1, 'computer')).toEqual({ screen: 2, share: 1 });
    expect(sharpness(3840, 2160, 2, 2, 1, 'computer').screen).toBeLessThan(1.01);
  });
});

describe('a visit that broke off', () => {
  const store = (): Pick<Storage, 'getItem' | 'setItem' | 'removeItem'> => {
    const kept = new Map<string, string>();
    return { getItem: (k) => kept.get(k) ?? null, setItem: (k, v) => void kept.set(k, v), removeItem: (k) => void kept.delete(k) };
  };
  it('is known at the next start', () => {
    const tab = store();
    expect(new Endings(tab).broken).toBe(0);
    expect(new Endings(tab).broken).toBe(1); // Nobody said goodbye.
  });
  it('is not taken for an ordinary end, or for one in the background', () => {
    const tab = store();
    new Endings(tab).inSight(false);
    const second = new Endings(tab);
    expect(second.broken).toBe(0);
    second.lost();
    second.inSight(false);
    expect(new Endings(tab).broken).toBe(1);
  });
  it('does without a place to keep notes', () => {
    expect(new Endings(null).broken).toBe(0);
  });
});

describe('the numbers in the corner', () => {
  it('know the size of a picture', () => {
    const t = { format: RGBAFormat, type: UnsignedByteType, generateMipmaps: true, image: { width: 512, height: 512 }, mipmaps: [] } as unknown as Texture;
    expect(pictureSize(t) / 1048576).toBeCloseTo(4 / 3);
    expect(pictureSize({ ...t, format: RGBA_ASTC_4x4_Format } as Texture) / 1048576).toBeCloseTo(1 / 3);
  });
  it('count shapes once, also those whose numbers were given away', () => {
    const geometry = new BoxGeometry();
    const { count } = geometry.getAttribute('position');
    const root = new Group().add(new Mesh(geometry), new Mesh(geometry));
    const all = count * (12 + 12 + 8) + 36 * 2;
    expect(sceneBytes(root).shapes).toBe(all);
    Object.assign(geometry.getAttribute('position'), { array: new Float32Array(0) });
    expect(sceneBytes(root).shapes).toBe(all);
  });
  it('tell the pace of the last seconds', () => {
    const pace = new Pace(1000);
    for (let t = 0; t < 5000; t += 20) pace.add(t, t === 2000 ? 300 : 20, 4);
    expect(pace.read).toEqual({ fps: 50, median: 20, slowest: 20, work: 4 });
  });
});
