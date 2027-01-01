import { Vector3 } from 'three';
import type { App } from './app';
import type { CharacterId, QualityChoice, TimeOfDay } from './types';

/** `window.__walk`: read-outs and shortcuts for tests and for tuning in the console. */
function createDebug(app: App) {
  return {
    get mode() {
      return app.mode;
    },
    get paused() {
      return app.paused;
    },
    get position() {
      return app.mover.position.toArray();
    },
    get yaw() {
      return app.mover.yaw;
    },
    get speed() {
      return app.mover.speed;
    },
    get grounded() {
      return app.mover.grounded;
    },
    get camera() {
      return app.camera.position.toArray();
    },
    /** Compass direction of the view, in radians. */
    get look() {
      return app.camera.rotation.reorder('YXZ').y;
    },
    get cameraDistance() {
      return app.cameraDistance;
    },
    get interior() {
      return app.campus.interiors.current?.name ?? null;
    },
    /** Extra models, such as interiors, that are drawn at the moment. */
    get placedVisible() {
      return app.campus.culler.visibleCount;
    },
    get discovered() {
      return app.discovered;
    },
    get tour() {
      const { index, paused, travelling, stop } = app.tour;
      return { index, paused, travelling, stop: stop?.id ?? null };
    },
    /** How far the traced picture of a stop covers the live view, 0 to 1. */
    get still() {
      return app.still.opacity;
    },
    get time() {
      return app.environment.time;
    },
    get quality() {
      return app.tuning;
    },
    get fps() {
      return app.fps;
    },
    get complete() {
      return app.complete;
    },
    get packed() {
      return app.packed;
    },
    get info() {
      const { render, memory, programs } = app.pipeline.renderer.info;
      return { calls: render.calls, triangles: render.triangles, ...memory, programs: programs?.length ?? 0 };
    },
    teleport: (x: number, y: number, z: number, yaw?: number) => app.teleport(x, y, z, yaw),
    setTime: (time: TimeOfDay, instant = true) => app.setTime(time, instant),
    setQuality: (quality: QualityChoice) => app.setQuality(quality),
    setCharacter: (id: CharacterId) => app.chooseCharacter(id),
    /** Runs the simulation for some seconds at 60 steps a second, whatever the drawing speed. */
    advance: (seconds: number) => {
      for (let t = 0; t < seconds; t += 1 / 60) app.advance(1 / 60);
    },
    /** Stops or resumes the frame loop, so `advance` alone moves time. */
    freeze: (on: boolean) => (on ? app.stop() : app.run()),
    draw: () => app.draw(),
    photograph: (x: number, y: number, z: number, tx: number, ty: number, tz: number, fov = 50) =>
      app.photograph(new Vector3(x, y, z), new Vector3(tx, ty, tz), fov),
    dispose: () => app.dispose(),
  };
}

export type WalkDebug = ReturnType<typeof createDebug>;

export function exposeDebug(app: App): void {
  window.__walk = createDebug(app);
  if (import.meta.env.DEV) Object.assign(window, { __app: app });
}

declare global {
  interface Window {
    __walk?: WalkDebug;
  }
}
