type LandscapeOrientation = ScreenOrientation & {
  lock?: (orientation: 'landscape') => Promise<void>;
};

export class RacingFullscreenController {
  private active = false;
  private disposed = false;
  private nativeFullscreenRequested = false;
  private orientationRequested = false;

  private readonly handleFullscreenChange = () => {
    if (this.disposed) return;
    if (this.active && this.nativeFullscreenRequested && !document.fullscreenElement) {
      void this.exit();
      return;
    }
    this.sync();
  };

  constructor(
    private readonly element: HTMLElement,
    private readonly onChange: (active: boolean) => void,
  ) {
    document.addEventListener('fullscreenchange', this.handleFullscreenChange);
  }

  get isActive(): boolean {
    return this.active;
  }

  async enter(): Promise<void> {
    if (this.disposed || this.active) return;
    this.active = true;
    this.nativeFullscreenRequested = false;
    this.orientationRequested = false;
    this.sync();

    try {
      if (!document.fullscreenElement && typeof this.element.requestFullscreen === 'function') {
        this.nativeFullscreenRequested = true;
        await this.element.requestFullscreen({ navigationUI: 'hide' });
      }
    } catch {
      this.nativeFullscreenRequested = false;
    }

    if (this.disposed) {
      await this.release();
      return;
    }

    try {
      const orientation = screen.orientation as LandscapeOrientation | undefined;
      if (typeof orientation?.lock === 'function') {
        this.orientationRequested = true;
        await orientation.lock('landscape');
      }
    } catch {
      this.orientationRequested = false;
      this.sync();
      return;
    }

    if (this.disposed) {
      await this.release();
      return;
    }
    this.sync();
  }

  async exit(): Promise<void> {
    this.active = false;
    this.nativeFullscreenRequested = false;
    this.sync();
    await this.release();
  }

  dispose(): void {
    if (this.disposed) return;
    this.disposed = true;
    document.removeEventListener('fullscreenchange', this.handleFullscreenChange);
    void this.exit();
  }

  private async release(): Promise<void> {
    if (this.orientationRequested) {
      this.orientationRequested = false;
      try {
        screen.orientation?.unlock();
      } catch {}
    }

    if (document.fullscreenElement === this.element && typeof document.exitFullscreen === 'function') {
      try {
        await document.exitFullscreen();
      } catch {}
    }
  }

  private sync(): void {
    this.element.classList.toggle('racing-fullscreen-active', this.active);
    this.element.closest<HTMLElement>('.screen')
      ?.classList.toggle('racing-screen-fullscreen-active', this.active);
    document.body.classList.toggle('racing-fullscreen-active', this.active);
    this.onChange(this.active);
  }
}
