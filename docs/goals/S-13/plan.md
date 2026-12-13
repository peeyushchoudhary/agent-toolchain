---
goal: S-13
title: Session tools and fair heavy checks for independent project queues
gate: cd install/skills/execution-methodology/tests && python3 -B -m unittest test_rules test_goal.CostTest
full_gate: cd install && ./install.sh --dry-run && ./verify.sh
milestones:
  M1: {tasks: [T1, T2, T3, T4, T7, T5, T6], e2e: "install/skills/execution-methodology/tests/e2e_run.sh"}
touches: [interface, data]
protected: [docs/goals/modules.json, install/global.md, install/skills/execution-methodology/scripts/guard.py, install/skills/execution-methodology/scripts/git-hooks.sh]
---

## Outcome

Ship opt-in per-project heavy jobs, fair admission and a session-bound local stdio tool.
Measure repository usage across worktrees and surface queue delays and possible repeated
checks in a private weekly report. Audit linked checkouts and retire verified idle worktrees after integration. Preserve current direct gates, evidence and human authority.
See [spec](spec.md) and [design](design.md). All tasks stay within their writes, named tests
and existing dependencies. No live adoption, new settings, privilege changes or external actions.

## Tasks

### [x] T1 — Queue exact-tree checks fairly across independent project sessions
writes: install/skills/execution-methodology/scripts/jobs.py, install/skills/execution-methodology/scripts/gate.py, install/tests/test_jobs.py
tests-may-change: install/tests/test_jobs.py
reads: docs/goals/S-13/spec.md, docs/goals/S-13/design.md, install/skills/execution-methodology/scripts/gate.py, install/skills/execution-methodology/tests/test_gate.py, install/skills/execution-methodology/tests/fixtures/goal_fixture.py, docs/runbooks/factory.md#coordination-under-load
gate: python3 -B -m unittest discover -s install/tests -p test_jobs.py && cd install/skills/execution-methodology/tests && python3 -B -m unittest test_gate
AC1, AC2. Implement jobs.py run and status per design plus jobs.py acknowledge with status
identity flags and no wait. Acknowledge only a verified interrupted running job. Expose
project_records(state, goal) returning this repository's job dictionaries across its worktrees
including tree, kind, state, queued_at (epoch seconds), wait_s, run_s, command_hash and work
(digest or null). Use distinct per-job leases, fair ordering and short serialized updates.
Validate clean tree at admission and completion. Add only the optional in-process integrity guard to gate.py
before success is recorded. Keep all existing direct calls unchanged.
In test_jobs.py add test_fair_session_jobs with real scratch repositories, deterministic
contention, different sessions, same-session duplicates and conflicting invocations, legacy lock
contention, ordinary checks, priority, stale and unsafe paths, failures, abandoned waiting and
running workers, edit-and-restore, and recovery after checkout removal. Never auto-replay or forge evidence.

### [x] T2 — Attribute model usage across worktrees
writes: install/skills/execution-methodology/scripts/goal.py, install/skills/execution-methodology/scripts/usage.py, install/tests/test_usage.py
tests-may-change: install/tests/test_usage.py
reads: docs/goals/S-13/spec.md, docs/goals/S-13/design.md, install/skills/execution-methodology/scripts/goal.py, install/skills/execution-methodology/tests/test_goal.py, install/skills/execution-methodology/tests/fixtures/goal_fixture.py
gate: python3 -B -m unittest discover -s install/tests -p test_usage.py && cd install/skills/execution-methodology/tests && python3 -B -m unittest test_goal.CostTest
AC4. Implement cost --json per design. Share one aggregation path with human output and
packet. Stream records, ignore malformed rows safely and never emit paths or response IDs.
In test_usage.py add test_worktree_response_accounting using synthetic homes, main and
linked worktrees outside one another, duplicate response IDs, time boundaries, cached
and reasoning subsets, codex-auto-review, Claude, legacy before and after response records, malformed input and
unrelated repositories. Do not change existing tests or review policy.

### [x] T3 — Connect a session to one explicitly bound background check
writes: install/skills/execution-methodology/scripts/session.py, install/tests/test_session.py
reads: docs/goals/S-13/spec.md, docs/goals/S-13/design.md, install/skills/execution-methodology/scripts/jobs.py, install/tests/test_jobs.py, install/skills/execution-methodology/tests/fixtures/goal_fixture.py
gate: cd install/tests && python3 -B -m unittest test_jobs test_session
needs: T1
AC2, AC3. Implement session.py to the design. Restrict the worker to the exact invocation
bound at startup. Use a fresh process with closed protocol streams, bounded submit handoff
and lifecycle cleanup. Fail closed on malformed requests, changed bindings and unknown
methods. Add test_stdio_session_round_trip in test_session.py with a real pipe, a held lock,
duplicate submit, timeout, reconnect after EOF, changed tree, invalid params, notification
silence and private-output assertions. No client config, provider or unrestricted command tool.

### [x] T4 — Report waiting and possible duplicate verification
writes: install/skills/execution-methodology/scripts/report.py, install/tests/test_report.py
reads: docs/goals/S-13/spec.md, docs/goals/S-13/design.md, install/skills/execution-methodology/scripts/jobs.py, install/tests/test_jobs.py, install/skills/execution-methodology/scripts/usage.py, install/skills/execution-methodology/scripts/gate.py, docs/runbooks/factory.md#weekly-improvement
gate: cd install/tests && python3 -B -m unittest test_jobs test_report test_usage
needs: T1, T2
AC5. Implement report.py per design, reading project_records and the current checkout's
.runs/<goal>/checks.jsonl. Restrict days to integers 1–365. Use nearest-rank p95. Report
coverage and unknown timings explicitly. Emit aggregate JSON or self-contained offline HTML.
Add test_private_wait_report in test_report.py covering a fixed window, malformed records,
cross-project and tree isolation, same-tree command and work-key matches, incomplete and
unknown durations, windowed repository usage, privacy, no double counting and unchanged gate evidence. No log crawling.

### [x] T7 — Audit and retire verified idle worktrees after integration
writes: install/skills/execution-methodology/scripts/workspaces.py, install/skills/execution-methodology/scripts/goal.py, install/tests/test_workspaces.py, README.md, docs/architecture/methodology.md, docs/architecture/repository-standard.md, docs/runbooks/factory.md
needs: T2
reads: docs/goals/S-13/spec.md, docs/goals/S-13/design.md, install/skills/execution-methodology/scripts/goal.py, install/skills/execution-methodology/tests/test_goal.py, install/skills/execution-methodology/tests/fixtures/goal_fixture.py, install/tests/test_map.py
tests-may-change: install/tests/test_workspaces.py
gate: python3 -B -m unittest discover -s install/tests -p test_workspaces.py
AC7. Implement workspaces.py audit and retire per design. Reuse the existing Git and
ownership helpers. In test_workspaces.py add test_retire_only_integrated_worktree with
multiple disposable repositories, offline audit, real ownership ledger, retained hazards,
recheck between preview and apply, staged-only proof, missing registration and retained
branches. No existing consumer cleanup, network, branch deletion, global pruning or settings.

### [x] T5 — Rehearse session jobs in both installed copies
writes: install/skills/execution-methodology/tests/e2e_run.sh
reads: docs/goals/S-13/spec.md, docs/goals/S-13/design.md, install/skills/execution-methodology/tests/e2e_run.sh, install/tests/test_install.py, install/skills/execution-methodology/scripts/jobs.py, install/skills/execution-methodology/scripts/session.py, install/skills/execution-methodology/scripts/report.py, install/skills/execution-methodology/scripts/workspaces.py, install/skills/execution-methodology/scripts/goal.py
tests-may-change: install/skills/execution-methodology/tests/e2e_run.sh
gate: python3 -B -m unittest discover -s install/tests -t install/tests
needs: T2, T3, T4, T7
AC2, AC3, AC4, AC5, AC6, AC7. Add test_session_factory_round_trip to the existing disposable rehearsal. Exercise
both installations through stdio and local Git. Submit, wait, reconnect, check the exact
receipt and inspect usage and report output. Exercise audit and retirement preview on a disposable checkout. Preserve all existing assertions, counts,
rollback checks and fixtures. No credentials, provider traffic or real home changes.

### [x] T6 — Ship operating guidance for session checks and worktree cleanup
writes: README.md, docs/product/prd.md, docs/product/features/portfolio.md, docs/architecture/methodology.md, docs/architecture/repository-standard.md, docs/runbooks/factory.md, docs/runbooks/codex.md, docs/decisions/decisions.md, install/README.md, install/skills/execution-methodology/references/factory.md, install/skills/execution-methodology/tests/test_rules.py
reads: docs/goals/S-13/spec.md, docs/goals/S-13/design.md, docs/goals/modules.json, docs/product/prd.md, docs/product/features/portfolio.md, docs/runbooks/factory.md, docs/architecture/methodology.md#shape, docs/architecture/repository-standard.md, install/skills/execution-methodology/references/repository.md, install/skills/execution-methodology/references/factory.md, install/skills/execution-methodology/tests/test_rules.py, install/skills/execution-methodology/scripts/jobs.py, install/skills/execution-methodology/scripts/session.py, install/skills/execution-methodology/scripts/report.py, install/skills/execution-methodology/scripts/usage.py, install/skills/execution-methodology/scripts/workspaces.py, install/skills/execution-methodology/scripts/goal.py, install/skills/execution-methodology/scripts/docs.py, README.md
tests-may-change: install/skills/execution-methodology/tests/test_rules.py
gate: python3 -B -m unittest discover -s install/skills/execution-methodology/tests -t install/skills/execution-methodology/tests -p 'test_rules.py' && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_size.py' && cd install && ./install.sh --dry-run && ./verify.sh --no-suites
needs: T5
AC1–AC7. Update README Current state and components, PRD, portfolio, architecture and runbook,
install notes and on-demand reference. Give a local binding example, a session reconnect and
interruption recovery, project fairness and limits, time windows, token units and missing data.
Describe reviewing nested checks without dropping required gates and comparing one practice
weekly. Append the next decision. Preserve seven sections and existing ceilings. Document a worktree audit,
post-integration retirement and safe fallback for kept paths. Include this in the reference. Add
test_session_factory_operating_contract in test_rules.py. Retain generated navigation and
all previous checks. No product details, personal paths, automatic registration or new authority.

## Decisions

- 2026-12-13 planning: the founder authorized a local approval tag after review and checks,
  and the built-in read-only Codex GPT-6.3 Astra medium reviewer for all three S-13 stages.
  Record the same-vendor exception privately. Preserve shipped reviewer policy.
- 2026-12-13 planning: bind one clean command per local tool instance. Keep the existing
  heavy lock and one slot. Automatic desktop wake, tuning slot count and modifying consumer
  plans wait for separate evidence and scope (default).
- 2026-12-13 planning: use focused task gates for new modules and the existing cost tests,
  installer rehearsal for T5 and contract checks for T6. Map the added tools before approval. The planning gate passed 44 tests in 2 seconds (default).

- 2026-12-13 design review: R1 keeps legacy prefixes, R2 and R4 allow scoped
  recovery from another checkout, R3 adds a tracked-file integrity check inside
  the gate before success, R5 aligns the weekly usage window (default).

- 2026-12-13 plan review: R1, R2 and R4 extend the existing install module at planning,
  keep its command and inventory, and place new tests under install/tests. R3 covers
  legacy usage returning later. R5 places cross-project priority under T1 (default).
- 2026-12-13 founder addition before approval: add AC7 and T7 after confirming linked
  worktree buildup. Keep existing task IDs. The chief reviewed this incremental scope
  against the existing ownership and cleanup rules after the one design and plan round.
  Retire only explicitly idle verified targets. No live project cleanup (default).

- 2026-12-13 T2: Use inclusive ref time, null for unavailable measures and legacy slug matching when a Claude record has no checkout (default).

- 2026-12-13 T1: Use a private existing state directory, a 100 ms worker wait outside the lock and join identical submissions (default).

- 2026-12-13 T7: Read the shared timestamp helper from usage after the integration gate caught its move. Use precise staged entries and registration age where available (default).

- 2026-12-13 T7: Add regression coverage for older combined ownership removal records found during the offline audit. These records can only revoke ownership (default).

- 2026-12-13 T3: Bind one command per stdio connection and bound its worker handoff to two seconds. A session can reconnect to an accepted job (default).

- 2026-12-13 T4: Use an inclusive rolling cutoff and separate queue and checkout summaries to avoid summing overlapping evidence (default).

- 2026-12-13 T5: Use a held fixture lock, a distinct receipt command and synthetic worktree telemetry in both disposable installations (default).

- 2026-12-13 T6: Keep the default priority normal and detailed client setup in the runbook to respect the short on-demand reference ceiling (default).

- 2026-12-13 T1 merge review R3, R4, R7 and R9: add regressions in the new queue suite.
  Verify the checkout binding again, bound lock acquisition on status and reject duplicate
  ledger keys. The optional integrity callback on gate.main and gate.evaluate checks tracked
  identities before success is recorded. Direct callers retain their prior behavior (default).
- 2026-12-13 T2 merge review R5, R6 and R8: extend the new usage suite for counter order,
  repeated responses and ambiguous sibling slugs. Preserve previously counted usage (default).
- 2026-12-13 T7 merge review R1 and R2: include goal.py after T2 to bind ownership to
  the original Git registration across filesystems. Preserve old ledger records for audit.
  Retain both sides of nested linked checkouts and update the affected operating guidance
  with the registration requirement before T6 guidance is considered final (default).

## Parked
