import { describe, expect, it } from 'vitest';
import { slideAt } from '../../src/world/led-wall';

describe('the slides of the LED wall', () => {
  it('stay for a while and then hand over to the next one', () => {
    expect(slideAt(1, false)).toEqual({ now: 0, next: 1, wipe: 0 });
    expect(slideAt(6.99, false).wipe).toBeGreaterThan(0.95);
    expect(slideAt(7, false)).toEqual({ now: 1, next: 2, wipe: 0 });
  });

  it('greet by day and by night in their own way', () => {
    expect(slideAt(29, false).now).toBe(4);
    expect(slideAt(29, true).now).toBe(5);
    expect(slideAt(35, true).now).toBe(0);
  });
});
