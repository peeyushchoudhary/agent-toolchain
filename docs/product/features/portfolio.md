---
summary: Select local work from committed plans and coordinate only expensive checks across participating projects.
read-when: Selecting work across checkouts or coordinating expensive gates
covers: []
last-verified: 2026-12-12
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

For participating heavy checks use one `--heavy-lock FILE` with `gate.py check`, `baseline`
or `receipt`. The stable absolute regular file belongs in a trusted private directory outside
checkouts. Busy admission prints `gate: DEFERRED` and exits 3 before running or changing evidence.
File/platform errors exit 2. Without the option gate behavior is unchanged. Ordinary checks
continue during contention. This cooperative lock covers participating gate invocations only.
Retry after the holder finishes, checking surviving children after an abnormal exit. Never tick
deferred work or discard required checks. The [runbook](../../runbooks/factory.md) covers adoption,
priorities and weekly comparison. Push, merge, deploy and publish require explicit founder authorization.
