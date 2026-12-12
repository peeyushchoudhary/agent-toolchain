---
summary: Assess local launch documentation for an exact candidate separately from development completion and release authority.
read-when: Preparing a first release or update and interpreting launch evidence
covers: []
last-verified: 2026-12-12
---

# Release preparation

In the selected checkout, `goal.py launch --goal ID --milestone MID` assesses the committed
candidate and optional ignored `.runs/<id>/launch-<mid>.json`. It reuses the eight DONE rows.
JSON output includes `goal`, `milestone`, `head`, `tree`, `failed_rows`, `parked`, `gaps`,
`status` and `authorized`. Status is `incomplete` or `prepared`, and `authorized` is always false.
Incomplete exits 1, prepared exits 0, usage or unreadable project state exits 2.

Prepared requires passing DONE rows, ancestor approval, stable candidate identity, no parked task
anywhere in the goal and a complete matching local record. DONE may allow documented parked tasks.
Launch preparation therefore stays separate. It neither runs extra tests nor changes evidence.

## Evidence and limits

Use version 1 and exact goal, milestone, full HEAD and tree. Declare `mode` as `first` or `update`
and `risk` as `ordinary` or `elevated`. Describe `target`, `journey`, `smoke`, `observe`, `stop`,
`contain` and `recover` with short non-sensitive references. Updates require `previous`, the known
working version. Data, auth or external touches, and elevated risk, require `rehearsal`.
The [runbook](../../runbooks/factory.md#first-launch-and-updates) supplies the JSON shape.

A first release contains exposure and restores safe state without a previous production version.
For hazardous changes rehearse with synthetic data and disposable resources isolated from
production. Missing rehearsal stays a gap. Duplicate keys, unknown fields, blank required strings,
symlinks or mismatched identity prevent preparation. Evidence values are opaque documentation,
never executed or dereferenced, and never echoed in the result.

A human checks the evidence and exact candidate independently. Documentary completeness cannot
authenticate deployment or live behavior. Existing full/E2E receipts, migration proofs and pinned
review remain required. Push, merge, deploy and publish require explicit founder authorization.
