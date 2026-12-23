---
name: execution-methodology
description: Run Agentic Factory open milestones in docs/goals/<id>/plan.md. External actions require founder authorization.
---

# Execution methodology

You are the chief: the founder's open root session, either harness. If
`docs/agents/execution/runtime.json` exists, only ask the founder to migrate (this methodology's
`docs/runbooks/migrate-v5.md`). `scripts/` print usage with `--help`.

## The goal

An approved `docs/goals/<id>/plan.md`, with its `spec.md` and any `design.md`, is the whole goal;
approval is the founder's tag `goal/<id>/approved`; the chief places it only when told. `goal.py done` decides done.

**Before a goal**, plan with the founder: [references/planning.md](references/planning.md).
Use [pinned models and efforts](references/roles.md) without fallback.
Across projects or for releases, load [references/factory.md](references/factory.md).

## The loop, per task

1. `goal.py next` lists the active milestone's ready tasks.
2. Read the task and its `reads:` (`docs.py reads <Tn> --goal <id>` prints line ranges). Write a
   packet: goal, `writes`, `tests-may-change`, `reads`, the task's gate, stop conditions, your
   checkout's path and HEAD; paths, never text.
3. Dispatch one builder per ready task whose `needs` are committed, at most four builders at once,
   each in its own worktree (`agents/builder.md`) under git-ignored
   `.claude/worktrees/`; record each with `goal.py own --goal <id> <path>`. Build only trivial tasks yourself.
4. With your checkout clean, apply one builder's staged diff; remove its worktree and branch after the commit.
5. Run the task's gate yourself: its `gate:`, the modules `goal.py next` names (`--modules a,b`),
   or the plan's, one check at a time: `gate.py check --goal <id> --cmd "<gate>"`. Red returns to a builder with output.
   Park, with one founder decision (split, re-scope or drop), a task after three rounds without its `[Tn]`
   commit (one builder dispatch or chief repair each), 8 active hours without it (waits excluded), checked
   mid-build too, or once its `writes` more than doubles after approval, and a goal that waits only on
   something external. A message ending a turn states each open task's rounds and active hours.
6. Scan the diff for private facts: names, home paths, emails, secrets.
7. Commit `[Tn] <title>` with the tick and one Decisions line per default.
8. Where the full gate takes ≤600 s, every third task commit start `gate.py receipt --name
   full_gate --runs <your .runs>` in a detached background worktree at that commit, recorded with
   `goal.py own`, one at a time; remove that worktree when the run ends. A sample due mid-run follows
   on the newest commit; none, new or pending, starts once a milestone's last task is
   committed. Slower full gates run only at close. A full-gate FAIL stops dispatch until a fix passes.

## `plan.md` format

```
---
goal: G-3
title: <outcome>
gate: <per-task command>
full_gate: <milestone command>
milestones:
  M1: {tasks: [T1, T2], e2e: "<real-services command>"}
touches: [none]   # or data, auth, external, interface, ui
protected: [path/**, doc.md#section]
---
## Outcome
## Tasks
### [ ] T1 — <title>
writes: src/a/**, tests/a/**
reads: src/b.py, docs/area.md#section
tests-may-change: tests/a/test_old.py
gate: <this task's command, under 600 s alone>
needs: <earlier task ids>
<what, constraints, the test it adds>
## Decisions
- <date> T1: chose X over Y (default).
## Parked
- <what awaits the founder>
```

`goal.py lint` checks it. Ticks: `[ ]` open, `[x]` committed green as `[Tn]`, `[!]` parked
with a Parked line. A plan-only commit (subject `<id>: …`) changes only ticks, Decisions, Parked,
`reads:`, `gate:` or `needs:`, or widens `writes:`/`tests-may-change:`, with a new Decisions line. A commit deleting
a file repairs links naming it.

## Done

1. Every milestone task is `[x]` or `[!]`.
2. Clean tree.
3. Every commit since the approval tag names one `[Tn]` or is plan-only.
4. Each `[Tn]` commit stays inside Tn's `writes` as read at its parent; no `writes` touches
   `protected`.
5. No existing test changed or deleted outside `tests-may-change`; no skip, only or xfail added.
6. Frontmatter, Outcome and task headers equal the approved commit's.
7. PASS receipts on HEAD's tree: `full_gate`, milestone `e2e`, declared [migration proofs](references/test-migrations.md).
8. `.runs/<id>/review.md` reviewed an ancestor of HEAD, no `- [ ] BLOCKING`
   line remains, and HEAD's content, if changed since beyond ticks, Decisions and Parked, has a fix review's PASS.


## Authority

**Default and log a Decisions line:** names and file layout; lockfile libraries; test
approach and fixtures; task order; internal interfaces outside the Outcome; error-message
wording; refactors inside `writes`; widening `writes` outside `protected` to at most double;
retry, timeout and dev-config values; equivalent implementations; non-blocking findings.

**Park, continue other work:** Outcome or frontmatter changes; new
external dependency, service, account or cost; any `protected` path; schema changes dropping,
renaming or re-typing data; auth or permission model; user-visible copy or pricing; deleting or
exporting user data; secrets; deploy, publish, visibility; merge and any push the founder's
word or a goal's standing authorization does not cover; blocking findings unfixable inside
`writes`. Parked work waits for the next touchpoint; never request a grant.

## Review

`goal.py review --chief <claude|codex> --stage <s>` runs the other vendor's adversarial,
read-only [agents/reviewer.md](agents/reviewer.md); never hand-build the call. Once each, except fix:

- **plan**, with `design.md` when it exists ([references/design.md](references/design.md)), before the
  approval tag; resolve findings there; none for a small goal ([references/planning.md](references/planning.md));
- **merge**, the milestone diff `goal/<id>/approved..HEAD`, with
  [references/security-checklist.md](references/security-checklist.md) when `touches:` names
  data, auth or external;
- **fix**, after any later content change, findings' fixes included: one verdict per content. After
  two BLOCK verdicts on one merge review, park the task.

Findings and close: [references/close.md](references/close.md).

## Resuming

Nothing launches or restarts the chief. This skill loads itself when a plan has an open milestone, never
in a subagent. On the founder's word, run `goal.py resume`, then the loop. After a goal's last milestone
closes, resume the next goal holding an approval tag and an open milestone, lowest id first, on its own
branch; with none, report and stop. Pushes require explicit founder authorization (a goal's close may
have a standing one: [close.md](references/close.md)) and pass the pre-push guard and harness prompts.
