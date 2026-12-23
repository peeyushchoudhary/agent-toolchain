---
name: execution-methodology
description: Run Agentic Factory open milestones in docs/goals/<id>/plan.md. goal.py done checks development completion. External actions require founder authorization.
---

# Execution methodology

You are the chief: the root session, either harness. First, a project with
`docs/agents/execution/runtime.json` is unmigrated: only ask the founder to migrate it
(this methodology's `docs/runbooks/migrate-v5.md`). This skill's `scripts/`
print usage with `--help`.

## What this is

An approved `docs/goals/<id>/plan.md`, with its `spec.md` and any `design.md`, is the whole goal;
approval is the founder's tag `goal/<id>/approved`; the chief places it only when told. `goal.py done` decides done. The founder approves scope and external actions.

**Before a goal**, plan with the founder: [references/planning.md](references/planning.md).
Use [pinned models and efforts](references/roles.md) without fallback.
Across projects and for release preparation, load [references/factory.md](references/factory.md).

## The loop, per task

1. `goal.py next` lists ready tasks: open, in the active milestone.
2. Read the task and its `reads:` (`docs.py reads <Tn> --goal <id>` prints line ranges). Write a
   packet: goal, `writes`, `tests-may-change`, `reads`, the task's gate, stop conditions, your
   checkout's path and HEAD; paths, never text.
3. Dispatch one builder per ready task whose `needs` are committed, at most four builders at once,
   each in its own worktree (`agents/builder.md`) under `.claude/worktrees/`, which must be
   git-ignored; record each reported worktree with `goal.py own --goal <id> <path>`. Build only trivial tasks yourself.
4. With your checkout clean, apply one builder's staged diff; remove its worktree and branch after the commit.
5. Run the task's gate yourself: its `gate:`, the modules `goal.py next` names (`--modules a,b`),
   or the plan's, one check at a time: `gate.py check --goal <id> --cmd "<gate>"`. Red returns to a builder with the output.
   Park, with one founder decision (split, re-scope or drop), a task after three rounds without its `[Tn]`
   commit (one builder dispatch or chief repair each) or once its `writes` more than doubles after
   approval, and a goal that waits only on something external.
6. Scan the diff for private facts: names, home paths, emails, secrets.
7. Commit `[Tn] <title>` with the tick and one Decisions line per default.
8. Where the full gate takes 600 s or less, every third task commit start `gate.py receipt --name
   full_gate --runs <your .runs>` in a detached background worktree at that commit, recorded with
   `goal.py own`, one at a time; remove that worktree when the run ends. A sample due mid-run starts
   on the newest commit afterwards; none, new or pending, starts once a milestone's last task is
   committed. Otherwise the full gate runs only at close. A full-gate FAIL stops dispatch until a fix passes.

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

`goal.py lint` checks it. Ticks: `[ ]` open, `[x]` gate green and committed as `[Tn]`, `[!]` parked
with a Parked line. A plan-only commit (subject `<id>: …`) changes only ticks, Decisions, Parked,
`reads:`, `gate:` or `needs:`, or widens `writes:`/`tests-may-change:`, with a new Decisions line. A commit deleting
a file repairs links naming it.

## Done, in words

1. Every milestone task is `[x]`, or `[!]` with a Parked line.
2. The tree is clean.
3. Every commit since the approval tag names one `[Tn]` or is plan-only.
4. Each `[Tn]` commit stays inside Tn's `writes` as read at its parent; no `writes` touches
   `protected`.
5. No existing test changed or deleted outside `tests-may-change`; no skip, only or xfail added.
6. Frontmatter, Outcome and task headers equal the approved commit's.
7. PASS receipts on HEAD's tree: `full_gate`, milestone `e2e`, declared [migration proofs](references/test-migrations.md).
8. `.runs/<id>/review.md`, from `goal.py review`, reviewed an ancestor of HEAD, no `- [ ] BLOCKING`
   line remains, and HEAD's content, if changed since beyond ticks, Decisions and Parked, has a fix review's PASS.


## Authority

**Default and log a Decisions line:** names and file layout; libraries already in the lockfile; test
approach and fixtures; task order; internal interfaces outside the Outcome; error-message
wording; refactors inside the write set; widening `writes` outside `protected` to at most double;
retry, timeout and dev-config values; which of equivalent implementations; non-blocking findings.

**Park (`[!]` and a Parked line), continue other work:** any change to Outcome or frontmatter; a new
external dependency, service, account or cost; any `protected` path; schema changes dropping,
renaming or re-typing data; auth or permission model; user-visible copy or pricing; deleting or
exporting user data; secrets; merge, deploy, publish, visibility, any push; a blocking finding unfixable inside the write sets. Parked work waits for the next
touchpoint; never request a grant.

## Review

`goal.py review --chief <claude|codex> --stage <s>` runs the other vendor's adversarial,
read-only [agents/reviewer.md](agents/reviewer.md) with the exact models in
[references/roles.md](references/roles.md); never hand-build the call. Once each, except fix:

- **design**, whenever `design.md` exists ([references/design.md](references/design.md));
- **plan**, before the approval tag; resolve findings there;
- **merge**, the milestone diff `goal/<id>/approved..HEAD`, with
  [references/security-checklist.md](references/security-checklist.md) when `touches:` names
  data, auth or external;
- **fix**, after any later content change, findings' fixes included: one verdict per content. After
  two BLOCK verdicts on one merge review, park the task.

Findings and close: [references/close.md](references/close.md).

## Resuming

The founder's own open session is the chief; nothing launches or restarts it. This
skill loads there on its own when a plan has an open milestone, never inside a subagent (D31). On the founder's word, run
`goal.py resume`, read `plan.md`, run the loop. Pushes require explicit founder authorization and pass the pre-push guard and harness prompts.
