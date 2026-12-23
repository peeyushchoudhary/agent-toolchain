---
summary: Select committed work, share heavy checks across independent projects, review private measurements and audit linked worktrees.
read-when: Selecting work across checkouts or coordinating expensive gates
covers: []
last-verified: 2026-12-13
---

# Portfolio and shared checks

Agentic Factory gives a founder and independent chief sessions a local view of selected work.
Run `goal.py portfolio ROOT [ROOT ...]` using the source or installed script. Supply trusted
checkout roots explicitly. The command reads committed plans at HEAD and exact local tags.
It runs no project commands, scans no siblings and writes no project state.

The JSON array follows input order. Each record has `slot`, `state` and `goals`. States are
`ok`, `idle` and `unavailable`. Active goals report `goal`, `milestone`, `approval`, `action`,
`ready` and `parked`. Approval is `absent`, `divergent` or `valid`. Resolve divergent approval
or invalid/blocked dependencies before approval or build. Otherwise approve an unapproved goal,
build ready work or close completed work. Only build actions expose ready IDs.
An ancestor approval tag is valid for this display. Fully tagged goals disappear.
Unavailable roots remain visible while other roots are assessed. Any unavailable input exits 1,
otherwise 0. Output omits paths, task prose and commands. Keep root lists in private local notes.

## Limits and coordination

Dirty local plans are outside the committed view. The chief rechecks dispatch state, dependencies
and overlapping writes. Selection and scheduling remain manual. Finish release blockers and
integrate returned changes before adding work.

For participating heavy checks, those expected to exceed two minutes, use one `--heavy-lock FILE`
with `gate.py check`, `baseline` or `receipt`. The stable absolute regular file belongs in a
trusted private directory outside checkouts. A busy slot prints `gate: waiting for the heavy slot`,
waits without reading or changing evidence, runs once admitted and records its wait. Run it in the
background where the harness limits command time. File/platform errors and a heavy check started
inside another exit 2. Without the option gate behavior is unchanged. Ordinary checks continue
during contention. This cooperative lock covers participating gate invocations only. Inspect a
holder that seems stuck. Check a holder's surviving children after an abnormal exit before rerunning
heavy work. Never discard required checks.

Use `report.py` for a private rolling comparison of heavy-slot waits, runtime and possible repeats
in a checkout's check history. `goal.py cost --json` counts recorded usage across linked worktrees. Use
`workspaces.py audit` to see linked worktree counts across selected roots before previewing a
single verified retirement. The [runbook](../../runbooks/factory.md) covers adoption, recovery
and weekly comparison. Push, merge, deploy and publish require explicit founder authorization.
