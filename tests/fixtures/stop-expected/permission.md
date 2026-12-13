# STOP — factory-run — permission

## Where
- skill: factory-run
- phase: entry
- run: .harness/runs/factory-run-20260101-000000.jsonl
- spec: specs/SPEC-a.md
- branch: main
- worktree: /work

## Why
Something needs a human.
Second line of the reason.
- Q1 — first
- Q2 — second

## To resume
1. An unattended cycle needed a command its allow list denies (see Why).
2. Add its form to `chain.allowed_tools` of .claude/harness.json (and to ci/factory.sh), or record the project's build and test commands (`build_command`, `test_command` of `skills.software-factory.params`, through `/software-factory --upgrade`) in a form the list already allows.
3. Run the command of the cycle again.

## Command
```
/factory-run specs/SPEC-a.md
```
