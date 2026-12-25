import {
  CARS,
  FIXED_TIME_STEP,
  RACE_LAPS,
  RACING_HEIGHT,
  RACING_WIDTH,
  TRACKS,
  createBotCar,
  createBotInput,
  createRaceState,
  formatTime,
  getRaceProgress,
  resetToCheckpoint,
  updateRace,
  type CarSpec,
  type RaceInput,
  type RaceState,
  type TrackSpec,
} from '../racing/logic';
import type { RacingScene as RacingSceneType } from '../racing/scene';
import { RacingFullscreenController } from '../racing/fullscreen';
import { RacingTouchControls } from '../racing/touch-controls';

const BOT_COUNT = 3;

export function renderRacing(container: HTMLElement): () => void {
  const root = document.createElement('div');
  root.className = 'racing-beta';
  root.innerHTML = `
    <div class="racing-setup">
      <div class="racing-section-label">ВЫБЕРИ БОЛИД</div>
      <div class="racing-choice-grid" data-role="cars"></div>
      <div class="racing-section-label">ВЫБЕРИ ТРАССУ</div>
      <div class="racing-choice-grid" data-role="tracks"></div>
      <label class="racing-difficulty">
        <span>СЛОЖНОСТЬ БОТОВ</span>
        <select data-role="difficulty">
          <option value="0.78">ROOKIE</option>
          <option value="0.88" selected>PRO</option>
          <option value="0.96">LEGEND</option>
        </select>
      </label>
      <button class="racing-start" type="button">НАЧАТЬ ЗАЕЗД</button>
      <div class="racing-hint">2.5D beta. WASD / gamepad. На телефоне: руль слева, газ/тормоз/DRIFT справа. Space — drift, R — сброс +3с. Полный экран и альбомная ориентация.</div>
    </div>
    <div class="racing-game hidden">
      <div class="racing-hud">
        <div><span>ВРЕМЯ</span><b data-racing-time>00:00.000</b></div>
        <div><span>КРУГ</span><b data-racing-lap>1 / 3</b></div>
        <div><span>КП</span><b data-racing-progress>0 / 0</b></div>
        <div><span>СКОРОСТЬ</span><b data-racing-speed>0</b></div>
        <div><span>ПОЗИЦИЯ</span><b data-racing-position>P1</b></div>
        <div><span>ШТРАФ</span><b data-racing-penalty>—</b></div>
      </div>
      <canvas class="racing-canvas" width="${RACING_WIDTH}" height="${RACING_HEIGHT}" tabindex="0" aria-label="Гоночная трасса"></canvas>
      <div class="racing-orientation-hint">Поверни телефон горизонтально для лучшего обзора</div>
      <div class="racing-touch-controls">
        <div class="racing-steering" data-role="steering" role="slider" aria-label="Руль" aria-valuemin="-1" aria-valuemax="1" aria-valuenow="0" tabindex="0">
          <svg class="racing-steering-wheel" data-role="steering-wheel" viewBox="0 0 100 100" aria-hidden="true">
            <circle cx="50" cy="50" r="42" fill="#151515" stroke="#4a4a4a" stroke-width="8" />
            <path d="M50 50 L17 34 M50 50 L83 34 M50 50 L50 91" fill="none" stroke="#777" stroke-width="7" stroke-linecap="round" />
            <circle cx="50" cy="50" r="13" fill="#e10600" />
          </svg>
          <span class="racing-control-caption">РУЛЬ</span>
        </div>
        <div class="racing-pedals" aria-label="Педали">
          <button class="racing-pedal racing-pedal-brake" type="button" data-control="backward" aria-label="Тормоз" aria-pressed="false"><span>ТОРМОЗ</span></button>
          <button class="racing-pedal racing-pedal-gas" type="button" data-control="forward" aria-label="Газ" aria-pressed="false"><span>ГАЗ</span></button>
          <button class="racing-pedal racing-pedal-drift" type="button" data-control="handbrake" aria-label="Drift" aria-pressed="false"><span>DRIFT</span></button>
        </div>
      </div>
      <div class="racing-game-tools">
        <button class="racing-fullscreen" type="button" aria-pressed="false">ПОЛНЫЙ ЭКРАН</button>
        <button class="racing-reset" type="button">RESET · +3S</button>
      </div>
      <div class="racing-result hidden"></div>
    </div>
  `;
  container.appendChild(root);

  const setup = requiredElement<HTMLElement>(root, '.racing-setup');
  const game = requiredElement<HTMLElement>(root, '.racing-game');
  const canvas = requiredElement<HTMLCanvasElement>(root, '.racing-canvas');
  const result = requiredElement<HTMLElement>(root, '.racing-result');
  const startButton = requiredElement<HTMLButtonElement>(root, '.racing-start');
  const resetButton = requiredElement<HTMLButtonElement>(root, '.racing-reset');
  const fullscreenButton = requiredElement<HTMLButtonElement>(root, '.racing-fullscreen');
  const timeElement = requiredElement<HTMLElement>(root, '[data-racing-time]');
  const lapElement = requiredElement<HTMLElement>(root, '[data-racing-lap]');
  const progressElement = requiredElement<HTMLElement>(root, '[data-racing-progress]');
  const speedElement = requiredElement<HTMLElement>(root, '[data-racing-speed]');
  const positionElement = requiredElement<HTMLElement>(root, '[data-racing-position]');
  const penaltyElement = requiredElement<HTMLElement>(root, '[data-racing-penalty]');
  const difficultySelect = requiredElement<HTMLSelectElement>(root, '[data-role="difficulty"]');
  let scene: RacingSceneType | null = null;
  let starting = false;
  let startRequest = 0;

  let selectedCar: CarSpec = CARS[0];
  let selectedTrack: TrackSpec = TRACKS[0];
  let difficulty = Number(difficultySelect.value);
  let race: RaceState | null = null;
  let bots: RaceState[] = [];
  let botFinishTimes = new Map<string, number>();
  let running = false;
  let animationFrame = 0;
  let lastFrame = 0;
  let accumulator = 0;
  let elapsed = 0;
  let bestKey = '';
  const input = {
    forward: false,
    backward: false,
    left: false,
    right: false,
    handbrake: false,
  };

  const touchControls = new RacingTouchControls(root);

  const fullscreen = new RacingFullscreenController(root, (active) => {
    fullscreenButton.textContent = active ? 'ВЫХОД' : 'ПОЛНЫЙ ЭКРАН';
    fullscreenButton.setAttribute('aria-pressed', String(active));
  });

  const carChoices = root.querySelector<HTMLElement>('[data-role="cars"]');
  const trackChoices = root.querySelector<HTMLElement>('[data-role="tracks"]');

  for (const car of CARS) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'racing-choice';
    button.dataset.car = car.id;
    button.innerHTML = `
      <span class="racing-choice-visual">${carSvg(car)}</span>
      <span class="racing-choice-name">${car.name}</span>
      <span class="racing-choice-meta">MAX ${car.maxSpeed}</span>
    `;
    carChoices?.appendChild(button);
  }

  for (const track of TRACKS) {
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'racing-choice';
    button.dataset.track = track.id;
    button.innerHTML = `
      <span class="racing-choice-visual">${trackSvg(track)}</span>
      <span class="racing-choice-name">${track.name}</span>
      <span class="racing-choice-meta">${track.points.length - 1} КП · ${RACE_LAPS} КРУГА</span>
    `;
    trackChoices?.appendChild(button);
  }

  const updateChoices = () => {
    root.querySelectorAll<HTMLButtonElement>('[data-car]').forEach((button) => {
      const selected = button.dataset.car === selectedCar.id;
      button.classList.toggle('selected', selected);
      button.setAttribute('aria-pressed', String(selected));
    });
    root.querySelectorAll<HTMLButtonElement>('[data-track]').forEach((button) => {
      const selected = button.dataset.track === selectedTrack.id;
      button.classList.toggle('selected', selected);
      button.setAttribute('aria-pressed', String(selected));
    });
  };

  const selectChoice = (event: Event, attribute: 'data-car' | 'data-track') => {
    if (!(event.target instanceof Element)) return;
    const button = event.target.closest<HTMLButtonElement>(`[${attribute}]`);
    if (!button) return;

    if (attribute === 'data-car') {
      selectedCar = CARS.find((car) => car.id === button.dataset.car) ?? selectedCar;
    } else {
      selectedTrack = TRACKS.find((track) => track.id === button.dataset.track) ?? selectedTrack;
    }
    updateChoices();
  };

  carChoices?.addEventListener('click', (event) => selectChoice(event, 'data-car'));
  trackChoices?.addEventListener('click', (event) => selectChoice(event, 'data-track'));
  difficultySelect.addEventListener('change', () => {
    difficulty = Number(difficultySelect.value);
  });
  updateChoices();

  const resetInput = () => {
    input.forward = false;
    input.backward = false;
    input.left = false;
    input.right = false;
    input.handbrake = false;
  };

  const stopAnimation = () => {
    if (animationFrame) cancelAnimationFrame(animationFrame);
    animationFrame = 0;
  };

  const cleanup = () => {
    startRequest += 1;
    running = false;
    stopAnimation();
    resetInput();
    touchControls.dispose();
    scene?.dispose();
    scene = null;
    fullscreen.dispose();
  };

  const showSetup = () => {
    startRequest += 1;
    void fullscreen.exit();
    starting = false;
    running = false;
    stopAnimation();
    scene?.dispose();
    scene = null;
    resetInput();
    touchControls.reset();
    race = null;
    bots = [];
    botFinishTimes.clear();
    game.classList.add('hidden');
    result.classList.add('hidden');
    setup.classList.remove('hidden');
  };

  const getBotSkill = (index: number): number => {
    const multipliers = [0.9, 1, 1.08];
    return Math.min(0.99, Math.max(0.65, difficulty * (multipliers[index] ?? 1)));
  };

  const createBots = (): RaceState[] => Array.from(
    { length: BOT_COUNT },
    (_, index) => createRaceState(createBotCar(index), selectedTrack, RACE_LAPS, index + 1),
  );

  const recordBotFinishes = () => {
    for (const bot of bots) {
      if (bot.finished && !botFinishTimes.has(bot.car.id)) {
        botFinishTimes.set(bot.car.id, elapsed + bot.penaltySeconds);
      }
    }
  };

  const getPosition = (): number => {
    if (!race) return 1;
    const playerProgress = getRaceProgress(race);
    return 1 + bots.filter((bot) => (
      bot.finished || getRaceProgress(bot) > playerProgress
    )).length;
  };

  const finishRace = () => {
    if (!race) return;
    running = false;
    void fullscreen.exit();
    touchControls.reset();
    stopAnimation();
    const finalTime = elapsed + race.penaltySeconds;
    const position = 1 + bots.filter((bot) => {
      const botTime = botFinishTimes.get(bot.car.id);
      return botTime !== undefined && botTime <= finalTime;
    }).length;
    const previousBest = readBest(bestKey);
    const isRecord = previousBest === null || finalTime < previousBest;
    const best = isRecord ? finalTime : previousBest;
    if (best !== null) writeBest(bestKey, best);
    result.innerHTML = `
      <div class="racing-result-title">ФИНИШ · P${position}</div>
      <div class="racing-result-time">${formatTime(finalTime)}</div>
      <div class="racing-result-sub">${isRecord ? 'Новый рекорд!' : `Рекорд: ${formatTime(best ?? finalTime)}`}</div>
      <div class="racing-result-sub">Штрафы: ${race.penalties} · +${race.penaltySeconds}с</div>
      <button type="button" class="racing-restart">ЕЩЁ РАЗ</button>
      <button type="button" class="racing-change">СМЕНИТЬ БОЛИД ИЛИ ТРАССУ</button>
    `;
    result.classList.remove('hidden');
    result.querySelector('.racing-restart')?.addEventListener('click', startRace);
    result.querySelector('.racing-change')?.addEventListener('click', showSetup);
  };

  const updateHud = () => {
    if (!race) return;
    const total = race.track.points.length - 1;
    timeElement.textContent = formatTime(elapsed + race.penaltySeconds);
    lapElement.textContent = `${race.lap} / ${race.totalLaps}`;
    progressElement.textContent = `${Math.min(race.nextPoint - 1, total)} / ${total}`;
    speedElement.textContent = String(Math.round(race.speed));
    positionElement.textContent = `P${getPosition()}`;
    penaltyElement.textContent = race.penalties > 0
      ? `+${race.penaltySeconds}s · ${race.penalties}`
      : race.onTrack ? '—' : 'OFF TRACK';
  };

  const getControls = (): RaceInput => {
    const touch = touchControls.getInput();
    const controls = {
      ...input,
      forward: input.forward || touch.forward,
      backward: input.backward || touch.backward,
      left: input.left || touch.steer < -0.08,
      right: input.right || touch.steer > 0.08,
      handbrake: input.handbrake || touch.handbrake,
      steer: touch.steer,
    };
    const gamepad = Array.from(navigator.getGamepads?.() ?? [])
      .find((item) => item?.connected);
    if (!gamepad) return controls;

    const steer = gamepad.axes[0] ?? 0;
    const throttle = gamepad.axes[1] ?? 0;
    controls.forward ||= gamepad.buttons[7]?.pressed === true || throttle < -0.25;
    controls.backward ||= gamepad.buttons[6]?.pressed === true || throttle > 0.25;
    controls.left ||= steer < -0.2;
    controls.right ||= steer > 0.2;
    controls.handbrake ||= gamepad.buttons[0]?.pressed === true;
    return controls;
  };

  const frame = (now: number) => {
    if (!root.isConnected) {
      cleanup();
      return;
    }

    const frameDelta = lastFrame ? Math.min((now - lastFrame) / 1000, 0.25) : 0;
    lastFrame = now;
    accumulator += frameDelta;

    while (running && race && accumulator >= FIXED_TIME_STEP) {
      elapsed += FIXED_TIME_STEP;
      race = updateRace(race, getControls(), FIXED_TIME_STEP);
      bots = bots.map((bot, index) => updateRace(
        bot,
        createBotInput(bot, getBotSkill(index)),
        FIXED_TIME_STEP,
      ));
      recordBotFinishes();
      accumulator -= FIXED_TIME_STEP;

      if (race.finished) {
        finishRace();
        break;
      }
    }

    if (race) {
      updateHud();
      scene?.render(race, bots);
    }
    if (running) {
      animationFrame = requestAnimationFrame(frame);
    } else {
      animationFrame = 0;
    }
  };

  async function startRace(): Promise<void> {
    if (running || starting) return;
    const request = ++startRequest;
    starting = true;
    stopAnimation();
    resetInput();
    touchControls.reset();
    scene?.dispose();
    scene = null;
    race = createRaceState(selectedCar, selectedTrack, RACE_LAPS, 0);
    bots = createBots();
    botFinishTimes.clear();
    elapsed = 0;
    accumulator = 0;
    lastFrame = 0;
    bestKey = `visual-merge:racing:best:${selectedTrack.id}:${selectedCar.id}`;
    timeElement.textContent = formatTime(0);
    lapElement.textContent = `1 / ${RACE_LAPS}`;
    progressElement.textContent = `0 / ${selectedTrack.points.length - 1}`;
    speedElement.textContent = '0';
    positionElement.textContent = 'P1';
    penaltyElement.textContent = '—';
    result.classList.add('hidden');
    setup.classList.add('hidden');
    game.classList.remove('hidden');
    void fullscreen.enter();

    try {
      const { RacingScene } = await import('../racing/scene');
      if (request !== startRequest || !root.isConnected) return;
      scene = new RacingScene(canvas);
      scene.setTrack(selectedTrack);
    } catch (error) {
      console.error('[racing] WebGL scene could not be initialized', error);
      scene = null;
    } finally {
      if (request === startRequest) starting = false;
    }

    if (request !== startRequest || !root.isConnected) return;
    running = true;
    canvas.focus();
    animationFrame = requestAnimationFrame(frame);
  }

  const resetPlayer = () => {
    if (!race || !running) return;
    race = resetToCheckpoint(race);
    updateHud();
  };

  startButton.addEventListener('click', startRace);
  resetButton.addEventListener('click', resetPlayer);
  fullscreenButton.addEventListener('click', () => {
    if (fullscreen.isActive) void fullscreen.exit();
    else void fullscreen.enter();
  });

  const keyMap: Record<string, keyof typeof input> = {
    ArrowUp: 'forward',
    KeyW: 'forward',
    ArrowDown: 'backward',
    KeyS: 'backward',
    ArrowLeft: 'left',
    KeyA: 'left',
    ArrowRight: 'right',
    KeyD: 'right',
    Space: 'handbrake',
  };

  canvas.addEventListener('keydown', (event) => {
    if (event.code === 'KeyR' && !event.repeat) {
      event.preventDefault();
      resetPlayer();
      return;
    }
    const control = keyMap[event.code];
    if (!control) return;
    event.preventDefault();
    input[control] = true;
  });

  canvas.addEventListener('keyup', (event) => {
    const control = keyMap[event.code];
    if (!control) return;
    event.preventDefault();
    input[control] = false;
  });

  canvas.addEventListener('blur', resetInput);
  canvas.addEventListener('pointerdown', () => canvas.focus());

  return cleanup;
}

function requiredElement<T extends Element>(root: HTMLElement, selector: string): T {
  const element = root.querySelector<T>(selector);
  if (!element) throw new Error(`Racing element not found: ${selector}`);
  return element;
}

function carSvg(car: CarSpec): string {
  return `
    <svg viewBox="0 0 120 64" role="img" aria-label="${car.name}">
      <path d="M12 38 L25 20 L82 20 L108 38 L98 52 L22 52 Z" fill="${car.color}" />
      <path d="M38 24 L50 12 L76 12 L88 24 Z" fill="${car.accent}" />
      <rect x="18" y="48" width="18" height="10" rx="3" fill="#171717" />
      <rect x="84" y="48" width="18" height="10" rx="3" fill="#171717" />
      <path d="M96 30 L110 38 L96 46 Z" fill="${car.accent}" />
    </svg>
  `;
}

function trackSvg(track: TrackSpec): string {
  const points = track.points.map((point) => `${point.x},${point.y}`).join(' ');
  return `
    <svg viewBox="0 0 ${RACING_WIDTH} ${RACING_HEIGHT}" role="img" aria-label="${track.name}">
      <rect width="${RACING_WIDTH}" height="${RACING_HEIGHT}" fill="#101010" />
      <polyline points="${points}" fill="none" stroke="#363636" stroke-width="54" stroke-linejoin="round" stroke-linecap="round" />
      <polyline points="${points}" fill="none" stroke="#777" stroke-width="3" stroke-dasharray="14 18" stroke-linejoin="round" stroke-linecap="round" />
    </svg>
  `;
}

function readBest(key: string): number | null {
  try {
    const raw = localStorage.getItem(key);
    if (raw === null) return null;
    const value = Number(raw);
    return Number.isFinite(value) && value > 0 ? value : null;
  } catch {
    return null;
  }
}

function writeBest(key: string, value: number): void {
  try {
    localStorage.setItem(key, String(value));
  } catch {
    return;
  }
}
