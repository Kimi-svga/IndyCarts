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
  readonly brakeForce: number;
  readonly turnRate: number;
  readonly wheelbase: number;
  readonly maxSteerAngle: number;
  readonly drag: number;
  readonly downforce: number;
  readonly grip: number;
}

export interface TrackSpec {
  readonly id: string;
  readonly name: string;
  readonly points: readonly Point[];
}

export type TransmissionType = 'automatic' | 'manual';

export interface RaceInput {
  readonly forward: boolean;
  readonly backward: boolean;
  readonly left: boolean;
  readonly right: boolean;
  readonly handbrake: boolean;
  readonly steer?: number;
  readonly shift?: -1 | 0 | 1;
}

export interface RaceState {
  readonly car: CarSpec;
  readonly track: TrackSpec;
  readonly x: number;
  readonly y: number;
  readonly angle: number;
  readonly vx: number;
  readonly vy: number;
  readonly speed: number;
  readonly nextPoint: number;
  readonly lap: number;
  readonly totalLaps: number;
  readonly finished: boolean;
  readonly onTrack: boolean;
  readonly offTrackTime: number;
  readonly penaltySeconds: number;
  readonly penalties: number;
  readonly transmission: TransmissionType;
  readonly gear: number;
  readonly rpm: number;
  readonly shiftCooldown: number;
}

export interface TrackProjection {
  readonly x: number;
  readonly y: number;
  readonly distance: number;
  readonly segment: number;
}

export const RACING_WIDTH = 960;
export const RACING_HEIGHT = 540;
export const CHECKPOINT_RADIUS = 58;
export const TRACK_HALF_WIDTH = 36;
export const TRACK_HARD_LIMIT = 82;
export const FIXED_TIME_STEP = 1 / 60;
export const RACE_LAPS = 3;
export const RESET_PENALTY_SECONDS = 3;
export const STEERING_SPEED_REFERENCE = 100;
export const GEAR_COUNT = 6;
export const IDLE_RPM = 900;
export const MAX_RPM = 9000;
export const SHIFT_UP_RPM = 7800;
export const SHIFT_DOWN_RPM = 3200;
export const SPEED_TO_KMH = 1;
const GEAR_TOP_SPEED = [0.22, 0.36, 0.52, 0.68, 0.84, 1] as const;
const GEAR_TORQUE = [1.25, 1.12, 1, 0.9, 0.8, 0.72] as const;

export const CARS: readonly CarSpec[] = [
  {
    id: 'nova',
    name: 'NOVA',
    color: '#ef4444',
    accent: '#ffb4a8',
    maxSpeed: 330,
    acceleration: 260,
    brakeForce: 430,
    turnRate: 2.35,
    wheelbase: 14,
    maxSteerAngle: 0.42,
    drag: 0.00075,
    downforce: 0.000018,
    grip: 14,
  },
  {
    id: 'vector',
    name: 'VECTOR',
    color: '#3b82f6',
    accent: '#bfdbfe',
    maxSpeed: 350,
    acceleration: 250,
    brakeForce: 400,
    turnRate: 2.05,
    wheelbase: 14.5,
    maxSteerAngle: 0.4,
    drag: 0.00065,
    downforce: 0.000024,
    grip: 16,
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

export function createRaceState(
  car: CarSpec,
  track: TrackSpec,
  totalLaps = RACE_LAPS,
  gridSlot = 0,
  transmission: TransmissionType = 'automatic',
): RaceState {
  const start = track.points[0];
  const next = track.points[1] ?? start;
  const angle = Math.atan2(next.y - start.y, next.x - start.x);
  const forwardX = Math.cos(angle);
  const forwardY = Math.sin(angle);
  const sideX = -forwardY;
  const sideY = forwardX;
  const previous = track.points[track.points.length - 2] ?? start;
  const incomingAngle = Math.hypot(start.x - previous.x, start.y - previous.y) < 0.01
    ? angle
    : Math.atan2(start.y - previous.y, start.x - previous.x);
  const row = Math.floor(gridSlot / 2);
  const side = gridSlot === 0 ? 0 : (gridSlot % 2 === 0 ? 1 : -1) * (18 + row * 6);
  const behind = gridSlot === 0 ? 0 : 20 + row * 26;

  return {
    car,
    track,
    x: start.x + sideX * side - Math.cos(incomingAngle) * behind,
    y: start.y + sideY * side - Math.sin(incomingAngle) * behind,
    angle,
    vx: 0,
    vy: 0,
    speed: 0,
    nextPoint: 1,
    lap: 1,
    totalLaps: Math.max(1, Math.floor(totalLaps)),
    finished: track.points.length < 2,
    onTrack: true,
    offTrackTime: 0,
    penaltySeconds: 0,
    penalties: 0,
    transmission,
    gear: 1,
    rpm: IDLE_RPM,
    shiftCooldown: 0,
  };
}

export function createBotCar(index: number): CarSpec {
  const base = CARS[index % CARS.length];
  const colors = ['#f97316', '#8b5cf6', '#22c55e'];
  return {
    ...base,
    id: `bot-${index + 1}`,
    name: `BOT ${index + 1}`,
    color: colors[index % colors.length],
    accent: '#fafafa',
    maxSpeed: base.maxSpeed * (0.94 + index * 0.025),
  };
}

export function getRpm(
  speed: number,
  car: CarSpec,
  gear: number,
  throttle = false,
): number {
  const gearIndex = Math.min(GEAR_COUNT, Math.max(1, Math.round(gear))) - 1;
  const topSpeed = car.maxSpeed * GEAR_TOP_SPEED[gearIndex];
  const ratio = clamp(Math.abs(speed) / Math.max(topSpeed, 1), 0, 1);
  const launchRpm = throttle && Math.abs(speed) < 5
    ? 1800 * (1 - Math.abs(speed) / 5)
    : 0;
  return Math.round(clamp(
    IDLE_RPM + ratio * (MAX_RPM - IDLE_RPM) + launchRpm,
    IDLE_RPM,
    MAX_RPM,
  ));
}

export function getGearLabel(state: RaceState): string {
  const forwardSpeed = state.vx * Math.cos(state.angle) + state.vy * Math.sin(state.angle);
  if (forwardSpeed < -1) return 'R';
  if (state.speed < 0.5) return 'N';
  return String(state.gear);
}

function updateTransmission(
  state: RaceState,
  input: RaceInput,
  forwardSpeed: number,
  dt: number,
): { gear: number; rpm: number; shiftCooldown: number } {
  let gear = state.gear;
  let shiftCooldown = Math.max(0, state.shiftCooldown - dt);
  const throttle = input.forward && !input.backward;
  if (forwardSpeed < -1 && gear !== 1) {
    gear = 1;
    shiftCooldown = 0.2;
  }
  let rpm = getRpm(forwardSpeed, state.car, gear, throttle);

  if (shiftCooldown <= 0) {
    if (state.transmission === 'automatic') {
      if (rpm >= SHIFT_UP_RPM && gear < GEAR_COUNT) {
        gear += 1;
        shiftCooldown = 0.3;
      } else if (rpm <= SHIFT_DOWN_RPM && gear > 1) {
        gear -= 1;
        shiftCooldown = 0.3;
      }
    } else if (input.shift === 1 && gear < GEAR_COUNT) {
      gear += 1;
      shiftCooldown = 0.18;
    } else if (input.shift === -1 && gear > 1) {
      gear -= 1;
      shiftCooldown = 0.18;
    }
  }

  rpm = getRpm(forwardSpeed, state.car, gear, throttle);
  return { gear, rpm, shiftCooldown };
}

export function updateRace(
  state: RaceState,
  input: RaceInput,
  deltaSeconds: number,
): RaceState {
  if (state.finished) return state;

  const dt = clamp(deltaSeconds, 0, 0.05);
  const cosine = Math.cos(state.angle);
  const sine = Math.sin(state.angle);
  const forwardSpeed = state.vx * cosine + state.vy * sine;
  const lateralSpeed = -state.vx * sine + state.vy * cosine;
  const speed = Math.hypot(state.vx, state.vy);
  const downforce = state.car.downforce * speed * speed;
  const speedRatio = clamp(forwardSpeed / state.car.maxSpeed, 0, 1);
  let transmission = updateTransmission(state, input, forwardSpeed, dt);
  const gearTorque = GEAR_TORQUE[transmission.gear - 1] ?? 1;
  const revLimiter = transmission.rpm >= MAX_RPM ? 0.12 : 1;

  let engine = 0;
  if (input.forward !== input.backward) {
    if (input.forward) {
      engine = state.car.acceleration * gearTorque * (1 - 0.35 * speedRatio) * revLimiter;
    } else if (forwardSpeed > 1) {
      engine = -state.car.brakeForce;
    } else {
      engine = -state.car.acceleration * 0.55;
    }
  }

  const drag = state.car.drag * forwardSpeed * Math.abs(forwardSpeed);
  const rollingResistance = forwardSpeed * 0.18;
  let nextForward = forwardSpeed + (engine - drag - rollingResistance) * dt;
  if (input.backward && forwardSpeed > 0 && nextForward < 0) nextForward = 0;
  nextForward = clamp(nextForward, -state.car.maxSpeed * 0.35, state.car.maxSpeed);

  const steering = input.steer === undefined || input.steer === 0
    ? Number(input.right) - Number(input.left)
    : clamp(input.steer, -1, 1);
  const steerAngle = steering * state.car.maxSteerAngle
    / (1 + Math.abs(forwardSpeed) / STEERING_SPEED_REFERENCE);
  const handbrakeSteer = input.handbrake ? 1.25 : 1;
  const yawRate = forwardSpeed / state.car.wheelbase
    * Math.tan(steerAngle * handbrakeSteer);
  const angle = state.angle + clamp(yawRate, -state.car.turnRate, state.car.turnRate) * dt;

  const nextCosine = Math.cos(angle);
  const nextSine = Math.sin(angle);
  const worldVx = cosine * nextForward - sine * lateralSpeed;
  const worldVy = sine * nextForward + cosine * lateralSpeed;
  const forwardInNewFrame = worldVx * nextCosine + worldVy * nextSine;
  const lateralInNewFrame = -worldVx * nextSine + worldVy * nextCosine;
  const grip = state.car.grip
    * (1 + Math.min(downforce, 4) * 0.35)
    * (input.handbrake ? 0.12 : 1);
  const nextLateral = lateralInNewFrame * Math.exp(-grip * dt);
  let vx = nextCosine * forwardInNewFrame - nextSine * nextLateral;
  let vy = nextSine * forwardInNewFrame + nextCosine * nextLateral;
  let x = state.x + vx * dt;
  let y = state.y + vy * dt;
  let angleAfterCollision = angle;
  let offTrackTime = state.offTrackTime;
  let penaltySeconds = state.penaltySeconds;
  let penalties = state.penalties;

  const projection = projectToTrack({ x, y }, state.track.points);
  const onTrack = projection.distance <= TRACK_HALF_WIDTH;

  if (!onTrack) {
    offTrackTime += dt;
    const offroadDrag = Math.exp(-2.8 * dt);
    vx *= offroadDrag;
    vy *= offroadDrag;
  } else {
    offTrackTime = Math.max(0, offTrackTime - dt * 2);
  }

  if (projection.distance > TRACK_HARD_LIMIT || offTrackTime > 2.5) {
    const reset = resetToCheckpoint({
      ...state,
      x,
      y,
      angle,
      vx,
      vy,
      speed: Math.hypot(vx, vy),
      onTrack,
      offTrackTime,
      penaltySeconds,
      penalties,
    });
    x = reset.x;
    y = reset.y;
    angleAfterCollision = reset.angle;
    vx = reset.vx;
    vy = reset.vy;
    offTrackTime = reset.offTrackTime;
    penaltySeconds = reset.penaltySeconds;
    penalties = reset.penalties;
    transmission = {
      gear: reset.gear,
      rpm: reset.rpm,
      shiftCooldown: reset.shiftCooldown,
    };
  }

  const next: RaceState = {
    ...state,
    x,
    y,
    angle: angleAfterCollision,
    vx,
    vy,
    speed: Math.hypot(vx, vy),
    onTrack: projection.distance <= TRACK_HALF_WIDTH || penalties > state.penalties,
    offTrackTime,
    penaltySeconds,
    penalties,
    gear: transmission.gear,
    rpm: transmission.rpm,
    shiftCooldown: transmission.shiftCooldown,
  };

  return advanceProgress(next);
}

export function resetToCheckpoint(state: RaceState): RaceState {
  if (state.finished) return state;
  const points = state.track.points;
  const lastIndex = Math.max(0, Math.min(state.nextPoint - 1, points.length - 1));
  const base = points[lastIndex] ?? points[0];
  const target = points[state.nextPoint] ?? points[1] ?? base;
  return {
    ...state,
    x: base.x,
    y: base.y,
    angle: Math.atan2(target.y - base.y, target.x - base.x),
    vx: 0,
    vy: 0,
    speed: 0,
    onTrack: true,
    offTrackTime: 0,
    penaltySeconds: state.penaltySeconds + RESET_PENALTY_SECONDS,
    penalties: state.penalties + 1,
    gear: 1,
    rpm: IDLE_RPM,
    shiftCooldown: 0,
  };
}

export function createBotInput(state: RaceState, skill = 0.88): RaceInput {
  const target = getNextPoint(state) ?? state.track.points[0];
  const desiredAngle = Math.atan2(target.y - state.y, target.x - state.x);
  const difference = normalizeAngle(desiredAngle - state.angle);
  const input = {
    forward: false,
    backward: false,
    left: false,
    right: false,
    handbrake: false,
  };

  if (difference > 0.06) input.right = true;
  if (difference < -0.06) input.left = true;

  const cosine = Math.cos(state.angle);
  const sine = Math.sin(state.angle);
  const forwardSpeed = state.vx * cosine + state.vy * sine;
  const turnPenalty = clamp(Math.abs(difference) / 1.2, 0, 1);
  const targetSpeed = state.car.maxSpeed * skill * (1 - turnPenalty * 0.58);

  if (forwardSpeed < targetSpeed) input.forward = true;
  if (forwardSpeed > targetSpeed * 1.12) input.backward = true;
  if (Math.abs(difference) > 1 && Math.abs(forwardSpeed) > 140) {
    input.handbrake = true;
  }
  if (!state.onTrack) {
    input.forward = false;
    input.handbrake = false;
  }

  return input;
}

export function getNextPoint(state: RaceState): Point | null {
  return state.track.points[state.nextPoint] ?? null;
}

export function getRaceProgress(state: RaceState): number {
  return (state.lap - 1) * state.track.points.length + state.nextPoint;
}

export function projectToTrack(point: Point, points: readonly Point[]): TrackProjection {
  let best: TrackProjection = {
    x: point.x,
    y: point.y,
    distance: Number.POSITIVE_INFINITY,
    segment: 0,
  };

  for (let index = 0; index < points.length - 1; index += 1) {
    const start = points[index];
    const end = points[index + 1];
    const dx = end.x - start.x;
    const dy = end.y - start.y;
    const lengthSquared = dx * dx + dy * dy;
    const t = lengthSquared === 0
      ? 0
      : clamp(((point.x - start.x) * dx + (point.y - start.y) * dy) / lengthSquared, 0, 1);
    const x = start.x + dx * t;
    const y = start.y + dy * t;
    const distance = Math.hypot(point.x - x, point.y - y);
    if (distance < best.distance) best = { x, y, distance, segment: index };
  }

  return best;
}

export function formatTime(seconds: number): string {
  const totalMs = Math.max(0, Math.round(seconds * 1000));
  const minutes = Math.floor(totalMs / 60000);
  const secs = Math.floor((totalMs % 60000) / 1000);
  const ms = totalMs % 1000;
  return `${String(minutes).padStart(2, '0')}:${String(secs).padStart(2, '0')}.${String(ms).padStart(3, '0')}`;
}

function advanceProgress(state: RaceState): RaceState {
  let nextPoint = state.nextPoint;
  let lap = state.lap;
  let finished = state.finished;
  let guard = 0;

  while (nextPoint < state.track.points.length && guard < state.track.points.length * 2) {
    const target = state.track.points[nextPoint];
    const distance = Math.hypot(state.x - target.x, state.y - target.y);
    if (distance > CHECKPOINT_RADIUS) break;
    nextPoint += 1;
    guard += 1;

    if (nextPoint >= state.track.points.length) {
      if (lap < state.totalLaps) {
        lap += 1;
        nextPoint = 1;
      } else {
        finished = true;
      }
    }
  }

  return { ...state, nextPoint, lap, finished };
}

function normalizeAngle(angle: number): number {
  return Math.atan2(Math.sin(angle), Math.cos(angle));
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}
