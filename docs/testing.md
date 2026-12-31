# Testing and verification

## Backend

Run tests from the repository root:

```bash
pytest -q
pytest -q --ignore=backend/tests/test_winter_rewards.py
```

For a focused change, run its test file first:

```bash
pytest -q backend/tests/test_event_settings.py
```

`backend/tests/test_winter_rewards.py` has known SQLite failures involving `users.id`. Treat them as a baseline unless a change demonstrates a new failure.

## Frontend

Run frontend checks from `frontend/`:

```bash
npm ci
npm run test:racing
npx tsc --noEmit -p tsconfig.json
npm run build
```

The build runs the backend transform and reads backend settings. Use local non-secret environment values when needed.

Do not commit `frontend/dist/`, `frontend/src/generated/`, or `frontend/node_modules/`.

## Focused history

Keep each commit scoped to one understandable change. Tests and documentation can be separate commits when they should be reviewed or reverted independently. Do not force-push after review.
