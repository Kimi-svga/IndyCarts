import test from 'node:test';
import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import ts from 'typescript';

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
  resetToCheckpoint,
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
