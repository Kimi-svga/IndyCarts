export interface TouchRaceInput {
  readonly steer: number;
  readonly forward: boolean;
  readonly backward: boolean;
  readonly handbrake: boolean;
}

type PedalControl = 'forward' | 'backward' | 'handbrake';

export class RacingTouchControls {
  private readonly steering: HTMLElement;
  private readonly wheel: SVGElement;
  private readonly pedals: HTMLButtonElement[];
  private readonly pedalPointers = new Map<HTMLButtonElement, Set<number>>();
  private readonly pedalState: Record<PedalControl, boolean> = {
    forward: false,
    backward: false,
    handbrake: false,
  };
  private steeringPointer: number | null = null;
  private steeringStartX = 0;
  private steeringStartSteer = 0;
  private returnFrame = 0;
  private steer = 0;
  private sensitivity = 1;
  private disposed = false;

  constructor(root: HTMLElement, sensitivity = 1) {
    this.sensitivity = clamp(sensitivity, 0.25, 2);
    this.steering = requiredElement<HTMLElement>(root, '[data-role="steering"]');
    this.wheel = requiredElement<SVGElement>(root, '[data-role="steering-wheel"]');
    this.pedals = Array.from(root.querySelectorAll<HTMLButtonElement>('[data-control]'));
    this.bindSteering();
    this.bindPedals();
    this.updateWheel();
  }

  getInput(): TouchRaceInput {
    return {
      steer: this.steer,
      ...this.pedalState,
    };
  }

  setSensitivity(value: number): void {
    this.sensitivity = clamp(value, 0.25, 2);
    this.updateWheel();
  }

  reset(): void {
    const pointer = this.steeringPointer;
    this.steeringPointer = null;
    if (pointer !== null && typeof this.steering.hasPointerCapture === 'function'
      && this.steering.hasPointerCapture(pointer)) {
      this.steering.releasePointerCapture(pointer);
    }

    this.cancelReturn();
    this.steer = 0;
    this.pedalPointers.clear();
    for (const control of Object.keys(this.pedalState) as PedalControl[]) {
      this.setPedal(control, false);
    }
    this.updateWheel();
  }

  dispose(): void {
    this.cancelReturn();
    this.reset();
    this.disposed = true;
  }

  private bindSteering(): void {
    this.steering.addEventListener('pointerdown', (event) => {
      if (this.disposed || this.steeringPointer !== null) return;
      event.preventDefault();
      this.cancelReturn();
      this.steeringPointer = event.pointerId;
      this.steeringStartX = event.clientX;
      this.steeringStartSteer = this.steer;
      if (typeof this.steering.setPointerCapture === 'function') {
        this.steering.setPointerCapture(event.pointerId);
      }
      this.steering.focus({ preventScroll: true });
    });

    this.steering.addEventListener('pointermove', (event) => {
      if (this.disposed || event.pointerId !== this.steeringPointer) return;
      event.preventDefault();
      const rect = this.steering.getBoundingClientRect();
      const range = Math.max(36, rect.width * 0.45);
      this.setSteer(this.steeringStartSteer + (event.clientX - this.steeringStartX) / range);
    });

    const release = (event: PointerEvent) => {
      if (event.pointerId !== this.steeringPointer) return;
      this.steeringPointer = null;
      this.returnToCenter();
    };
    this.steering.addEventListener('pointerup', release);
    this.steering.addEventListener('pointercancel', release);
    this.steering.addEventListener('lostpointercapture', release);

    this.steering.addEventListener('keydown', (event) => {
      if (this.disposed) return;
      if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
        event.preventDefault();
        this.cancelReturn();
        this.setSteer(event.key === 'ArrowLeft' ? -0.35 : 0.35);
      } else if (event.key === 'Home' || event.key === '0') {
        event.preventDefault();
        this.cancelReturn();
        this.setSteer(0);
      }
    });
    this.steering.addEventListener('keyup', (event) => {
      if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
        event.preventDefault();
        this.returnToCenter();
      }
    });
  }

  private bindPedals(): void {
    for (const button of this.pedals) {
      const control = button.dataset.control;
      if (control !== 'forward' && control !== 'backward' && control !== 'handbrake') continue;

      button.addEventListener('pointerdown', (event) => {
        if (this.disposed) return;
        event.preventDefault();
        const pointers = this.pedalPointers.get(button) ?? new Set<number>();
        pointers.add(event.pointerId);
        this.pedalPointers.set(button, pointers);
        this.setPedal(control, true);
        if (typeof button.setPointerCapture === 'function') {
          button.setPointerCapture(event.pointerId);
        }
      });

      const release = (event: PointerEvent) => {
        const pointers = this.pedalPointers.get(button);
        if (!pointers?.delete(event.pointerId) || pointers.size > 0) return;
        this.setPedal(control, false);
      };
      button.addEventListener('pointerup', release);
      button.addEventListener('pointercancel', release);
      button.addEventListener('lostpointercapture', release);
      button.addEventListener('keydown', (event) => {
        if (event.key !== ' ' && event.key !== 'Enter') return;
        event.preventDefault();
        this.setPedal(control, true);
      });
      button.addEventListener('keyup', (event) => {
        if (event.key !== ' ' && event.key !== 'Enter') return;
        event.preventDefault();
        this.setPedal(control, false);
      });
      button.addEventListener('blur', () => this.setPedal(control, false));
    }
  }

  private setSteer(value: number): void {
    this.steer = clamp(value, -1, 1);
    this.updateWheel();
  }

  private setPedal(control: PedalControl, pressed: boolean): void {
    this.pedalState[control] = pressed;
    const button = this.pedals.find((item) => item.dataset.control === control);
    button?.classList.toggle('pressed', pressed);
    button?.setAttribute('aria-pressed', String(pressed));
  }

  private updateWheel(): void {
    const visualSteer = clamp(this.steer * this.sensitivity, -1, 1);
    this.wheel.style.transform = `rotate(${visualSteer * 150}deg)`;
    this.steering.setAttribute('aria-valuenow', visualSteer.toFixed(2));
  }

  private returnToCenter(): void {
    this.cancelReturn();
    const from = this.steer;
    if (Math.abs(from) < 0.01) {
      this.setSteer(0);
      return;
    }
    if (typeof window.matchMedia === 'function'
      && window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      this.setSteer(0);
      return;
    }
    const started = performance.now();
    const tick = (now: number) => {
      if (this.disposed) return;
      const progress = Math.min(1, (now - started) / 120);
      this.setSteer(from * (1 - progress));
      if (progress < 1) this.returnFrame = requestAnimationFrame(tick);
      else this.returnFrame = 0;
    };
    this.returnFrame = requestAnimationFrame(tick);
  }

  private cancelReturn(): void {
    if (this.returnFrame) cancelAnimationFrame(this.returnFrame);
    this.returnFrame = 0;
  }
}

function requiredElement<T extends Element>(root: HTMLElement, selector: string): T {
  const element = root.querySelector<T>(selector);
  if (!element) throw new Error(`Racing touch element not found: ${selector}`);
  return element;
}

function clamp(value: number, min: number, max: number): number {
  return Math.min(max, Math.max(min, value));
}
