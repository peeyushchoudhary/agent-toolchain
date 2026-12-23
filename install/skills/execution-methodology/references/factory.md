# Agentic Factory

Use one chief per repository and existing task worktrees. Install `execution-methodology` once
per harness home after reconciling edits. Verify each checkout independently. Blocked adoption
leaves other projects running.

## Select work

`goal.py portfolio ROOT [ROOT ...]` reads committed plans and local tags at trusted roots.
Slots follow input order. Unavailable roots exit 1. Recheck dirty state and overlapping writes.
Finish release blockers, integrate returned work, then select ready tasks.

## Share expensive checks

Give a `gate.py check`, `baseline` or `receipt` expected to exceed two minutes one shared
`--heavy-lock FILE`, one stable absolute regular file outside checkouts and Git metadata. A busy
slot prints `gate: waiting for the heavy slot` and waits; run it in the background where the harness
limits command time. Nested heavy checks exit 2. Never clear `AGENTIC_FACTORY_HEAVY` inside a check.
Stop a gate together with its command. Inspect a holder that seems stuck. Check a holder's surviving
children after an abnormal exit before rerunning heavy work.

## Retire a worktree

Run `workspaces.py audit ROOT [ROOT ...]` offline. After integration, preview
`workspaces.py retire --goal ID --head SHA PATH` from the integrating checkout. Apply with
`--apply --idle` only after checking that no session, job or child uses it. The tool rechecks
recorded identity, ancestry and staged changes. Keep retained paths, including any ignored files,
intact for owner inspection. The tool preserves branches.

## Prepare a candidate

`goal.py launch --goal ID --milestone MID` checks exact HEAD/tree, failed DONE rows, all parked
tasks and evidence gaps in `.runs/<id>/launch-<mid>.json`. Keep required samples, retries, `full_gate`, `e2e`, migration proofs
and review. Record the critical journey, smoke, observation, stop, containment and safe-state recovery.
Updates name the previous working version. Rehearse data, auth, external or elevated risks
in isolation using synthetic data. Prepared means documentary completeness and reports
`authorized` false. A human checks the evidence. Push, merge, deploy and publish require
explicit founder authorization.

Use `report.py` weekly to review heavy-slot wait, runtime, possible nested checks and repository tokens
over its default seven-day window.
Mark missing data unknown. Compare accepted work, repairs and founder effort. Keep, adjust or
revert one practice while retaining required evidence and keeping other projects running.
