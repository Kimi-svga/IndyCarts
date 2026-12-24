import {
  CARS,
  CHECKPOINT_RADIUS,
  RACING_HEIGHT,
  RACING_WIDTH,
  TRACKS,
  createRaceState,
  formatTime,
  getNextPoint,
  updateRace,
  type CarSpec,
  type RaceInput,
  type RaceState,
  type TrackSpec,
} from '../racing/logic';

export function renderRacing(container: HTMLElement): void {
  const root = document.createElement('div');
  root.className = 'racing-beta';
  root.innerHTML = `
    <div class="racing-setup">
      <div class="racing-section-label">ВЫБЕРИ БОЛИД</div>
      <div class="racing-choice-grid" data-role="cars"></div>
      <div class="racing-section-label">ВЫБЕРИ ТРАССУ</div>
      <div class="racing-choice-grid" data-role="tracks"></div>
      <button class="racing-start" type="button">НАЧАТЬ ЗАЕЗД</button>
      <div class="racing-hint">Кликни по трассе и управляй WASD или стрелками. На телефоне используй кнопки.</div>
    </div>
    <div class="racing-game hidden">
      <div class="racing-hud">
        <div><span>ВРЕМЯ</span><b data-racing-time>00:00.000</b></div>
        <div><span>КП</span><b data-racing-progress>0 / 0</b></div>
        <div><span>СКОРОСТЬ</span><b data-racing-speed>0</b></div>
        <div><span>РЕКОРД</span><b data-racing-best>—</b></div>
      </div>
      <canvas class="racing-canvas" width="${RACING_WIDTH}" height="${RACING_HEIGHT}" tabindex="0" aria-label="Гоночная трасса"></canvas>
      <div class="racing-touch" aria-label="Touch управление">
        <button type="button" data-control="left" aria-label="Влево">←</button>
        <button type="button" data-control="forward" aria-label="Газ">↑</button>
        <button type="button" data-control="backward" aria-label="Тормоз">↓</button>
        <button type="button" data-control="right" aria-label="Вправо">→</button>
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
  const timeElement = requiredElement<HTMLElement>(root, '[data-racing-time]');
  const progressElement = requiredElement<HTMLElement>(root, '[data-racing-progress]');
  const speedElement = requiredElement<HTMLElement>(root, '[data-racing-speed]');
  const bestElement = requiredElement<HTMLElement>(root, '[data-racing-best]');
  const context = canvas.getContext('2d');

  if (!context) return;

  let selectedCar: CarSpec = CARS[0];
  let selectedTrack: TrackSpec = TRACKS[0];
  let race: RaceState | null = null;
  let running = false;
  let animationFrame = 0;
  let lastFrame = 0;
  let startedAt = 0;
  let elapsed = 0;
  let bestKey = '';
  const input = {
    forward: false,
    backward: false,
    left: false,
    right: false,
  };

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
      <span class="racing-choice-meta">${track.points.length - 1} КП</span>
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
  updateChoices();

  const resetInput = () => {
    input.forward = false;
    input.backward = false;
    input.left = false;
    input.right = false;
  };

  const stopAnimation = () => {
    if (animationFrame) cancelAnimationFrame(animationFrame);
    animationFrame = 0;
  };

  const showSetup = () => {
    running = false;
    stopAnimation();
    resetInput();
    race = null;
    game.classList.add('hidden');
    result.classList.add('hidden');
    setup.classList.remove('hidden');
  };

  const finishRace = () => {
    running = false;
    stopAnimation();
    const previousBest = readBest(bestKey);
    const isRecord = previousBest === null || elapsed < previousBest;
    const best = isRecord ? elapsed : previousBest;
    if (best !== null) writeBest(bestKey, best);
    bestElement.textContent = best === null ? '—' : formatTime(best);
    result.innerHTML = `
      <div class="racing-result-title">ФИНИШ</div>
      <div class="racing-result-time">${formatTime(elapsed)}</div>
      <div class="racing-result-sub">${isRecord ? 'Новый рекорд!' : `Рекорд: ${formatTime(best ?? elapsed)}`}</div>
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
    timeElement.textContent = formatTime(elapsed);
    progressElement.textContent = `${Math.min(race.nextPoint - 1, total)} / ${total}`;
    speedElement.textContent = String(Math.round(Math.abs(race.speed)));
  };

  const frame = (now: number) => {
    if (!root.isConnected) {
      animationFrame = 0;
      return;
    }

    const delta = lastFrame ? (now - lastFrame) / 1000 : 0;
    lastFrame = now;

    if (running && race) {
      race = updateRace(race, input, delta);
      elapsed = (now - startedAt) / 1000;
      updateHud();
      if (race.finished) finishRace();
    }

    if (race) drawRace(context, race);
    if (running) {
      animationFrame = requestAnimationFrame(frame);
    } else {
      animationFrame = 0;
    }
  };

  function startRace(): void {
    if (running) return;
    stopAnimation();
    resetInput();
    race = createRaceState(selectedCar, selectedTrack);
    elapsed = 0;
    startedAt = performance.now();
    lastFrame = 0;
    bestKey = `visual-merge:racing:best:${selectedTrack.id}:${selectedCar.id}`;
    const best = readBest(bestKey);
    bestElement.textContent = best === null ? '—' : formatTime(best);
    timeElement.textContent = formatTime(0);
    progressElement.textContent = `0 / ${selectedTrack.points.length - 1}`;
    speedElement.textContent = '0';
    result.classList.add('hidden');
    setup.classList.add('hidden');
    game.classList.remove('hidden');
    running = true;
    canvas.focus();
    animationFrame = requestAnimationFrame(frame);
  }

  startButton.addEventListener('click', startRace);

  const keyMap: Record<string, keyof RaceInput> = {
    ArrowUp: 'forward',
    KeyW: 'forward',
    ArrowDown: 'backward',
    KeyS: 'backward',
    ArrowLeft: 'left',
    KeyA: 'left',
    ArrowRight: 'right',
    KeyD: 'right',
  };

  canvas.addEventListener('keydown', (event) => {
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

  root.querySelectorAll<HTMLButtonElement>('[data-control]').forEach((button) => {
    const control = button.dataset.control;
    if (control !== 'forward' && control !== 'backward' && control !== 'left' && control !== 'right') return;

    const release = () => {
      input[control] = false;
    };

    button.addEventListener('pointerdown', (event) => {
      event.preventDefault();
      input[control] = true;
    });
    button.addEventListener('pointerup', release);
    button.addEventListener('pointercancel', release);
    button.addEventListener('pointerleave', release);
  });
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

function drawRace(context: CanvasRenderingContext2D, race: RaceState): void {
  context.clearRect(0, 0, RACING_WIDTH, RACING_HEIGHT);
  context.fillStyle = '#0c0c0c';
  context.fillRect(0, 0, RACING_WIDTH, RACING_HEIGHT);
  drawTrack(context, race);
  drawCar(context, race);
}

function drawTrack(context: CanvasRenderingContext2D, race: RaceState): void {
  const points = race.track.points;
  context.lineCap = 'round';
  context.lineJoin = 'round';
  context.beginPath();
  points.forEach((point, index) => {
    if (index === 0) context.moveTo(point.x, point.y);
    else context.lineTo(point.x, point.y);
  });
  context.strokeStyle = '#292929';
  context.lineWidth = 82;
  context.stroke();
  context.strokeStyle = '#171717';
  context.lineWidth = 62;
  context.stroke();
  context.strokeStyle = '#555';
  context.lineWidth = 2;
  context.setLineDash([14, 18]);
  context.stroke();
  context.setLineDash([]);

  points.forEach((point, index) => {
    const isNext = index === race.nextPoint;
    context.beginPath();
    context.arc(point.x, point.y, isNext ? 17 : 9, 0, Math.PI * 2);
    context.fillStyle = isNext ? '#fafafa' : '#666';
    context.fill();
    if (isNext) {
      context.beginPath();
      context.arc(point.x, point.y, CHECKPOINT_RADIUS, 0, Math.PI * 2);
      context.strokeStyle = '#fafafa';
      context.lineWidth = 2;
      context.stroke();
    }
  });

  const next = getNextPoint(race);
  if (next) {
    context.beginPath();
    context.moveTo(race.x, race.y);
    context.lineTo(next.x, next.y);
    context.strokeStyle = 'rgba(250, 250, 250, 0.18)';
    context.lineWidth = 2;
    context.setLineDash([8, 12]);
    context.stroke();
    context.setLineDash([]);
  }
}

function drawCar(context: CanvasRenderingContext2D, race: RaceState): void {
  context.save();
  context.translate(race.x, race.y);
  context.rotate(race.angle);
  context.fillStyle = 'rgba(0, 0, 0, 0.45)';
  context.fillRect(-25, -13, 54, 32);
  context.fillStyle = '#111';
  context.fillRect(-25, -17, 12, 7);
  context.fillRect(-25, 10, 12, 7);
  context.fillRect(14, -17, 12, 7);
  context.fillRect(14, 10, 12, 7);
  context.fillStyle = race.car.color;
  context.fillRect(-24, -12, 48, 24);
  context.fillStyle = race.car.accent;
  context.fillRect(2, -8, 15, 16);
  context.fillStyle = '#fff';
  context.font = 'bold 11px sans-serif';
  context.textAlign = 'center';
  context.fillText(race.car.name, -9, 4);
  context.restore();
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
