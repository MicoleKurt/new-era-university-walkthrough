export type Vec3 = [number, number, number];
export type Vec2 = [number, number];
export type CharacterId = 'student_f' | 'student_m';

export interface Stop {
  id: string;
  title: string;
  subtitle: string;
  body: string;
  position: Vec3;
  radius: number;
  camera: { position: Vec3; target: Vec3 };
  sourced: boolean;
  source: string | null;
}

export interface NpcSpec {
  model: CharacterId;
  path: Vec3[];
  speed: number;
  tint: number;
}

export interface CampusMap {
  bounds: [number, number, number, number];
  buildings: { name: string; polygon: Vec2[] }[];
  paths: Vec2[][];
}

/** An extra GLB placed in the world, such as a building interior. */
export interface PlacedModel {
  url: string;
  position: Vec3;
  yaw: number;
}

export interface InteriorLight {
  position: Vec3;
  color: string;
  intensity: number;
  distance: number;
}

/** A box in which exposure, environment and lights blend to indoor values. */
export interface Interior {
  name: string;
  min: Vec3;
  max: Vec3;
  exposure: number;
  envIntensity: number;
  lights: InteriorLight[];
}

export interface CampusData {
  spawn: { position: Vec3; yaw: number };
  stops: Stop[];
  /** [x, y, z, yaw, scale] per instance, keyed by prop node name. */
  instances: Record<string, [number, number, number, number, number][]>;
  npcs: NpcSpec[];
  models: PlacedModel[];
  interiors: Interior[];
  map: CampusMap;
}

export type TimeOfDay = 'morning' | 'golden' | 'night';
export type QualityLevel = 'low' | 'medium' | 'high';
export type QualityChoice = QualityLevel | 'auto';
/** `start`: choosing a character. `walk`: free walk. `tour`: guided tour owns the camera. */
export type Mode = 'start' | 'walk' | 'tour';
