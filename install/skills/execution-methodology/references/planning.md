# Planning a goal

1. Interview the founder: users, problem, criteria.
2. Write `docs/goals/<id>/spec.md`.
3. Send a [scout](roles.md) for files, patterns, tests.
4. Write [`design.md`](design.md) unless `touches:` is `none`.
5. Write `plan.md`, each task's `gate:` under 600 s alone over its module's build, named test and
   tests its writes reach. Draft a missing `docs/goals/modules.json` by [modules.md](modules.md),
   committed with the plan; prefer derived gates. Except with `modules`, when `full_gate` already runs
   the milestone's e2e with same assertions and same build, give `e2e` the same command: one
   receipt serves both. Time its `gate` once; `goal.py lint` passes.
6. Unsettled choices: Decisions, or at most five Parked `- Q:` lines; answers become Decisions.
7. The other vendor reviews the plan, with the design, once; resolve findings there.
8. Push, merge, deploy and publish require explicit founder authorization;
   only the founder tags `goal/<id>/approved`, or orders it.

**Small changes.** A change only to `README.md` or Markdown under `docs/`, outside `docs/goals/`, is no
goal: `docs.py lint`, `docs.py links`, the guard, and a PR on the founder's word. A goal of at most two
tasks with `touches: [none]`, no `design.md` and an approved commit adding only its own pages takes the
two-line spec and no plan review.

## Chief's planning rules

MUST
- One session per task: `writes`, `tests-may-change`, `reads:` as `path#anchor` including the pattern to copy, one named test; restarts need only the plan.
- Give `needs:` only where a task reads or writes what an earlier task writes.
- Each criterion: human-verifiable behaviour, instanced by a task's named test.
- Forbid builders wider scope, other tests, new configuration or dependencies.
- Put every magic value, signature, path and test name in the task, only identifiers in packets.
- Resolve spec, design and plan contradictions before dispatch.
- Hand reviewers the diff and criteria, never builders' reports; run gates yourself.
- Give milestones changing what the repository ships a last task writing `README.md`'s Current state.

SHOULD
- Give needed refactors an earlier task; over-explain user-visible effects; under-specify incidentals.

AVOID
- "Consider several approaches", "be thorough", "double-check", verification beyond the named gate.

## Templates

`spec.md`, at most 400 words, or `What changes for the user: nothing` and criteria as tests:

    # <id> spec: <title>
    **Users and problem.**
    **What changes for the user.**
    **Acceptance criteria.**
    - AC1 WHEN <event> THE SYSTEM SHALL <behaviour>.
    **Non-goals.**
    **Constraints.** <stack, data, privacy>

Declare [test migrations](test-migrations.md) before approval. Frontmatter, layout, README, records: [repository.md](repository.md).
