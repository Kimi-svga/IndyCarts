---
name: indycarts-frontend
description: Implements and reviews IndyCarts TypeScript/Vite mini-app changes with strict TypeScript, accessible DOM UI, API typing, racing/Three.js constraints, and production build verification. Use for frontend, UI, TypeScript, CSS, mini app, racing, or Visual Merge; Russian triggers include «frontend», «интерфейс», «гонки», «Visual Merge», «TypeScript».
---

# IndyCarts Frontend

Use this skill for changes in `frontend/`. Preserve the Vite + TypeScript architecture and the existing lazy-loaded racing scene unless the request explicitly requires a different architecture.

## Before editing

- Read repository guidance, `frontend/tsconfig.json`, nearby components/screens, and API types.
- Check the current branch and worktree. Do not mix unrelated feature work into the change.
- Identify the render/lifecycle owner before adding DOM listeners, timers, animation frames, modals, or global references.
- Preserve `Design by Expo`, the existing Google Fonts (`Unbounded`, `Onest`, `JetBrains Mono`), and the current visual system unless asked to change them.

## Frontend rules

- TypeScript is strict with `noUnusedLocals` and `noUnusedParameters`. Remove dead code instead of suppressing checks.
- Type API requests and responses at the boundary. Do not scatter untyped `any` through screens.
- Escape dynamic text before placing it in HTML. Prefer DOM `textContent` for untrusted values; raw `innerHTML` is only for trusted static markup.
- Give interactive controls real buttons, labels, keyboard behavior, visible focus, and appropriate pressed/selected states. Touch controls need pointer cancellation and multi-pointer handling where applicable.
- Handle loading, empty, error, and success states. Do not leave a screen permanently showing a spinner or a placeholder after a failed request.
- Clean up event listeners, timers, animation frames, and global references when a screen unmounts. Return router cleanup functions when required.
- Keep generated files out of hand edits: `frontend/src/generated/`, `frontend/dist/`, and `frontend/node_modules/` are not task source files.
- Preserve lazy scene imports and existing racing controls/transmission behavior unless the task is specifically about racing.
- Do not add audio elements, sound players, or audio assets to this project.

## Verification

- Run `frontend/node_modules/.bin/tsc --noEmit -p frontend/tsconfig.json` after UI/TypeScript changes.
- Run `npm --prefix frontend run build` with the repository's required environment available. The prebuild transform reads backend settings; a missing environment can overwrite generated constants with an empty file. Regenerate with valid dummy local settings if that happens.
- Run `git diff --check` and inspect the final diff for generated artifacts and unrelated changes.
- Browser/WebGL visual testing is unavailable in the basic sandbox. Report UI verification as code/build verification, not as a claim of visual testing.

## Definition of done

Report the changed screens/components, API contracts, checks run, bundle warnings, and anything not visually verified. Do not stage generated output or claim a browser test that did not run.
