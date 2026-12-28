import {
  IDLE_RPM,
  MAX_RPM,
  SPEED_TO_KMH,
  getGearLabel,
  type RaceState,
} from './logic';

export class RacingDashboard {
  private readonly speedElement: HTMLElement;
  private readonly rpmElement: HTMLElement;
  private readonly gearElement: HTMLElement;
  private readonly transmissionElement: HTMLElement;
  private readonly speedNeedle: SVGLineElement;
  private readonly tachNeedle: SVGLineElement;
  private readonly shiftLights: HTMLElement[];
  private readonly manualControls: HTMLElement;

  constructor(root: HTMLElement) {
    this.speedElement = requiredElement<HTMLElement>(root, '[data-racing-speed]');
    this.rpmElement = requiredElement<HTMLElement>(root, '[data-racing-rpm]');
    this.gearElement = requiredElement<HTMLElement>(root, '[data-racing-gear]');
    this.transmissionElement = requiredElement<HTMLElement>(root, '[data-racing-transmission]');
    this.speedNeedle = requiredElement<SVGLineElement>(root, '[data-role="speed-needle"]');
    this.tachNeedle = requiredElement<SVGLineElement>(root, '[data-role="tach-needle"]');
    this.shiftLights = Array.from(root.querySelectorAll<HTMLElement>('[data-shift-light]'));
    this.manualControls = requiredElement<HTMLElement>(root, '[data-role="manual-controls"]');
  }

  update(state: RaceState): void {
    const speedKmh = Math.round(state.speed * SPEED_TO_KMH);
    const rpm = Math.round(state.rpm);
    const rpmRatio = clamp((rpm - IDLE_RPM) / (MAX_RPM - IDLE_RPM), 0, 1);
    const speedRatio = clamp(state.speed / state.car.maxSpeed, 0, 1);
    const activeLights = Math.round(rpmRatio * this.shiftLights.length);

    this.speedElement.textContent = String(speedKmh);
    this.rpmElement.textContent = String(rpm);
    this.gearElement.textContent = getGearLabel(state);
    this.transmissionElement.textContent = state.transmission === 'manual' ? 'Механика' : 'Авто';
    this.manualControls.classList.toggle('hidden', state.transmission !== 'manual');
    this.setNeedle(this.speedNeedle, speedRatio);
    this.setNeedle(this.tachNeedle, rpmRatio);

    this.shiftLights.forEach((light, index) => {
      light.classList.toggle('on', index < activeLights);
      light.classList.toggle('red', index >= this.shiftLights.length - 3);
    });
  }

  private setNeedle(element: SVGLineElement, ratio: number): void {
    const angle = -120 + clamp(ratio, 0, 1) * 240;
    element.setAttribute('transform', `rotate(${angle} 60 60)`);
  }
}

function requiredElement<T extends Element>(root: HTMLElement, selector: string): T {
  const element = root.querySelector<T>(selector);
  if (!element) throw new Error(`Racing dashboard element not found: ${selector}`);
  return element as T;
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}
