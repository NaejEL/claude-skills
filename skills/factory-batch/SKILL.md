---
name: factory-batch
description: Batch of specs in parallel — builds several specs at once, each in its own git worktree (up to 4 headless children), then delivers them one at a time in queue order (merge of the target, ship-pr, merge, cleanup). Use when the user wants to run several independent specs faster than /factory-queue, without touching their own worktrees.
disable-model-invocation: true
user-invocable: true
argument-hint: "<glob…> [--parallel N] [--target <branch>] [--autonomy gate|auto] [--resume <id>] [--include-proposed]"
---

# Factory batch — several specs in parallel, a single ship at a time

Build in parallel the specs designated by the globs, each in a git worktree created by the harness, then deliver them **one at a time**. No other skill chains this skill (`disable-model-invocation: true`).

## Deterministic core

Python code (standard library, ≥ 3.9) in `${CLAUDE_SKILL_DIR}/../_core/`: **FB-01** to **FB-08** (`hcore/batch.py`), **FQ** (`queue.py`), **WT** (`worktrees.py`), **CH** (`chain.py`), **SX** (`stops.py`). Call the CLI and follow its JSON; never reimplement. Exit 1 = explicit stop: show the stderr line `STOP: … (see <file>)` as is and stop; the file `.harness/runs/STOP-*.md` gives the resume command. Exit 2 = usage error (`--parallel` not an integer or < 1). `<PY>`: first of `python`, `python3`, `py -3` that answers in under 5 s with a version ≥ 3.9. `K` = `<PY> "${CLAUDE_SKILL_DIR}/../_core/harness.py"`.

## Flow

1. **Policy**: like `/factory-queue run`, `auto` is required (FQ-09, FB-07); a single coordinator per repository (FQ-07).
2. `K batch run --root . <glob…> [--parallel N] [--target <target>] --autonomy auto [--resume <id>] [--include-proposed]` (`<id>`: the batch timestamp or the `factory-batch-<timestamp>` name the journal and the STOP print; only `Status: APPROVED` specs are built unless `--include-proposed` is given; the others are reported ineligible, "not approved") (long call: launch it in the background with the Bash tool and follow `.harness/runs/factory-batch-<timestamp>.jsonl`). `--parallel`: default 2, capped at 4. The core expands and sorts the globs, reports ineligible specs (`not_eligible`), then for each slot: worktree `<repo>.harness-wt/<slug>` on branch `factory/<slug>` from `origin/<target>` (the `worktree.copy` entries of `.claude/harness.json`, the git-ignored per-developer files the build needs, are copied in from the main tree; a git-ignored file the cycle writes is never scope drift) (the spec is transferred there if it differs from the base, the original is moved under `.harness/runs/handoff/`), then a child `factory-run <spec> --deliver-only`.
3. **Ship**: one at a time, in queue order. Before each ship, `origin/<target>` is merged into the local branch (never pushed), a merge and never a rebase, so a resolution made once survives every resume (a branch that already contains the target ships as is); a trivial conflict (regenerable `.knowledge/` artifacts) is resolved. Any other conflict goes to the **conflict resolver** (RS-01 to RS-05, `hcore/resolver.py`): a headless child, on the model of the `batch.resolver` role of `.claude/models.json` (default `sonnet`), edits the conflicted files only, keeping the intent of both sides, runs the project's build and tests and writes its verdict; the core then checks it (positive verdict, no conflict marker left, no other file changed, HEAD and MERGE_HEAD untouched) and commits the merge, which `ship-pr` then reviews like the rest of the branch. A refused resolution, or `chain.resolve_conflicts: false` in `.claude/harness.json`, cancels the merge (resolve it by merging `origin/<target>` into the branch in the worktree, commit, then `--resume`), stops launches, waits for running children then stops with type `conflict`, the resolver's reason in the STOP (the worktree is kept). One resolver attempt per ship and per run; a `--resume` makes a new one. The ship is a child `ship-pr <target> --spec <spec>` in the worktree; PR merged → the worktree's journals are copied under `.harness/runs/wt-<slug>/`, then the worktree and its local branch are deleted (never forced); PR left open → worktree kept; a ship child that exits without a ship-pr run of its own opened no PR: the spec is failed.
4. `--resume <id>` resumes a stopped batch (state `.harness/runs/factory-batch-<timestamp>.state.json`).
On `--resume`, a spec whose previous attempt already delivered (its worktree branch carries the `feat(factory):` commit and its spec there reads `DELIVERED`) goes straight to the ship queue, never rebuilt. A reused worktree's uncommitted work from the previous attempt stays in place: the child is started with `--carry-over`, so the new cycle takes it as its starting point (the Builder completes it, the Verifier sees it whole in `git diff`) and its delivery may commit it (issue #37); a fresh worktree holding only its transferred spec gets the flag too, so that spec does not count as dirt at start, and is never reported as carried over. A child that ends approved but without its delivery commit makes the spec `failed` with the reason, never a rebase `conflict`.
5. Report: state of each spec (merged, left open, failed, ineligible), paths of the worktrees kept, of the journal and of the STOPs.

## Defaults under the `auto` policy

The `--autonomy gate|auto` option (AP-03) applies to this run only, never writes `.claude/harness.json` and is passed to each child (AP-04). This skill raises no gate itself.

## Mandatory rules

- The harness never touches the main worktree nor the user's: every operation requires the path to be in the registry **and** listed by `git worktree list`. Never `prune`, `remove --force`, nor `move`, `lock`, `unlock`.
- A repository whose `origin/<target>` base lacks `.claude/harness/` and `.claude/settings.json` stops (`gate`): "commit the harness files first".
- Never `/factory-batch` on this repository without an explicit request from the user.
