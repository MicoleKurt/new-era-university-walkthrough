export type Vec3 = [number, number, number];
export type Vec2 = [number, number];
export type CharacterId = 'student_f' | 'student_m';

/**
 * A path-traced picture of a stop, taken from its camera position: all directions in one map, and a sharper picture of the
 * main view on top of it.
 */
export interface StopRender {
  around: string;
  front: string;
  /** Half width and half height of the main view at distance 1. */
  tan: Vec2;
  /** Light = -ln(1 - code^2.2) / k. */
  k: number;
}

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
  render: StopRender | null;
}

export interface NpcSpec {
  /** A person in the crowd file, such as "f2", or one of the two main students. */
  model: string;
  /** A loop, or a single point for someone who stands. */
  path: Vec3[];
  speed: number;
  tint: number;
  /** Where someone who stands looks. */
  yaw: number;
  /** Metres along the path at the start. Without it, students who share a path are spread over it. */
  start?: number;
  /** Walks together with an earlier student of the list: metres to the left of that student and metres behind. */
  with?: { index: number; left: number; behind: number };
}

export interface CampusMap {
  bounds: [number, number, number, number];
  buildings: { name: string; polygon: Vec2[] }[];
  paths: Vec2[][];
  /** Filled shapes under the buildings, in drawing order. */
  areas: { kind: 'lawn' | 'road' | 'walk' | 'lot'; polygon: Vec2[]; holes: Vec2[][] }[];
}

/** An extra GLB placed in the world, such as a building interior. */
export interface PlacedModel {
  url: string;
  position: Vec3;
  yaw: number;
  scale: Vec3 | null;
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

/** A staircase that takes the visitor to another floor. */
export interface Portal {
  position: Vec3;
  radius: number;
  label: string;
  to: { position: Vec3; yaw: number };
}

/** Which files hold the light that Blender traced. See world/baked-light.ts. */
export interface LightFiles {
  /** Group of meshes -> file name without ending, in public/light. `ground` is seen from above. */
  maps: Record<string, string>;
  /** The ground map covers minX, minZ, maxX, maxZ. */
  bounds: [number, number, number, number];
  /** Light = value^2 * scale, as the radiance of a white wall. */
  scale: number;
  /** Groups of meshes inside rooms, whose light does not follow the time of day. */
  indoor: string[];
}

/** Somebody who takes part in an event. */
export interface EventPerson {
  model: string;
  position: Vec3;
  yaw: number;
  /** What they do: mostly the first, now and then one of the others. */
  clips: string[];
  /** What they do at fixed moments, in seconds since the event began. */
  acts: [number, string][];
  /** Colour of the T-shirt or jersey, where the model allows one. */
  tint: string | null;
}

/** Something that goes on at school, over and over. */
export interface CampusEvent {
  id: string;
  /** Seconds until it starts again. */
  period: number;
  people: EventPerson[];
  /** Every contact of the ball: moment, x, y, z. Empty when there is no ball. */
  ball: [number, number, number, number][];
}

/** x, y, z, yaw, scale, and for vehicles the slope of the road along x and z. */
export type Placement = [number, number, number, number, number, number?, number?];

export interface CampusData {
  spawn: { position: Vec3; yaw: number };
  stops: Stop[];
  /** [x, y, z, yaw, scale] per instance, keyed by prop node name. */
  instances: Record<string, Placement[]>;
  npcs: NpcSpec[];
  models: PlacedModel[];
  interiors: Interior[];
  /** Lamps under open roofs that burn at night, besides the street lamps, which bring their own light. */
  lamps: InteriorLight[];
  map: CampusMap;
  portals: Portal[];
  light: LightFiles | null;
  /** Groups of fine parts and how far away they are still drawn, in metres. */
  detail: Record<string, number>;
  /** Further parts of the campus with their light maps, loaded in this order after the visitor can start walking. */
  later: { model: string; maps: string[] }[];
  /** A short film of the campus, or null. */
  film: string | null;
  /** Models with lighter students, one mesh Crowd_<name> for each. Without them the two main students stand in. */
  crowd: string[];
  events: CampusEvent[];
  /** What drives on the roads, see world/traffic.ts. */
  traffic: import('./world/traffic').TrafficData | null;
}

export type TimeOfDay = 'morning' | 'golden' | 'night';
export type Ground = 'dry' | 'wet' | 'rain';
export type QualityLevel = 'low' | 'medium' | 'high';
export type QualityChoice = QualityLevel | 'auto';
/** `start`: choosing a character. `walk`: free walk. `tour`: guided tour owns the camera. */
export type Mode = 'start' | 'walk' | 'tour';
