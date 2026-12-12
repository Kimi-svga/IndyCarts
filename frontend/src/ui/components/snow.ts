/**
 * Снег для зимней темы.
 * Три слоя (дальние/средние/ближние). Показ через body.winter .snow-layer.
 */

let initialized = false;

interface SnowConfig {
  count: number;
  sizeMin: number;
  sizeMax: number;
  durationMin: number;
  durationMax: number;
  opacityMin: number;
  opacityMax: number;
}

const LAYERS: SnowConfig[] = [
  { count: 20, sizeMin: 2, sizeMax: 3, durationMin: 12, durationMax: 18, opacityMin: 0.2, opacityMax: 0.4 },
  { count: 25, sizeMin: 3, sizeMax: 5, durationMin: 8,  durationMax: 12, opacityMin: 0.4, opacityMax: 0.6 },
  { count: 10, sizeMin: 5, sizeMax: 8, durationMin: 5,  durationMax: 8,  opacityMin: 0.6, opacityMax: 0.9 },
];

export function initSnow(): void {
  if (initialized) return;
  initialized = true;

  const layer = document.createElement('div');
  layer.className = 'snow-layer';
  layer.setAttribute('aria-hidden', 'true');

  for (const cfg of LAYERS) {
    for (let i = 0; i < cfg.count; i++) {
      const f = document.createElement('div');
      f.className = 'flake';

      const size = cfg.sizeMin + Math.random() * (cfg.sizeMax - cfg.sizeMin);
      f.style.left = Math.random() * 100 + '%';
      f.style.opacity = String(cfg.opacityMin + Math.random() * (cfg.opacityMax - cfg.opacityMin));
      f.style.animationDuration = (cfg.durationMin + Math.random() * (cfg.durationMax - cfg.durationMin)) + 's';
      f.style.animationDelay = -(Math.random() * 12) + 's';

      const inner = document.createElement('span');
      inner.innerHTML = `<iconify-icon icon="lucide:snowflake" width="${size}" height="${size}"></iconify-icon>`;
      inner.style.animationDuration = (1.2 + Math.random() * 2.2) + 's';
      inner.style.animationDelay = -(Math.random() * 4) + 's';

      f.appendChild(inner);
      layer.appendChild(f);
    }
  }

  document.body.appendChild(layer);
  } 
