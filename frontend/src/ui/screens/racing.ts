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
  type TransmissionType,
} from '../racing/logic';
import type { RacingScene as RacingSceneType } from '../racing/scene';
import { RacingDashboard } from '../racing/dashboard';
import { RacingFullscreenController } from '../racing/fullscreen';
import { RacingTouchControls } from '../racing/touch-controls';

const BOT_COUNT = 3;

export function renderRacing(container: HTMLElement): () => void {
  const root = document.createElement('div');
  root.className = 'racing-beta';
  root.innerHTML = `
    <div class="racing-setup">
      <div class="racing-section-label">Выбор болида</div>
      <div class="racing-choice-grid" data-role="cars"></div>
      <div class="racing-section-label">Выбор трассы</div>
      <div class="racing-choice-grid" data-role="tracks"></div>
      <label class="racing-difficulty">
        <span>Сложность ботов</span>
        <select data-role="difficulty">
          <option value="0.78">Новичок</option>
          <option value="0.88" selected>Профи</option>
          <option value="0.96">Легенда</option>
        </select>
      </label>
      <label class="racing-difficulty">
        <span>Коробка передач</span>
        <select data-role="transmission">
          <option value="automatic" selected>Авто</option>
          <option value="manual">Механика</option>
        </select>
      </label>
      <label class="racing-difficulty">
        <span>Чувствительность руля</span>
        <select data-role="steering-sensitivity">
          <option value="0.75">Мягкая</option>
          <option value="1" selected>Обычная</option>
          <option value="1.35">Быстрая</option>
        </select>
      </label>
      <button class="racing-start" type="button">Начать заезд</button>
      <div class="racing-hint">Управление: WASD или геймпад. На телефоне руль слева, педали справа. Для механики используй E/Q или кнопки переключения.</div>
    </div>
    <div class="racing-game hidden">
      <div class="racing-hud">
        <div><span>Время</span><b data-racing-time>00:00.000</b></div>
        <div><span>Круг</span><b data-racing-lap>1 / 3</b></div>
        <div><span>Точки</span><b data-racing-progress>0 / 0</b></div>
        <div><span>Позиция</span><b data-racing-position>P1</b></div>
        <div><span>Штраф</span><b data-racing-penalty>—</b></div>
      </div>
      <canvas class="racing-canvas" width="${RACING_WIDTH}" height="${RACING_HEIGHT}" tabindex="0" aria-label="Гоночная трасса"></canvas>
      <div class="racing-dashboard" aria-label="Приборная панель">
        <div class="racing-shift-lights" aria-label="Индикатор оборотов">
          ${Array.from({ length: 12 }, (_, index) => `<i data-shift-light="${index}"></i>`).join('')}
        </div>
        <div class="racing-dashboard-main">
          <div class="racing-gauge">
            ${gaugeSvg('tach')}
            <span>Об/мин</span>
            <b data-racing-rpm>900</b>
          </div>
          <div class="racing-gear-box">
            <span data-racing-transmission>Авто</span>
            <b data-racing-gear>N</b>
          </div>
          <div class="racing-gauge">
            ${gaugeSvg('speed')}
            <span>КМ/Ч</span>
            <b data-racing-speed>0</b>
          </div>
        </div>
        <div class="racing-manual-controls hidden" data-role="manual-controls">
          <button type="button" data-shift="down" aria-label="Понизить передачу">−</button>
          <span>Передача</span>
          <button type="button" data-shift="up" aria-label="Повысить передачу">+</button>
        </div>
      </div>
      <div class="racing-orientation-hint">Поверни телефон горизонтально для лучшего обзора</div>
      <div class="racing-touch-controls">
        <div class="racing-steering" data-role="steering" role="slider" aria-label="Руль" aria-valuemin="-1" aria-valuemax="1" aria-valuenow="0" tabindex="0">
          <svg class="racing-steering-wheel" data-role="steering-wheel" viewBox="0 0 120 100" aria-hidden="true">
            <ellipse cx="60" cy="50" rx="52" ry="38" fill="#252a32" stroke="#d5d9e0" stroke-width="7" />
            <path d="M60 50 L20 32 M60 50 L100 32 M60 50 L60 88" fill="none" stroke="#f0f2f5" stroke-width="7" stroke-linecap="round" />
            <rect x="48" y="38" width="24" height="24" rx="6" fill="#e10600" stroke="#ffffff" stroke-width="2" />
          </svg>
          <span class="racing-control-caption">Руль</span>
        </div>
        <div class="racing-pedals" aria-label="Педали">
          <button class="racing-pedal racing-pedal-brake" type="button" data-control="backward" aria-label="Тормоз" aria-pressed="false"><span class="racing-pedal-icon" aria-hidden="true"><iconify-icon icon="lucide:arrow-down" width="20" height="20"></iconify-icon></span><span>Тормоз</span></button>
          <button class="racing-pedal racing-pedal-gas" type="button" data-control="forward" aria-label="Газ" aria-pressed="false"><span class="racing-pedal-icon" aria-hidden="true"><iconify-icon icon="lucide:arrow-up" width="20" height="20"></iconify-icon></span><span>Газ</span></button>
          <button class="racing-pedal racing-pedal-drift" type="button" data-control="handbrake" aria-label="Снос" aria-pressed="false"><span class="racing-pedal-icon" aria-hidden="true"><iconify-icon icon="lucide:move-horizontal" width="20" height="20"></iconify-icon></span><span>Снос</span></button>
        </div>
      </div>
      <div class="racing-game-tools">
        <button class="racing-fullscreen" type="button" aria-pressed="false">Полный экран</button>
        <button class="racing-reset" type="button">Сброс +3 с</button>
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
  const positionElement = requiredElement<HTMLElement>(root, '[data-racing-position]');
  const penaltyElement = requiredElement<HTMLElement>(root, '[data-racing-penalty]');
  const difficultySelect = requiredElement<HTMLSelectElement>(root, '[data-role="difficulty"]');
  const transmissionSelect = requiredElement<HTMLSelectElement>(root, '[data-role="transmission"]');
  const steeringSensitivitySelect = requiredElement<HTMLSelectElement>(
    root,
    '[data-role="steering-sensitivity"]',
  );
  const dashboard = new RacingDashboard(root);
  let scene: RacingSceneType | null = null;
  let starting = false;
  let startRequest = 0;

  let selectedCar: CarSpec = CARS[0];
  let selectedTrack: TrackSpec = TRACKS[0];
  let selectedTransmission: TransmissionType = 'automatic';
  let steeringSensitivity = Number(steeringSensitivitySelect.value);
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
  let shiftRequest: -1 | 0 | 1 = 0;
  const input = {
    forward: false,
    backward: false,
    left: false,
    right: false,
    handbrake: false,
  };

  const touchControls = new RacingTouchControls(root, steeringSensitivity);

  const fullscreen = new RacingFullscreenController(root, (active) => {
    fullscreenButton.textContent = active ? 'Выход' : 'Полный экран';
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
      <span class="racing-choice-meta">Макс. ${car.maxSpeed}</span>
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
      <span class="racing-choice-meta">${track.points.length - 1} точки · ${RACE_LAPS} круга</span>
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
  transmissionSelect.addEventListener('change', () => {
    selectedTransmission = transmissionSelect.value as TransmissionType;
  });
  steeringSensitivitySelect.addEventListener('change', () => {
    steeringSensitivity = Number(steeringSensitivitySelect.value);
    touchControls.setSensitivity(steeringSensitivity);
  });
  updateChoices();

  const resetInput = () => {
    input.forward = false;
    input.backward = false;
    input.left = false;
    input.right = false;
    input.handbrake = false;
    shiftRequest = 0;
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
      <div class="racing-result-title">Финиш · P${position}</div>
      <div class="racing-result-time">${formatTime(finalTime)}</div>
      <div class="racing-result-sub">${isRecord ? 'Новый рекорд!' : `Рекорд: ${formatTime(best ?? finalTime)}`}</div>
      <div class="racing-result-sub">Штрафы: ${race.penalties} · +${race.penaltySeconds}с</div>
      <button type="button" class="racing-restart">Ещё раз</button>
      <button type="button" class="racing-change">Сменить болид или трассу</button>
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
    dashboard.update(race);
    positionElement.textContent = `P${getPosition()}`;
    penaltyElement.textContent = race.penalties > 0
      ? `+${race.penaltySeconds}s · ${race.penalties}`
      : race.onTrack ? '—' : 'Вне трассы';
  };

  let previousGamepadShiftUp = false;
  let previousGamepadShiftDown = false;

  const getControls = (): RaceInput => {
    const touch = touchControls.getInput();
    let requestedShift = shiftRequest;
    let forward = input.forward || touch.forward;
    let backward = input.backward || touch.backward;
    let left = input.left;
    let right = input.right;
    let handbrake = input.handbrake || touch.handbrake;
    let steer = touch.steer;
    shiftRequest = 0;

    const gamepad = Array.from(navigator.getGamepads?.() ?? [])
      .find((item) => item?.connected);
    if (!gamepad) {
      previousGamepadShiftUp = false;
      previousGamepadShiftDown = false;
      return {
        forward,
        backward,
        left: left || steer < -0.08,
        right: right || steer > 0.08,
        handbrake,
        steer,
        steeringSensitivity,
        shift: requestedShift,
      };
    }

    const gamepadSteer = gamepad.axes[0] ?? 0;
    const throttle = gamepad.axes[1] ?? 0;
    forward = forward || gamepad.buttons[7]?.pressed === true || throttle < -0.25;
    backward = backward || gamepad.buttons[6]?.pressed === true || throttle > 0.25;
    handbrake = handbrake || gamepad.buttons[0]?.pressed === true;
    if (!input.left && !input.right && Math.abs(touch.steer) < 0.08
      && Math.abs(gamepadSteer) > 0.08) {
      steer = gamepadSteer;
    }
    left = left || touch.steer < -0.08;
    right = right || touch.steer > 0.08;

    const shiftUp = gamepad.buttons[5]?.pressed === true;
    const shiftDown = gamepad.buttons[4]?.pressed === true;
    if (shiftUp && !previousGamepadShiftUp) requestedShift = 1;
    if (shiftDown && !previousGamepadShiftDown) requestedShift = -1;
    previousGamepadShiftUp = shiftUp;
    previousGamepadShiftDown = shiftDown;

    return {
      forward,
      backward,
      left,
      right,
      handbrake,
      steer,
      steeringSensitivity,
      shift: requestedShift,
    };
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
    race = createRaceState(selectedCar, selectedTrack, RACE_LAPS, 0, selectedTransmission);
    bots = createBots();
    botFinishTimes.clear();
    elapsed = 0;
    accumulator = 0;
    lastFrame = 0;
    bestKey = `visual-merge:racing:best:${selectedTrack.id}:${selectedCar.id}:${selectedTransmission}`;
    timeElement.textContent = formatTime(0);
    lapElement.textContent = `1 / ${RACE_LAPS}`;
    progressElement.textContent = `0 / ${selectedTrack.points.length - 1}`;
    dashboard.update(race);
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
  root.querySelectorAll<HTMLButtonElement>('[data-shift]').forEach((button) => {
    button.addEventListener('click', () => {
      if (race?.transmission !== 'manual' || !running) return;
      shiftRequest = button.dataset.shift === 'up' ? 1 : -1;
    });
  });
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

  root.addEventListener('keydown', (event) => {
    if ((event.code !== 'KeyE' && event.code !== 'KeyQ') || event.repeat) return;
    if (race?.transmission !== 'manual' || !running) return;
    event.preventDefault();
    shiftRequest = event.code === 'KeyE' ? 1 : -1;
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

function gaugeSvg(kind: 'tach' | 'speed'): string {
  const ticks = Array.from({ length: 9 }, (_, index) => {
    const angle = (-120 + index * 30) * Math.PI / 180;
    const x1 = 60 + Math.sin(angle) * 42;
    const y1 = 60 - Math.cos(angle) * 42;
    const x2 = 60 + Math.sin(angle) * 48;
    const y2 = 60 - Math.cos(angle) * 48;
    return `<line class="racing-gauge-tick" x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" />`;
  }).join('');

  return `
    <svg class="racing-gauge-svg" viewBox="0 0 120 120" aria-hidden="true">
      <circle class="racing-gauge-face" cx="60" cy="60" r="52" />
      ${ticks}
      <line class="racing-gauge-needle" data-role="${kind}-needle" x1="60" y1="60" x2="60" y2="20" transform="rotate(-120 60 60)" />
      <circle class="racing-gauge-hub" cx="60" cy="60" r="5" />
    </svg>
  `;
}

function carSvg(car: CarSpec): string {
  return `
    <svg viewBox="0 0 160 80" role="img" aria-label="${car.name}">
      <path d="M12 48 L24 34 L58 28 L78 14 L108 16 L128 32 L148 38 L146 52 L120 56 L40 56 Z" fill="${car.color}" />
      <path d="M76 18 L88 8 L108 10 L120 26 L92 28 Z" fill="${car.accent}" />
      <path d="M42 58 L132 58 L138 64 L36 64 Z" fill="${car.accent}" />
      <rect x="8" y="30" width="18" height="5" rx="2" fill="${car.accent}" />
      <rect x="136" y="24" width="16" height="5" rx="2" fill="${car.accent}" />
      <circle cx="40" cy="58" r="13" fill="#111820" stroke="#d5d9e0" stroke-width="3" />
      <circle cx="40" cy="58" r="5" fill="${car.accent}" />
      <circle cx="116" cy="58" r="13" fill="#111820" stroke="#d5d9e0" stroke-width="3" />
      <circle cx="116" cy="58" r="5" fill="${car.accent}" />
      <path d="M140 40 L151 43 L148 48 L138 47 Z" fill="#fff2c2" />
      <path d="M18 43 L28 42 L28 47 L17 48 Z" fill="#ff2835" />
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
