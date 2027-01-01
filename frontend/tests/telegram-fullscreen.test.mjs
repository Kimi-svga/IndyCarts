import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import test from 'node:test';
import ts from 'typescript';

const source = await readFile(new URL('../src/core/telegram.ts', import.meta.url), 'utf8');
const { outputText } = ts.transpileModule(source, {
  compilerOptions: {
    module: ts.ModuleKind.ES2022,
    target: ts.ScriptTarget.ES2022,
  },
});
const { initTelegramFullscreen, toggleTelegramFullscreen } = await import(
  `data:text/javascript;base64,${Buffer.from(outputText).toString('base64')}`
);

function createDom(webApp) {
  const properties = new Map();
  const root = {
    dataset: {},
    style: {
      setProperty(name, value) {
        properties.set(name, value);
      },
    },
  };

  globalThis.document = { documentElement: root };
  globalThis.window = { Telegram: { WebApp: webApp } };

  return { properties, root };
}

function createWebApp(overrides = {}) {
  const handlers = new Map();
  const calls = { request: 0, exit: 0 };
  const webApp = {
    isFullscreen: false,
    safeAreaInset: { top: 1, right: 2, bottom: 3, left: 4 },
    contentSafeAreaInset: { top: 10, right: 20, bottom: 30, left: 40 },
    onEvent(event, handler) {
      handlers.set(event, handler);
    },
    requestFullscreen() {
      calls.request += 1;
    },
    exitFullscreen() {
      calls.exit += 1;
    },
    ...overrides,
  };

  return { webApp, handlers, calls };
}

test('fullscreen initialization requests mode and applies Telegram safe areas', () => {
  const { webApp, handlers, calls } = createWebApp();
  const { properties, root } = createDom(webApp);

  initTelegramFullscreen();

  assert.equal(calls.request, 1);
  assert.equal(root.dataset.tgFullscreen, 'off');
  assert.equal(properties.get('--tg-content-safe-area-inset-top'), '10px');
  assert.equal(properties.get('--tg-safe-area-inset-left'), '4px');
  assert.ok(handlers.has('fullscreenChanged'));
  assert.ok(handlers.has('contentSafeAreaChanged'));

  webApp.isFullscreen = true;
  webApp.contentSafeAreaInset.top = 50;
  handlers.get('fullscreenChanged')();

  assert.equal(root.dataset.tgFullscreen, 'on');
  assert.equal(properties.get('--tg-content-safe-area-inset-top'), '50px');
});

test('toggle uses exitFullscreen in fullscreen and requestFullscreen otherwise', () => {
  const { webApp, calls } = createWebApp({ isFullscreen: true });
  createDom(webApp);

  initTelegramFullscreen();
  assert.equal(calls.request, 0);

  toggleTelegramFullscreen();
  assert.equal(calls.exit, 1);

  webApp.isFullscreen = false;
  toggleTelegramFullscreen();
  assert.equal(calls.request, 1);
});

test('fullscreen layout preserves safe-area padding and top settings layer', async () => {
  const demoCss = await readFile(new URL('../src/styles/demo.css', import.meta.url), 'utf8');
  const settingsCss = await readFile(new URL('../src/styles/settings.css', import.meta.url), 'utf8');
  const appBlock = demoCss.match(/#app\s*\{([^}]*)\}/)?.[1] ?? '';

  assert.match(appBlock, /--tg-content-safe-area-inset-top/);
  assert.doesNotMatch(appBlock, /padding:\s*0;/);
  assert.match(
    demoCss,
    /html\[data-tg-fullscreen="on"\]\s+\.app-header\s*\{[^}]*margin-top/s,
  );
  assert.match(
    settingsCss,
    /html\[data-tg-fullscreen="on"\]\s+\.settings-overlay\s*\{[^}]*align-items:\s*flex-start/s,
  );
  assert.match(settingsCss, /z-index:\s*10000/);
});
