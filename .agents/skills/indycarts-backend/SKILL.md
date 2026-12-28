---
name: indycarts-backend
description: Implements and reviews IndyCarts Python backend changes across FastAPI, aiogram 3, SQLAlchemy 2 async services, background tasks, migrations, and pytest. Use for backend, API, bot handlers, database models, clans, economy, cron tasks, or Python bugs; Russian triggers include «backend», «бот», «API», «БД», «кланы», «исправь».
---

# IndyCarts Backend

Use this skill for Python changes in `backend/`. Preserve the existing architecture: FastAPI routers, aiogram routers/keyboards, SQLAlchemy async models, service-layer business logic, and background tasks.

## Before editing

1. Read `CONTRIBUTING.md`, applicable repository guidance, and the target module's nearest siblings.
2. Inspect `git status`, the current branch, and recent commits. Do not overwrite unrelated work.
3. Trace the full path before changing behavior: API/bot entry point → service → model → callers → tests.
4. For bugs, reproduce the concrete failure first. Fix the demonstrated cause rather than a guessed symptom.

## Backend rules

- Use Python 3.12 type hints and Russian docstrings for new public functions, following `CONTRIBUTING.md`.
- Keep database access in async SQLAlchemy sessions. Do not introduce synchronous database calls into async handlers.
- Preserve naive UTC `DateTime` columns. Do not mass-replace `datetime.utcnow()`; mixed naive/aware timestamps break existing queries.
- Make transaction boundaries deliberate. A service that commits in the middle of a multi-step operation can expose partial state; move the commit to the operation owner when needed.
- Use row locking for sensitive read-modify-write operations where the database supports it. Check balance, treasury, membership, role, and idempotency inside the same transaction.
- Put authorization on the server. A hidden button or a frontend role is not an authorization boundary.
- Validate external input with Pydantic models at API boundaries and explicit checks in bot FSM handlers. Return useful errors instead of leaking tracebacks.
- Use `safe_answer`/`safe_render` and existing keyboard patterns in bot handlers. Handle missing users, clans, members, and expired callback state.
- Escape user-controlled text used in HTML bot messages. Do not interpolate raw usernames, reasons, card names, or search input into HTML.
- For schema changes, update models and the existing `init_db`/migration path. Use database `server_default` when raw SQL or other writers must receive a default; Python `default` alone is not a database default.
- Do not add dependencies, audio assets, release tags, deployments, or production configuration changes unless the request explicitly requires them.

## Tests and verification

- Add focused regression tests for behavior that can independently regress: permissions, limits, reset boundaries, transaction results, and API contracts.
- Use the existing `test_db` async fixture. SQLite has a known `BigInteger` autoincrement issue with older models; use explicit IDs in fixtures rather than changing production keys blindly.
- Run the narrowest useful test first, then related suites. Preserve exact commands and exit codes.
- Distinguish new failures from known baseline failures. In this repository, `backend/tests/test_winter_rewards.py` has known SQLite `users.id` failures; never claim the full suite is green while they remain.
- Check imports and OpenAPI routes when routers change. Do not use `app.routes` path assumptions for included routers; use `app.openapi()['paths']`.

## Definition of done

Report the files changed, behavior changed, tests run, and any unverified or baseline failures. Do not claim browser, deployment, migration, or production verification that was not performed.
