---
name: factory-queue
description: The project's spec queue — lists the specs in specs/ with their derived status (proposed, blocked, in progress, verified, delivered, merged), their dependencies and their priority, then, with `run`, builds and delivers each eligible spec one after another in headless child processes (factory-run then ship-pr). Use when the user wants to see where their specs stand, or to run the pending specs (for example those written by /audit) without intervening.
user-invocable: true
argument-hint: "[run|check|status] [--only \"a;b\"] [--target <branch>] [--autonomy gate|auto] [--include-proposed] [--attached]"
---

# Factory queue — run the specs, one by one

With no argument, **list** the specs; with `check`, list every wall of an unattended run at once; with `run`, **run** them sequentially, detached from this session (it may last days); with `status`, say where the last run stands. The skill builds nothing itself: each spec is handed to a child `claude -p "/factory-run …"` (fresh context, no question possible), which the Skill tool cannot load (`factory-run` is not invocable by another skill).

## Deterministic core

Python code (standard library, ≥ 3.9) in `${CLAUDE_SKILL_DIR}/../_core/`: **FQ-01** to **FQ-10** (`hcore/queue.py`), **CH** (`chain.py`), **WT** (`worktrees.py`), **SX** (`stops.py`), **AP** (`gates.py`). Call the CLI and follow its JSON; never reimplement. Exit 1 = explicit stop: show the stderr line `STOP: … (see <file>)` as is (the file `.harness/runs/STOP-*.md` says what to do) and stop. Exit 2 = usage error. `<PY>`: first of `python`, `python3`, `py -3` that answers in under 5 s with a version ≥ 3.9. `K` = `<PY> "${CLAUDE_SKILL_DIR}/../_core/harness.py"`.

## List (no argument)

`K queue list --root . [--target <branch>]` returns, for each spec in `specs/*.md` of the current tree and of the registry worktrees, in queue order (topological, then `Priority`, then name): `id`, `title`, `status`, `approved`, `depends_on` and `unsatisfied`, `priority`, `worktree`, `last_run`, `interrupted`, plus `errors` (cycle, unknown dependency: the specs concerned are ineligible) and `warnings` (`git fetch` failure: the local reference is used). Statuses: **merged** (`DELIVERED` on `origin/<target>`), **delivered** (`DELIVERED` locally or in a worktree), **in progress** (active run for less than 2 h; beyond that the run is `interrupted` and the spec takes back the status of its file, eligible again; `K factory-run close --run <id>` closes a dead run at once), **verified** (cycle approved, the spec's `Delivered when:` condition not confirmed yet: not eligible; the core writes `Verified: <run>` under `Status:`, so the delivery commit carries it to every clone and worktree), **blocked** (`BLOCKED` with unanswered questions), **proposed** (or "proposed (answers ready)"). Show a table, the errors and the warnings. `K queue next` returns the next eligible spec.

## Check (`check`)

`K queue check --root . [--target <branch>] [--only "a;b"] --autonomy auto [--include-proposed]` returns `ok`, `blocking` (policy, factory missing, dirty tree, `claude` or `gh` unusable, billing variables, nothing to run), `warnings` (a spec that will stop at "verified" because of its manual `Delivered when:` and the specs it holds back; a live cycle in this same tree; a `Files scope` file a headless cycle cannot write, a secret file outside a test folder or a protected config file such as `.npmrc`, to create before the run) and `will_run`, the specs the run will reach in order. Show **all** of it at once, never one wall at a time.

## Run (`run`)

1. **Policy**: `run` requires `auto` (FQ-09) — `--autonomy auto` or the stamp; otherwise `gate` stop "requires --autonomy auto" (children can raise no question). Gate `factory-run.approval` and co.: never raised here.
2. **Target**: `--target`, otherwise `ship_pr.target` from the stamp, otherwise `origin/HEAD`.
3. **Check first**: run the `check` above and show its result. If a `warnings` entry says a cycle is live in this tree, tell the user the queue will switch branches and pull here, and suggest a dedicated clone (`git clone <remote> <dir>`, then run there); go on only if they confirm.
4. `K queue run --root . --target <target> [--only "a;b"] --autonomy auto [--include-proposed] --detach` (without `--detach` only when the user passes `--attached`). The core runs `check` again (a blocking wall → `gate` stop listing them all), then starts the queue in its own session and returns `pid`, `log` and the `status` command: the queue survives this conversation. Only `Status: APPROVED` specs run, unless the user passes `--include-proposed` (after `/audit`, whose specs are proposed); never add it on your own. Stopping the session or its background task does not stop a detached queue. The loop: next eligible spec (approved, or proposed with the flag; dependencies merged) → child `factory-run <spec> --ship <target>` (CH-01) → back to an up-to-date `<target>`.
   - A child cut by a **usage limit or an API error** is retried after the reset time it gives (else 30 min), up to 6 h of waiting per spec; work left in the tree is kept in a stash named `factory-queue: partial work of <spec> (chain <id>)`.
   - A **failed** spec does not stop the queue: its dependents stay ineligible, the independent specs run. After **3 failures in a row** the queue stops (`child`). At the end, failures give a `child` stop listing each spec and its reason.
   - A PR left open does not stop the queue; its dependents stay ineligible.
5. Report: the `pid`, the `log` and how to follow (`/factory-queue status`); tell the user they can close this session.

## Status (`status`)

`K queue status --root . [--target <branch>]` reads the latest queue run: `state` (running, finished, finished with failures, stopped, dead (interrupted): run it again, it resumes the interrupted spec), `done`, `failed` with reasons, `current` (spec, since, `waiting_until` during a usage limit), `stop` (its STOP file) and `left` with the reason for each. Show it as a short report.

## Defaults under the `auto` policy

The `--autonomy gate|auto` option (AP-03) applies to this run only and never writes `.claude/harness.json`; it is passed to each child (AP-04). This skill raises no gate itself.

## Mandatory rules

- Never launch `factory-run` through the Skill tool nor by hand: only `K queue run` launches the children.
- Never drop or pop a `factory-queue: partial work` stash: the user decides.
- Never delete or move a worktree or a `STOP-*.md` file; never commit or push in place of the core.
- Never `/factory-queue run` on this repository without an explicit request from the user.
