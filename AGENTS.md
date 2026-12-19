# AGENTS.md

## What this project is
Water Fairness searches for valve schedules that share water more fairly in intermittent water supply networks. Codex proposes schedule programs, plain code simulates and scores them, a human approves. Details live in docs/; this file is the index.

## Commands
- make setup    install dependencies into .venv
- make check    ruff, mypy, pytest (must pass before any commit)
- make bench    small benchmark used by CI
- make demo     end-to-end demo on a laptop

## Rules that never bend
- Never edit wf/score.py, wf/limits.py or docs/metrics.md during a search run. Changes to them need their own task and a human review.
- Never change a test to make it pass. Fix the code, or stop and explain.
- Never commit secrets, API keys, large binaries or generated run output (runs/ is git-ignored except runs/summary/).

## Definition of done (every task)
1. Work on a branch named after the task ID given in the prompt.
2. Run the task's own checks listed in the prompt.
3. Run make check. Everything must pass.
4. If anything fails, fix and repeat. After three failed attempts, stop, do not commit, and report what failed and why.
5. Commit with a short imperative subject (max 72 chars), a body only if the reason is not obvious, and the trailer "Codex-Task: <task-id>".
6. Push the branch. Report what changed, what you checked, and anything I should look at.
7. Append one line to docs/sessions.csv: date,task_id,model,effort,outcome,notes.

## Code style
Write like a careful computer-science graduate on a small team, not like a code generator.
- Plain, specific names (supply_ratio, zone_valves). No Manager, Handler, Engine or Helper classes unless the thing really is one. No utils.py dumping ground.
- Small functions, flat control flow, early returns. Prefer functions and dataclasses; add a class only when it holds state.
- No abstraction for one implementation: no base classes, interfaces, registries or config options that nothing uses yet.
- Comments explain why, never what. No comments that restate the code, no section banners, no "Step 1" comments.
- Docstrings: one line on public functions. Longer only when the behaviour is surprising. No Args/Returns blocks on obvious functions.
- Catch only exceptions you can handle, where you can handle them. No blanket try/except, no swallowing errors.
- Type hints on public functions. pathlib for paths, logging for output, f-strings for formatting.
- No emoji, no exclamation marks, and none of these words in code, logs or docs: robust, seamless, leverage, utilize, comprehensive, delve, elegant, cutting-edge, powerful.
- Tests are plain pytest functions with names that say what they check. Small fixtures. Use real small networks, not mocks, for hydraulics.
- Keep diffs focused. Do not reformat or rename code you were not asked to touch.
- A TODO must name an issue number.

## Writing style (README, docs, commit messages, UI copy)
Short sentences, concrete numbers with units, no marketing words. Say what the thing does and what it does not do.

## UI rules
This is an engineering tool for water utility staff. It should look like a well-made internal tool or a printed technical report, not a startup landing page.
- Server-rendered pages (FastAPI + Jinja2), plain CSS, small vanilla JS. No CSS framework, no component library.
- Fonts: IBM Plex Sans for text, IBM Plex Mono for numbers, self-hosted. Body 15px.
- Colours: paper #f7f6f2, ink #1b1d1f, rules #d9d6cf, water blue #1f5f8b, shortfall amber #b8741a, below-minimum red #a33a2e. Supply ratio uses the cividis scale (colour-blind safe).
- No gradients, glows, blur, shadows, emoji, icon decorations, hero sections or card grids. Border radius 3px at most. No animation.
- Layout: network map (SVG) on the left, numbers table on the right, run details in a thin top bar.
- Numbers right-aligned in tabular figures, units in column headers.
- The operator schedule page must print cleanly on A4 in black and white.
- Copy is plain and specific: "Zone 4: water 05:00–07:30". Keyboard accessible, WCAG AA contrast.

## Model and effort routing
Build sessions: planning high; routine edits, tests and docs low or medium; debugging hydraulics high; reviewing the scorer or hydraulics xhigh. Runtime routing is defined in wf/router.py and must not be bypassed.

## Where things are
docs/spec.md, docs/metrics.md, docs/assumptions.md, docs/lifecycle.md, docs/codex-usage.md, docs/originality.md, docs/sessions.csv, sessions/.
