---
summary: A read-only portfolio, cooperative admission for expensive gates, and a separate launch evidence check.
read-when: Reviewing the factory interfaces and their limits.
covers: []
last-verified: 2026-12-12
---

# S-12 design

## Structure

Keep a chief per active repository and serial integration in each. Across projects,
prefer finishing release blockers and integrating returned changes before starting
more work. While a heavy check runs, other projects can plan, edit, review and run
focused checks. Existing task gates, required samples, full checks, E2E, reviews and
the eight DONE rows remain. The chief schedules work, with no background service.

Expose two read-only commands in the existing authored goal script. Coordinate heavy
runs at the gate entry point. Keep the installed skill identifier and directories for
compatibility. Agentic Factory is the product, execution methodology its workflow.

### Rollout and weekly improvement

Deliver a usable first version and run the existing checks. Once authorized for
local rollout, reconcile any installed differences before replacing shared files.
Install once per harness home. Changing a shared skill can affect all projects at
once. Verify each selected checkout independently and record the version in use,
including blocked or incompatible projects. Coordinate only the heavy checks.
Continue development with existing workflows wherever adoption is blocked.

Use the first week of actual use as the baseline. Each week compare accepted
milestones, time waiting for heavy checks, repairs and founder effort against
comparable work. Use existing records plus brief local notes for missing timings.
Choose one reversible improvement, identify a success measure and a reason to
revert, then evaluate it the following week. With sparse evidence keep observing.
Fix serious regressions immediately. Product release decisions remain separate.

## Interfaces

### Portfolio

`goal.py portfolio ROOT [ROOT ...]` prints one JSON array in input order for trusted,
explicit checkout roots, from any directory. Each record has a one-based `slot`,
`state` (ok, idle or unavailable) and `goals`. Each active goal includes `goal`,
`milestone`, `approval` (absent, divergent or valid), `action` (approve, resolve,
build or close), `ready` (task IDs) and
`parked` (task IDs). Use committed plans at HEAD, exact local tags and existing
dependency logic. Ignore completed goals. An approval tag pointing to an ancestor
of HEAD (including HEAD) is valid for this display. A present tag outside that
history is divergent. Divergent approval, unknown or non-earlier dependencies,
or no ready task with remaining open tasks means resolve, even when approval
is absent. Otherwise absent approval means approve. With valid approval show
build if ready or close if no open tasks remain. Report ready IDs only for build.
Parked tasks remain visible.
This list aids selection only. Recheck current state and overlapping writes at dispatch.
Do not disclose private paths, task prose or commands. Unavailable covers a non-root,
unreadable, malformed or legacy checkout. Continue with other roots, exit 1 for any
unavailable, otherwise 0. Never execute repository scripts, scan siblings, query
providers or modify any project. Git reads are scoped to the requested checkout.

### Heavy checks

`gate.py check|baseline|receipt --heavy-lock FILE` uses an optional absolute path to a
single, stable regular file in a trusted private local directory outside the checkouts.
Chiefs use the same file on this computer for large builds, full suites, service tests
and release rehearsals. Use POSIX nonblocking exclusive flock before reading or
changing run state, through command/module execution and evidence updates. Open or
create with mode 0600, without truncation or following a final symlink. Never unlink.
If busy, print `gate: DEFERRED` and exit 3 without running the command, changing a
receipt, consuming a retry or reporting PASS/FAIL. File or platform errors exit 2.
Omitting the option retains existing behavior. Release ownership on exit. This is
cooperative admission across participating gate processes only. After an abnormal exit
check for surviving children before retrying. Never tick deferred work. Retry the
required gate when the holder finishes, prioritizing a waiting release over a sample.
No busy polling. No lock is needed for ordinary development checks.

### Launch preparation

`goal.py launch --goal ID --milestone MID` prints a JSON object with `goal`,
`milestone`, `head`, `tree`, `failed_rows` (numbers), `parked` (all goal task IDs
currently marked parked at HEAD, including those from earlier milestones),
`gaps` (stable field or reason names), `status` (incomplete or prepared) and
`authorized` (always false). Read the named milestone at HEAD and reuse done_rows.
Any failed row, currently parked task in that goal, missing or non-ancestor approval,
or changed HEAD during assessment prevents prepared. Use exit 1 for incomplete, 0
for prepared and 2 for usage or unreadable project state. An invalid local evidence
record is incomplete. No state change, network, deployment, extra tests or secret reads.

Read an optional local text record at `.runs/<id>/launch-<mid>.json`. Require an
object with exactly the following fields, rejecting duplicate keys and symlinks.
`version` is integer 1. `goal`, `milestone`, `head` (full SHA) and `tree` must match.
`mode` is first or update. `target`, `journey`, `smoke`, `observe`, `stop`,
`contain` and `recover` are nonblank strings. For update require `previous`, a known
working version. Require `rehearsal` for data, auth or external touches, or when
`risk` is elevated. `risk` is required and is ordinary or elevated. Optional
`previous` and `rehearsal`, when present, must be nonblank strings. Use short,
non-sensitive references. No value is a command to execute or a path to dereference.
Never echo those fields. A first release must describe how to disable exposure and
restore safe state with no earlier version. Rehearse hazardous changes with existing
disposable resources and synthetic data, isolated from production. If unavailable,
leave the evidence missing. Prepared reports local documentation completeness only.
A human checks the evidence, candidate identity and release authority independently.

## Data touched

No migration. Keep paths and product-specific launch details out of tracked files.
Use ignored local run storage and one operator-selected lock file. No credential,
customer record, portfolio registry or service configuration is required. Roll back
by ceasing use of the optional interfaces and returning to the previous reviewed
source, retaining all run evidence. Do not overwrite modified harness files.

## Smallest change

Reuse Git, task parsing, existing fixtures, receipts and the founder session.
Document the priority rule instead of adding an autonomous scheduler. Check local
launch evidence only for an explicitly selected candidate. Keep speculative model
changes, a release executor and a portfolio database outside this goal.

## Rejected options

- A lock around every task would serialize independent projects.
- A fixed laptop-wide worker count mistakes one repository's dependency graph for demand.
- A new build system or sandbox for every edit would add setup and teardown to daily work.
- A previous-version-only rollback rule would exclude first launches.
- Renaming the installed skill would break existing repositories and require migration.
