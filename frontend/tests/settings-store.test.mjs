import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import ts from 'typescript';

const source = await readFile(new URL('../src/settings/store.ts', import.meta.url), 'utf8');
const { outputText } = ts.transpileModule(source, {
  compilerOptions: {
    module: ts.ModuleKind.ES2022,
    target: ts.ScriptTarget.ES2022,
  },
});
const store = await import(`data:text/javascript;base64,${Buffer.from(outputText).toString('base64')}`);
const {
  DEFAULT_SETTINGS,
  FONT_FAMILIES,
  applySettings,
  loadSettings,
  saveSettings,
} = store;

function createStorage(initial = {}) {
  const values = new Map(Object.entries(initial));
  return {
    values,
    getItem(key) {
      return values.get(key) ?? null;
    },
    setItem(key, value) {
      values.set(key, value);
    },
  };
}

function createDom() {
  const properties = new Map();
  const classes = new Set();
  const root = {
    dataset: {},
    style: {
      setProperty(name, value) {
        properties.set(name, value);
      },
    },
  };

  globalThis.document = {
    documentElement: root,
    body: {
      classList: {
        add(name) {
          classes.add(name);
        },
        remove(name) {
          classes.delete(name);
        },
      },
    },
  };
  globalThis.window = {
    matchMedia() {
      return { matches: true };
    },
  };

  return { properties, root, classes };
}

test('old saved settings receive font and navigation defaults', () => {
  globalThis.localStorage = createStorage({
    vm_settings: JSON.stringify({ theme: 'dark', accent: 'blue' }),
  });

  const settings = loadSettings();

  assert.equal(settings.accent, 'blue');
  assert.equal(settings.fontHead, 'unbounded');
  assert.equal(settings.fontBody, 'onest');
  assert.equal(settings.navStyle, 'glass');
});

test('selected fonts and solid navigation are applied to the root', () => {
  const { properties, root } = createDom();

  applySettings({
    ...DEFAULT_SETTINGS,
    theme: 'dark',
    fontHead: 'manrope',
    fontBody: 'inter',
    navStyle: 'solid',
  });

  assert.equal(properties.get('--font-head'), FONT_FAMILIES.manrope.stack);
  assert.equal(properties.get('--font-body'), FONT_FAMILIES.inter.stack);
  assert.equal(root.dataset.navStyle, 'solid');
});

test('font and navigation choices survive a save and load cycle', () => {
  const storage = createStorage();
  globalThis.localStorage = storage;
  createDom();

  saveSettings({
    ...DEFAULT_SETTINGS,
    fontHead: 'system',
    fontBody: 'manrope',
    navStyle: 'solid',
  });

  const restored = loadSettings();
  assert.equal(restored.fontHead, 'system');
  assert.equal(restored.fontBody, 'manrope');
  assert.equal(restored.navStyle, 'solid');
  assert.ok(storage.values.has('vm_settings'));
});
