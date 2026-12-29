import type { Model } from './glb.mjs';

export function splitClose(model: Model): Model | null;
export function splitWalls(model: Model): Model | null;
export function splitSurfaces(model: Model, wanted: Set<string>): Model | null;
export function splitTall(model: Model, eye: number[]): Model | null;
export function placesOnly(model: Model): void;
export function boundsOf(model: Model): { min: number[]; max: number[] };
