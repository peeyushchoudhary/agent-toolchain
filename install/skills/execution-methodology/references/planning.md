# Planning a goal

1. Interview the founder: users, problem, criteria.
2. Write `docs/goals/<id>/spec.md`.
3. Send a scout for files, patterns and tests ([roles.md](roles.md)).
4. Write `design.md` unless `touches:` is `none` ([design.md](design.md)).
5. Write `plan.md`: one-session tasks, each with `needs:` and a `gate:` under 600 s alone over its
   module's build, named test and tests its writes reach. Lacking `docs/goals/modules.json`,
   draft it by [modules.md](modules.md), committed with the plan; prefer derived gates to `gate:`
   lines. Except with `modules`, when `full_gate` already runs the milestone's e2e with the same assertions and same build,
   give `e2e` the same command: one receipt serves both. Time its `gate` once; `goal.py lint` passes.
6. Ask at most five `- Q:` lines under Parked; answers become Decisions.
7. The other vendor reviews design, then plan; resolve findings there.
8. Push, merge, deploy and publish require explicit founder authorization.
9. Only the founder tags `goal/<id>/approved`, or tells the chief to.

## Chief's planning rules

MUST
- Cut each task to one session: `writes`, `tests-may-change`, `reads:` as `path#anchor` identifiers including the pattern to copy, one named test; fresh sessions restart from the plan alone.
- Write each criterion as human-verifiable behaviour, instanced by a task's named test.
- State what each builder must not do: widen scope, touch other tests, add configuration or dependencies.
- Put every magic value, signature, path and test name in the task text; packets carry identifiers, not text.
- Resolve spec, design and plan contradictions before dispatch; an unsettled choice is a Decisions or `- Q:` line.
- Hand the reviewer the diff and criteria, never the builder's report; run the gate yourself.
- Give a milestone that changes what the repository ships a last task writing `README.md`'s Current state.

SHOULD
- Give a needed refactor its own earlier task.
- Over-explain user-visible effects; under-specify the incidental.

AVOID
- "Consider several approaches", "be thorough", "double-check", or verification beyond the named gate.

## Templates

`spec.md`, at most 400 words, or `What changes for the user: nothing` and the criteria as tests:

```
# <id> spec: <title>
**Users and problem.** <who; what fails today>
**What changes for the user.** <the visible difference>
**Acceptance criteria.**
- AC1 WHEN <event> THE SYSTEM SHALL <behaviour>.
**Non-goals.** <out of scope>
**Constraints.** <stack, data, privacy>
```

`design.md`: `## Structure`, `## Interfaces`, `## Data touched`, `## Smallest change`,
`## Rejected options`.

Declare [test migrations](test-migrations.md) before approval. Frontmatter, layout, README and records: [repository.md](repository.md).
