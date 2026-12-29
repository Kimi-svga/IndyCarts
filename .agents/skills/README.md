# Adopted agent skills

Local reference set for IndyCarts. Downloaded from the upstream `main` branches without running install scripts.

## Sources

- `anthropics/skills` at `719bc4d770751e89b8937629f83a2f87bcdef070`
- `mblode/agent-skills` at `340e829872be0f85363f0e863ba966bcd5be287f`
- `jakubkrehel/skills` at `2c72762dbc0c87b787ee4ec3e8c9de2579e57c5a`
- `gwevans/skills` at `0215c2b578d84263fdcf993e3200d635beeb04e6`

## Skills

- `deslop-ui` — removes AI-slop patterns from UI text, layout, behavior, and consistency. MIT; license included in the skill folder.
- `frontend-design` — visual direction, typography, layout and restraint. Apache-2.0; license included in the skill folder.
- `ui-animation` — motion decisions, easing, transitions and motion review. MIT.
- `tidy` — diff and PR review with file/line evidence. MIT.
- `ui-verification` — browser probes and evidence collection. MIT; source attribution is in `NOTICE.md`.
- `better-interface` — cross-discipline interface review. MIT.
- `better-colors` — semantic color tokens, palettes and contrast checks. MIT.
- `better-accessibility` — keyboard, focus, ARIA and WCAG review. MIT.
- `better-layout` — layout, alignment and responsive structure. MIT.
- `better-writing` — interface copy and states. MIT.
- `better-typography` — type scale, spacing and text rendering. MIT.
- `better-ui` — surfaces, icons, radii and visual polish. MIT.
- `better-motion` — motion direction and implementation. MIT.

The Jakub Krehel license is also included as `jakubkrehel-LICENSE`.

## Project-specific skills

These original local skills encode IndyCarts engineering and delivery practices:

- `indycarts-backend` — FastAPI, aiogram, async SQLAlchemy, migrations, transactions, authorization, and focused pytest verification.
- `indycarts-frontend` — strict TypeScript, accessible DOM UI, API contracts, generated-file boundaries, and Vite builds.
- `indycarts-delivery` — evidence-based review, explicit staging, baseline-aware checks, Git branches, draft PRs, and safety gates.

Each skill includes `SKILL.md` and optional `agents/openai.yaml` launcher metadata. Repository instructions and session safety rules take precedence over these skills.

## Scope

Runtime `SKILL.md`, reference/probe files, launcher metadata and optional motion scripts are included. Upstream `evals` directories are excluded. No third-party install script or motion script was executed.

Browser verification requires a running local app and browser automation; it was not run in the sandbox. Repository instructions and session safety rules take precedence over third-party guidance. Do not automatically execute third-party scripts.
