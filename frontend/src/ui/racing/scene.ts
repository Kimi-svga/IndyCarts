import {
  Box3,
  BoxGeometry,
  BufferGeometry,
  CatmullRomCurve3,
  Color,
  ConeGeometry,
  CylinderGeometry,
  DirectionalLight,
  DoubleSide,
  Float32BufferAttribute,
  Fog,
  GridHelper,
  Group,
  HemisphereLight,
  Line,
  LineDashedMaterial,
  Mesh,
  MeshBasicMaterial,
  MeshStandardMaterial,
  Object3D,
  PerspectiveCamera,
  PlaneGeometry,
  RingGeometry,
  Scene,
  SphereGeometry,
  Vector3,
  WebGLRenderer,
} from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import {
  RACING_HEIGHT,
  RACING_WIDTH,
  TRACK_HALF_WIDTH,
  type CarSpec,
  type Point,
  type RaceState,
  type TrackSpec,
} from './logic';

const CAR_VISUAL_SCALE = 1.35;

export class RacingScene {
  private readonly renderer: WebGLRenderer;
  private readonly scene = new Scene();
  private readonly camera: PerspectiveCamera;
  private readonly trackGroup = new Group();
  private readonly carGroup = new Group();
  private readonly cars = new Map<string, Group>();
  private readonly resizeObserver?: ResizeObserver;
  private checkpoints: Mesh[] = [];
  private track: TrackSpec | null = null;
  private trackVersion = 0;
  private cameraInitialized = false;
  private cameraAngle = 0;
  private disposed = false;
  private lastWidth = 0;
  private lastHeight = 0;

  constructor(private readonly canvas: HTMLCanvasElement) {
    this.renderer = new WebGLRenderer({ canvas, antialias: true });
    this.renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
    this.renderer.setClearColor(0x0c0c0c);
    this.camera = new PerspectiveCamera(50, 1, 0.1, 3000);
    this.scene.background = new Color(0x0c0c0c);
    this.scene.fog = new Fog(0x0c0c0c, 650, 1500);
    this.scene.add(this.trackGroup, this.carGroup);
    this.addLights();
    this.addGround();

    if (typeof ResizeObserver !== 'undefined') {
      this.resizeObserver = new ResizeObserver(() => this.resize());
      this.resizeObserver.observe(canvas);
    }
    this.resize();
  }

  setTrack(track: TrackSpec): void {
    this.track = track;
    this.trackVersion += 1;
    this.cameraInitialized = false;
    clearGroup(this.trackGroup);
    clearGroup(this.carGroup);
    this.cars.clear();
    this.checkpoints = [];

    const curve = createTrackCurve(track);
    this.trackGroup.add(createRibbon(curve, TRACK_HALF_WIDTH * 2 + 16, 0x292929, 0.01));
    this.trackGroup.add(createRibbon(curve, TRACK_HALF_WIDTH * 2, 0x171717, 0.03));
    this.trackGroup.add(createCenterLine(curve));
    this.addCheckpoints(track);
    this.addStartLine(track);
    this.addProceduralEnvironment();
    void this.loadEnvironment(track, this.trackVersion);
  }

  render(player: RaceState, bots: readonly RaceState[]): void {
    if (this.disposed || !this.track) return;
    this.resizeIfNeeded();

    for (const bot of bots) this.syncCar(bot);
    this.syncCar(player);
    this.updateCheckpoints(player);
    this.updateCamera(player);
    this.renderer.render(this.scene, this.camera);
  }

  dispose(): void {
    if (this.disposed) return;
    this.disposed = true;
    this.resizeObserver?.disconnect();
    disposeObject(this.scene);
    this.renderer.dispose();
    this.cars.clear();
    this.checkpoints = [];
  }

  private addLights(): void {
    const hemisphere = new HemisphereLight(0xffffff, 0x202020, 2.2);
    const sun = new DirectionalLight(0xffffff, 3);
    sun.position.set(250, 420, 180);
    this.scene.add(hemisphere, sun);
  }

  private addGround(): void {
    const ground = new Mesh(
      new PlaneGeometry(2200, 2200),
      new MeshStandardMaterial({ color: 0x101810, roughness: 1 }),
    );
    ground.rotation.x = -Math.PI / 2;
    ground.position.y = -0.08;
    this.scene.add(ground);

    const grid = new GridHelper(1800, 45, 0x263026, 0x182018);
    grid.position.y = -0.04;
    this.scene.add(grid);
  }

  private addCheckpoints(track: TrackSpec): void {
    for (const point of track.points) {
      const material = new MeshBasicMaterial({
        color: 0x666666,
        side: DoubleSide,
      });
      const checkpoint = new Mesh(new RingGeometry(6, 9, 28), material);
      checkpoint.rotation.x = -Math.PI / 2;
      checkpoint.position.set(point.x - RACING_WIDTH / 2, 0.1, point.y - RACING_HEIGHT / 2);
      this.trackGroup.add(checkpoint);
      this.checkpoints.push(checkpoint);
    }
  }

  private addStartLine(track: TrackSpec): void {
    const start = track.points[0];
    const next = track.points[1] ?? start;
    const angle = Math.atan2(next.y - start.y, next.x - start.x);
    const line = new Mesh(
      new BoxGeometry(1.2, 0.15, TRACK_HALF_WIDTH * 2),
      new MeshBasicMaterial({ color: 0xfafafa }),
    );
    line.position.set(start.x - RACING_WIDTH / 2, 0.12, start.y - RACING_HEIGHT / 2);
    line.rotation.y = -angle;
    this.trackGroup.add(line);
  }

  private addProceduralEnvironment(): void {
    const trunkGeometry = new CylinderGeometry(1.2, 1.6, 8, 6);
    const crownGeometry = new ConeGeometry(6, 18, 7);
    const trunkMaterial = new MeshStandardMaterial({ color: 0x4a3524 });
    const crownMaterial = new MeshStandardMaterial({ color: 0x1f4d2b });

    for (let index = 0; index < 28; index += 1) {
      const angle = index * 2.399;
      const radius = 480 + (index % 5) * 75;
      const tree = new Group();
      const trunk = new Mesh(trunkGeometry, trunkMaterial);
      trunk.position.y = 4;
      const crown = new Mesh(crownGeometry, crownMaterial);
      crown.position.y = 15;
      tree.add(trunk, crown);
      tree.position.set(Math.cos(angle) * radius, 0, Math.sin(angle) * radius);
      this.trackGroup.add(tree);
    }
  }

  private async loadEnvironment(track: TrackSpec, version: number): Promise<void> {
    const loader = new GLTFLoader();
    try {
      const [forest, tents, finish] = await Promise.all([
        loader.loadAsync(assetUrl('decoration-forest.glb')),
        loader.loadAsync(assetUrl('decoration-tents.glb')),
        loader.loadAsync(assetUrl('track-finish.glb')),
      ]);
      if (this.disposed || version !== this.trackVersion) return;
      this.addModelInstances(forest.scene, track, 34, 1);
      this.addModelInstances(tents.scene, track, 26, 2);
      this.addFinishModel(finish.scene, track);
    } catch (error) {
      console.warn('[racing] CC0 environment models could not be loaded', error);
    }
  }

  private addModelInstances(
    source: Object3D,
    track: TrackSpec,
    targetSize: number,
    variant: number,
  ): void {
    const points = track.points.slice(0, -1);
    for (let index = 0; index < 6; index += 1) {
      const point = points[(index * 2 + variant) % points.length];
      const next = points[(index * 2 + variant + 1) % points.length];
      const model = normalizeModel(source.clone(true), targetSize);
      const tangentX = next.x - point.x;
      const tangentY = next.y - point.y;
      const length = Math.hypot(tangentX, tangentY) || 1;
      const side = index % 2 === 0 ? 1 : -1;
      const offset = (TRACK_HALF_WIDTH + 28) * side;
      model.position.x = point.x - RACING_WIDTH / 2 - (tangentY / length) * offset;
      model.position.z = point.y - RACING_HEIGHT / 2 + (tangentX / length) * offset;
      model.rotation.y = index * 0.7;
      this.trackGroup.add(model);
    }
  }

  private addFinishModel(source: Object3D, track: TrackSpec): void {
    const start = track.points[0];
    const next = track.points[1] ?? start;
    const model = normalizeModel(source.clone(true), 24);
    model.position.x = start.x - RACING_WIDTH / 2;
    model.position.z = start.y - RACING_HEIGHT / 2;
    model.rotation.y = -Math.atan2(next.y - start.y, next.x - start.x);
    this.trackGroup.add(model);
  }

  private syncCar(state: RaceState): void {
    let car = this.cars.get(state.car.id);
    if (!car) {
      car = createCarMesh(state.car);
      this.cars.set(state.car.id, car);
      this.carGroup.add(car);
    }
    car.position.set(state.x - RACING_WIDTH / 2, 0.55, state.y - RACING_HEIGHT / 2);
    car.rotation.y = -state.angle;
  }

  private updateCheckpoints(player: RaceState): void {
    this.checkpoints.forEach((checkpoint, index) => {
      const material = checkpoint.material as MeshBasicMaterial;
      const isNext = index === player.nextPoint;
      material.color.setHex(isNext ? 0xfafafa : 0x666666);
      checkpoint.scale.setScalar(isNext ? 1.5 : 1);
    });
  }

  private updateCamera(player: RaceState): void {
    const x = player.x - RACING_WIDTH / 2;
    const z = player.y - RACING_HEIGHT / 2;
    if (!this.cameraInitialized) {
      this.cameraAngle = player.angle;
    } else {
      const difference = Math.atan2(
        Math.sin(player.angle - this.cameraAngle),
        Math.cos(player.angle - this.cameraAngle),
      );
      this.cameraAngle += difference * 0.12;
    }

    const forwardX = Math.cos(this.cameraAngle);
    const forwardZ = Math.sin(this.cameraAngle);
    const speedRatio = Math.min(1, player.speed / player.car.maxSpeed);
    const isPortrait = this.camera.aspect < 1 || window.innerHeight > window.innerWidth;
    const portraitDistance = isPortrait ? 0.82 : 1;
    const distance = (42 + speedRatio * 14) * portraitDistance;
    const height = 24 + speedRatio * 5;
    const desired = new Vector3(
      x - forwardX * distance,
      height,
      z - forwardZ * distance,
    );
    if (!this.cameraInitialized) {
      this.camera.position.copy(desired);
      this.cameraInitialized = true;
    } else {
      this.camera.position.lerp(desired, 0.12);
    }

    const lookAhead = 16 + speedRatio * 12;
    this.camera.lookAt(
      x + forwardX * lookAhead,
      1.2,
      z + forwardZ * lookAhead,
    );
  }

  private resizeIfNeeded(): void {
    if (this.canvas.clientWidth !== this.lastWidth || this.canvas.clientHeight !== this.lastHeight) {
      this.resize();
    }
  }

  private resize(): void {
    if (this.disposed) return;
    const width = Math.max(1, this.canvas.clientWidth);
    const height = Math.max(1, this.canvas.clientHeight || width * 9 / 16);
    this.lastWidth = this.canvas.clientWidth;
    this.lastHeight = this.canvas.clientHeight;
    this.renderer.setSize(width, height, false);
    this.camera.aspect = width / height;
    this.camera.updateProjectionMatrix();
  }
}

function createTrackCurve(track: TrackSpec): CatmullRomCurve3 {
  const first = track.points[0];
  const last = track.points[track.points.length - 1];
  const closed = Math.hypot(first.x - last.x, first.y - last.y) < 0.01;
  const source = closed ? track.points.slice(0, -1) : track.points;
  const points = source.map((point) => toVector(point));
  return new CatmullRomCurve3(points, true, 'catmullrom', 0.15);
}

function createRibbon(
  curve: CatmullRomCurve3,
  width: number,
  color: number,
  height: number,
): Mesh {
  const points = curve.getPoints(180);
  const positions: number[] = [];
  const indices: number[] = [];

  points.forEach((point, index) => {
    const previous = points[(index - 1 + points.length) % points.length];
    const next = points[(index + 1) % points.length];
    const tangent = next.clone().sub(previous).normalize();
    const normal = new Vector3(-tangent.z, 0, tangent.x);
    const left = point.clone().addScaledVector(normal, width / 2);
    const right = point.clone().addScaledVector(normal, -width / 2);
    positions.push(left.x, height, left.z, right.x, height, right.z);

    if (index < points.length - 1) {
      const a = index * 2;
      const b = a + 1;
      const c = a + 2;
      const d = a + 3;
      indices.push(a, c, b, b, c, d);
    }
  });

  const geometry = new BufferGeometry();
  geometry.setAttribute('position', new Float32BufferAttribute(positions, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  return new Mesh(
    geometry,
    new MeshStandardMaterial({ color, roughness: 0.95, side: DoubleSide }),
  );
}

function createCenterLine(curve: CatmullRomCurve3): Line {
  const points = curve.getPoints(180).map((point) => new Vector3(point.x, 0.08, point.z));
  const geometry = new BufferGeometry().setFromPoints(points);
  const line = new Line(
    geometry,
    new LineDashedMaterial({ color: 0x777777, dashSize: 8, gapSize: 12 }),
  );
  line.computeLineDistances();
  return line;
}

function createCarMesh(car: CarSpec): Group {
  const group = new Group();
  const bodyMaterial = new MeshStandardMaterial({ color: car.color, roughness: 0.45 });
  const accentMaterial = new MeshStandardMaterial({ color: car.accent, roughness: 0.4 });
  const darkMaterial = new MeshStandardMaterial({ color: 0x151515, roughness: 0.8 });

  const body = new Mesh(new BoxGeometry(6.8, 0.7, 2.2), bodyMaterial);
  body.position.y = 0.75;
  const nose = new Mesh(new BoxGeometry(2.5, 0.45, 1.35), accentMaterial);
  nose.position.set(3.8, 0.55, 0);
  const cockpit = new Mesh(new BoxGeometry(1.8, 0.65, 1.5), darkMaterial);
  cockpit.position.set(-0.5, 1.3, 0);
  const frontWing = new Mesh(new BoxGeometry(0.5, 0.16, 3.5), accentMaterial);
  frontWing.position.set(4.8, 0.35, 0);
  const rearWing = new Mesh(new BoxGeometry(0.5, 0.18, 3.3), accentMaterial);
  rearWing.position.set(-3.5, 1.3, 0);
  const helmet = new Mesh(new SphereGeometry(0.55, 12, 8), accentMaterial);
  helmet.position.set(-0.4, 1.85, 0);
  group.add(body, nose, cockpit, frontWing, rearWing, helmet);

  const wheelGeometry = new CylinderGeometry(0.85, 0.85, 0.55, 12);
  for (const x of [-2.1, 2.1]) {
    for (const z of [-1.45, 1.45]) {
      const wheel = new Mesh(wheelGeometry, darkMaterial);
      wheel.rotation.x = Math.PI / 2;
      wheel.position.set(x, 0.55, z);
      group.add(wheel);
    }
  }

  group.scale.setScalar(CAR_VISUAL_SCALE);
  return group;
}

function normalizeModel(source: Object3D, targetSize: number): Object3D {
  const box = new Box3().setFromObject(source);
  const size = box.getSize(new Vector3());
  const largest = Math.max(size.x, size.y, size.z);
  if (largest > 0) source.scale.setScalar(targetSize / largest);
  source.updateMatrixWorld(true);
  const scaledBox = new Box3().setFromObject(source);
  source.position.y -= scaledBox.min.y;
  return source;
}

function toVector(point: Point): Vector3 {
  return new Vector3(
    point.x - RACING_WIDTH / 2,
    0,
    point.y - RACING_HEIGHT / 2,
  );
}

function assetUrl(file: string): string {
  return new URL(`racing/models/${file}`, document.baseURI).toString();
}

function clearGroup(group: Group): void {
  for (const child of [...group.children]) {
    group.remove(child);
    disposeObject(child);
  }
}

function disposeObject(object: Object3D): void {
  object.traverse((child) => {
    const renderable = child as Mesh;
    renderable.geometry?.dispose();
    const material = renderable.material;
    if (Array.isArray(material)) material.forEach((item) => item.dispose());
    else material?.dispose();
  });
}
