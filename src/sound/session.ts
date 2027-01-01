/*
 * What an iPhone needs before a page may be heard. Its ring switch silences Web Audio, because Safari counts that as the sound of an
 * ordinary page. A page that says it plays media is heard like a film or a song, whatever the switch says.
 */

interface AudioSessionLike {
  type: string;
}

/** A second of silence, as a file in the address itself. */
export function silence(rate = 8000): string {
  const bytes = new Uint8Array(44 + rate);
  const view = new DataView(bytes.buffer);
  const text = (at: number, s: string): void => [...s].forEach((c, i) => view.setUint8(at + i, c.charCodeAt(0)));
  text(0, 'RIFF');
  view.setUint32(4, 36 + rate, true);
  text(8, 'WAVEfmt ');
  view.setUint32(16, 16, true);
  view.setUint16(20, 1, true);
  view.setUint16(22, 1, true);
  view.setUint32(24, rate, true);
  view.setUint32(28, rate, true);
  view.setUint16(32, 1, true);
  view.setUint16(34, 8, true);
  text(36, 'data');
  view.setUint32(40, rate, true);
  bytes.fill(128, 44); // 8 bits have their zero in the middle.
  let raw = '';
  for (const b of bytes) raw += String.fromCharCode(b);
  return `data:audio/wav;base64,${btoa(raw)}`;
}

const isApplePhone = (): boolean => /iP(hone|ad|od)/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);

/** Tells the device that this page plays sound on purpose. */
export class Session {
  private element: HTMLAudioElement | null = null;

  /** Call this from a tap when the sound goes on, and at any time when it goes off. */
  play(on: boolean): void {
    if (typeof navigator === 'undefined') return;
    const session = (navigator as Navigator & { audioSession?: AudioSessionLike }).audioSession;
    if (session) {
      try {
        // Off, the music of other apps may go on beside the page.
        const type = on ? 'playback' : 'auto';
        if (session.type !== type) session.type = type;
      } catch {
        // The sound then follows the ring switch.
      }
      return;
    }
    // Before Safari 16.4 only an element that plays has this effect. It plays silence.
    if (!on) {
      this.element?.pause();
      return;
    }
    if (!isApplePhone()) return;
    if (!this.element) {
      this.element = new Audio(silence());
      this.element.loop = true;
      this.element.setAttribute('x-webkit-airplay', 'deny');
    }
    if (this.element.paused) void this.element.play().catch(() => undefined);
  }
}
