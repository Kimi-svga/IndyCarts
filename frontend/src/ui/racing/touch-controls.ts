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
  private steer = 0;
  private disposed = false;

  constructor(root: HTMLElement) {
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

  reset(): void {
    const pointer = this.steeringPointer;
    this.steeringPointer = null;
    if (pointer !== null && typeof this.steering.hasPointerCapture === 'function'
      && this.steering.hasPointerCapture(pointer)) {
      this.steering.releasePointerCapture(pointer);
    }

    this.steer = 0;
    this.pedalPointers.clear();
    for (const control of Object.keys(this.pedalState) as PedalControl[]) {
      this.setPedal(control, false);
    }
    this.updateWheel();
  }

  dispose(): void {
    this.reset();
    this.disposed = true;
  }

  private bindSteering(): void {
    this.steering.addEventListener('pointerdown', (event) => {
      if (this.disposed || this.steeringPointer !== null) return;
      event.preventDefault();
      this.steeringPointer = event.pointerId;
      if (typeof this.steering.setPointerCapture === 'function') {
        this.steering.setPointerCapture(event.pointerId);
      }
      this.steering.focus({ preventScroll: true });
      this.updateFromPointer(event);
    });

    this.steering.addEventListener('pointermove', (event) => {
      if (this.disposed || event.pointerId !== this.steeringPointer) return;
      event.preventDefault();
      this.updateFromPointer(event);
    });

    const release = (event: PointerEvent) => {
      if (event.pointerId !== this.steeringPointer) return;
      this.steeringPointer = null;
      this.setSteer(0);
    };
    this.steering.addEventListener('pointerup', release);
    this.steering.addEventListener('pointercancel', release);
    this.steering.addEventListener('lostpointercapture', release);

    this.steering.addEventListener('keydown', (event) => {
      if (this.disposed) return;
      if (event.key === 'ArrowLeft' || event.key === 'ArrowRight') {
        event.preventDefault();
        this.setSteer(this.steer + (event.key === 'ArrowLeft' ? -0.25 : 0.25));
      } else if (event.key === 'Home' || event.key === '0') {
        event.preventDefault();
        this.setSteer(0);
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
    }
  }

  private updateFromPointer(event: PointerEvent): void {
    const rect = this.steering.getBoundingClientRect();
    const center = rect.left + rect.width / 2;
    const range = Math.max(28, rect.width * 0.35);
    this.setSteer((event.clientX - center) / range);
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
    this.wheel.style.transform = `rotate(${this.steer * 120}deg)`;
    this.steering.setAttribute('aria-valuenow', this.steer.toFixed(2));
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
