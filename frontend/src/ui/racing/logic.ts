export interface Point {
  readonly x: number;
  readonly y: number;
}

export interface CarSpec {
  readonly id: string;
  readonly name: string;
  readonly color: string;
  readonly accent: string;
  readonly maxSpeed: number;
  readonly acceleration: number;
  readonly turnRate: number;
}

export interface TrackSpec {
  readonly id: string;
  readonly name: string;
  readonly points: readonly Point[];
}

export interface RaceInput {
  readonly forward: boolean;
  readonly backward: boolean;
  readonly left: boolean;
  readonly right: boolean;
}

export interface RaceState {
  readonly car: CarSpec;
  readonly track: TrackSpec;
  readonly x: number;
  readonly y: number;
  readonly angle: number;
  readonly speed: number;
  readonly nextPoint: number;
  readonly finished: boolean;
}

export const RACING_WIDTH = 960;
export const RACING_HEIGHT = 540;
export const CHECKPOINT_RADIUS = 58;

export const CARS: readonly CarSpec[] = [
  {
    id: 'nova',
    name: 'NOVA',
    color: '#ef4444',
    accent: '#ffb4a8',
    maxSpeed: 310,
    acceleration: 230,
    turnRate: 2.4,
  },
  {
    id: 'vector',
    name: 'VECTOR',
    color: '#3b82f6',
    accent: '#bfdbfe',
    maxSpeed: 350,
    acceleration: 190,
    turnRate: 2,
  },
];

export const TRACKS: readonly TrackSpec[] = [
  {
    id: 'industry',
    name: 'INDUSTRY',
    points: [
      { x: 80, y: 420 },
      { x: 160, y: 130 },
      { x: 430, y: 90 },
      { x: 820, y: 150 },
      { x: 860, y: 390 },
      { x: 570, y: 460 },
      { x: 250, y: 400 },
      { x: 80, y: 420 },
    ],
  },
  {
    id: 'velocity',
    name: 'VELOCITY',
    points: [
      { x: 90, y: 270 },
      { x: 230, y: 90 },
      { x: 690, y: 80 },
      { x: 870, y: 250 },
      { x: 760, y: 450 },
      { x: 390, y: 470 },
      { x: 160, y: 390 },
      { x: 90, y: 270 },
    ],
  },
];

export function createRaceState(car: CarSpec, track: TrackSpec): RaceState {
  const start = track.points[0];
  const next = track.points[1] ?? start;
  return {
    car,
    track,
    x: start.x,
    y: start.y,
    angle: Math.atan2(next.y - start.y, next.x - start.x),
    speed: 0,
    nextPoint: 1,
    finished: track.points.length < 2,
  };
}

export function updateRace(
  state: RaceState,
  input: RaceInput,
  deltaSeconds: number,
): RaceState {
  if (state.finished) return state;

  const dt = clamp(deltaSeconds, 0, 0.05);
  const direction = Number(input.forward) - Number(input.backward);
  let speed = state.speed + direction * state.car.acceleration * dt;

  if (direction === 0) {
    speed *= Math.pow(0.94, dt * 60);
  }

  speed = clamp(speed, -state.car.maxSpeed * 0.35, state.car.maxSpeed);

  const steering = Number(input.left) - Number(input.right);
  const speedFactor = Math.min(1, Math.abs(speed) / 80);
  const angle = state.angle
    + steering * state.car.turnRate * dt * speedFactor * (speed < 0 ? -1 : 1);

  const next: RaceState = {
    ...state,
    x: clamp(state.x + Math.cos(angle) * speed * dt, 24, RACING_WIDTH - 24),
    y: clamp(state.y + Math.sin(angle) * speed * dt, 24, RACING_HEIGHT - 24),
    angle,
    speed,
  };

  const nextPoint = advanceCheckpoints(next);
  return {
    ...next,
    nextPoint,
    finished: nextPoint >= state.track.points.length,
  };
}

export function getNextPoint(state: RaceState): Point | null {
  return state.track.points[state.nextPoint] ?? null;
}

export function formatTime(seconds: number): string {
  const totalMs = Math.max(0, Math.round(seconds * 1000));
  const minutes = Math.floor(totalMs / 60000);
  const secs = Math.floor((totalMs % 60000) / 1000);
  const ms = totalMs % 1000;
  return `${String(minutes).padStart(2, '0')}:${String(secs).padStart(2, '0')}.${String(ms).padStart(3, '0')}`;
}

function advanceCheckpoints(state: RaceState): number {
  let nextPoint = state.nextPoint;

  while (nextPoint < state.track.points.length) {
    const target = state.track.points[nextPoint];
    const distance = Math.hypot(state.x - target.x, state.y - target.y);
    if (distance > CHECKPOINT_RADIUS) break;
    nextPoint += 1;
  }

  return nextPoint;
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}
