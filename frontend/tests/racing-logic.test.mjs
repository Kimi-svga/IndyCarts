import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import ts from 'typescript';
import { CatmullRomCurve3, Vector3 } from 'three';

const source = await readFile(new URL('../src/ui/racing/logic.ts', import.meta.url), 'utf8');
const { outputText } = ts.transpileModule(source, {
  compilerOptions: {
    module: ts.ModuleKind.ES2022,
    target: ts.ScriptTarget.ES2022,
  },
});
const logic = await import(`data:text/javascript;base64,${Buffer.from(outputText).toString('base64')}`);
const {
  CARS,
  IDLE_RPM,
  MAX_RPM,
  createRaceState,
  getGearLabel,
  getRpm,
  getTrackCenterline,
  projectToTrack,
  resetToCheckpoint,
  TRACK_CURVE_TENSION,
  updateRace,
} = logic;

const track = {
  id: 'test-track',
  name: 'Test track',
  points: [
    { x: 100, y: 100 },
    { x: 1000, y: 100 },
    { x: 1000, y: 1000 },
    { x: 100, y: 100 },
  ],
};

const baseInput = {
  forward: false,
  backward: false,
  left: false,
  right: false,
  handbrake: false,
};

function stateAt(speed, transmission = 'automatic', gear = 1) {
  const state = createRaceState(CARS[0], track, 3, 0, transmission);
  return {
    ...state,
    x: 200,
    y: 100,
    angle: 0,
    vx: speed,
    vy: 0,
    speed: Math.abs(speed),
    gear,
    shiftCooldown: 0,
  };
}

test('automatic transmission shifts up and down with speed', () => {
  const upshifted = updateRace(
    stateAt(70),
    { ...baseInput, forward: true },
    1 / 60,
  );
  assert.equal(upshifted.gear, 2);

  const downshifted = updateRace(stateAt(10, 'automatic', 3), baseInput, 1 / 60);
  assert.equal(downshifted.gear, 2);
});

test('manual transmission shifts once and observes cooldown', () => {
  let state = stateAt(20, 'manual');
  state = updateRace(state, { ...baseInput, forward: true, shift: 1 }, 1 / 60);
  assert.equal(state.gear, 2);
  assert.ok(state.shiftCooldown > 0);

  state = updateRace(state, { ...baseInput, forward: true, shift: 1 }, 1 / 60);
  assert.equal(state.gear, 2);

  for (let step = 0; step < 12; step += 1) {
    state = updateRace(state, baseInput, 1 / 60);
  }
  state = updateRace(state, { ...baseInput, forward: true, shift: 1 }, 1 / 60);
  assert.equal(state.gear, 3);
});

test('reverse and checkpoint reset preserve a usable transmission state', () => {
  const reverse = updateRace(stateAt(-5, 'manual', 4), baseInput, 1 / 60);
  assert.equal(reverse.gear, 1);
  assert.equal(getGearLabel(reverse), 'R');

  const reset = resetToCheckpoint(reverse);
  assert.equal(reset.transmission, 'manual');
  assert.equal(reset.gear, 1);
  assert.equal(reset.rpm, IDLE_RPM);
  assert.equal(reset.shiftCooldown, 0);
});

test('rpm stays within idle and redline bounds', () => {
  assert.equal(getRpm(0, CARS[0], 1, false), IDLE_RPM);
  assert.equal(getRpm(10000, CARS[0], 6, false), MAX_RPM);
  assert.equal(getGearLabel(stateAt(0)), 'N');
  assert.equal(getGearLabel(stateAt(-5)), 'R');
});

test('track centerline passes through control points and closes', () => {
  const centerline = getTrackCenterline(track, 30);
  assert.equal(centerline.length, 31);

  for (const point of track.points.slice(0, -1)) {
    const projection = projectToTrack(point, centerline);
    assert.ok(projection.distance < 0.000001);
  }

  const first = centerline[0];
  const last = centerline[centerline.length - 1];
  assert.ok(Math.hypot(first.x - last.x, first.y - last.y) < 0.000001);
});

test('centerline matches Three.js curve samples', () => {
  const curve = new CatmullRomCurve3(
    track.points.slice(0, -1).map((point) => new Vector3(point.x, 0, point.y)),
    true,
    'catmullrom',
    TRACK_CURVE_TENSION,
  );
  const expected = curve.getPoints(30);
  const actual = getTrackCenterline(track, 30);

  actual.forEach((point, index) => {
    const reference = expected[index];
    assert.ok(Math.hypot(point.x - reference.x, point.y - reference.z) < 0.000001);
  });
});

test('steering sensitivity increases analog turn response', () => {
  const state = stateAt(100);
  const normal = updateRace(
    state,
    { ...baseInput, steer: 0.5, steeringSensitivity: 1 },
    1 / 60,
  );
  const sensitive = updateRace(
    state,
    { ...baseInput, steer: 0.5, steeringSensitivity: 1.5 },
    1 / 60,
  );

  assert.ok(Math.abs(sensitive.angle - state.angle) > Math.abs(normal.angle - state.angle));
});

test('off-road surface reduces speed more than asphalt', () => {
  const onTrack = updateRace(
    { ...stateAt(100), x: 500, y: 100 },
    baseInput,
    1 / 60,
  );
  const offTrack = updateRace(
    { ...stateAt(100), x: 500, y: 140 },
    baseInput,
    1 / 60,
  );

  assert.equal(onTrack.onTrack, true);
  assert.equal(offTrack.onTrack, false);
  assert.ok(offTrack.speed < onTrack.speed);
});

test('steering sensitivity is clamped to supported bounds', () => {
  const state = stateAt(100);
  const low = updateRace(
    state,
    { ...baseInput, steer: 1, steeringSensitivity: -10 },
    1 / 60,
  );
  const minimum = updateRace(
    state,
    { ...baseInput, steer: 1, steeringSensitivity: 0.25 },
    1 / 60,
  );
  const high = updateRace(
    state,
    { ...baseInput, steer: 1, steeringSensitivity: 10 },
    1 / 60,
  );
  const maximum = updateRace(
    state,
    { ...baseInput, steer: 1, steeringSensitivity: 2 },
    1 / 60,
  );

  assert.equal(low.angle, minimum.angle);
  assert.equal(high.angle, maximum.angle);
});
