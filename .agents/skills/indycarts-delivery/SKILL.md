---
name: indycarts-delivery
description: Reviews, tests, commits, pushes, and opens focused GitHub draft PRs for IndyCarts with explicit file staging, baseline-aware verification, and safety gates. Use for code review, PR preparation, CI follow-up, Git workflow, or release-adjacent requests; Russian triggers include «ревью», «PR», «коммит», «push», «CI», «доставь».
---

# IndyCarts Delivery

Use this skill when the task includes review, verification, commit, push, PR creation, or CI follow-up. It complements `indycarts-backend` and `indycarts-frontend`; it does not replace their technical rules.

## Mode and scope

- Answer-only/review mode: inspect and report with `path:line` evidence. Do not edit, commit, or push.
- Implement mode: complete the requested change end-to-end, then deliver through the connected GitHub integration.
- Follow `CONTRIBUTING.md`: one PR per feature. Do not mix clan, bot, release, racing, or other unrelated work into a skills/docs PR.
- If HEAD belongs to another task's `vibe/` branch, create the new task branch from fresh `origin/main`; do not stack change requests accidentally.

## Git and PR rules

- Inspect `git status`, current branch, remotes, and recent commits before editing or delivery.
- Use the session suffix for `vibe/<short-slug>-<suffix>` branches. Reuse an existing task branch only when it is the targeted work.
- Stage explicit paths only. Never use `git add -A` or `git add .`.
- Exclude `frontend/dist/`, `frontend/node_modules/`, `frontend/src/generated/`, `__pycache__/`, `.pytest_cache/`, and other generated artifacts unless the repository explicitly tracks them.
- Review the staged diff for secrets, unrelated changes, and missing task files before committing.
- Push only the new non-protected task branch. Open a draft PR unless remote delivery is forbidden or the user requests ready-for-review.
- Use a PR title/body file with `gh`; include Summary and Verification when no template exists. Report the PR URL immediately and ask before monitoring CI.
- Do not create a GitHub repository, release, tag, deployment, or production workflow execution without explicit approval.

## Review and verification

- Separate confirmed findings from plausible risks. Every finding needs a concrete file/line and impact; do not report style preferences as bugs.
- Run the narrowest useful tests first, then relevant typecheck/build/integration checks. Preserve exact commands and exit statuses.
- Distinguish baseline failures from regressions. Known `test_winter_rewards.py` SQLite failures must be reported, not hidden or described as a green full suite.
- Never bypass hooks, permissions, sandbox boundaries, approval requirements, or safety rules. Do not force-push to hide a rejected integration state.

## Definition of done

Report what is committed/pushed, the PR URL, checks run, known failures, and any remaining blocker. If delivery failed, say exactly what is local and what remains; never report the task as successfully delivered while a required push or PR operation failed.
