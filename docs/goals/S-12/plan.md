---
goal: S-12
title: Agentic Factory for lightweight multi-project development and first releases
gate: python3 -m unittest discover -s install/skills/execution-methodology/tests -t install/skills/execution-methodology/tests -p 'test_rules.py' && python3 -m unittest discover -s install/tests -t install/tests && cd install && ./install.sh --dry-run && ./verify.sh --no-suites
full_gate: cd install && ./install.sh --dry-run && ./verify.sh
milestones:
  M1: {tasks: [T1, T2, T3, T4, T5], e2e: "install/skills/execution-methodology/tests/e2e_run.sh"}
touches: [interface]
protected: [install/global.md, docs/goals/modules.json, install/skills/execution-methodology/scripts/guard.py, install/skills/execution-methodology/scripts/git-hooks.sh]
---

## Outcome

Evolve the product to Agentic Factory. Show eligible work across selected local
repositories, coordinate only expensive checks, and expose the limits of launch
evidence for a first release or update. Ship the PRD, features, runbook and
implementation together. Include a rollout and weekly improvement procedure for
the shared computer. Preserve current installation paths and developer checks.
See the [spec](spec.md) and [design](design.md). No public action or installation
into a founder home is in scope.

## Tasks

### [x] T1 — Coordinate heavy gates across projects
writes: install/skills/execution-methodology/scripts/gate.py, install/skills/execution-methodology/tests/test_gate.py
reads: docs/goals/S-12/spec.md, docs/goals/S-12/design.md#interfaces, install/skills/execution-methodology/scripts/gate.py, install/skills/execution-methodology/tests/test_gate.py, install/skills/execution-methodology/tests/fixtures/goal_fixture.py
tests-may-change: install/skills/execution-methodology/tests/test_gate.py
AC2. Add optional --heavy-lock per design around the whole invocation, including
module and recovery handling. Add a dedicated HeavyGateTest(GateCase) with test_heavy_gate_defers_across_repositories
using two scratch repositories and overlapping processes synchronized by a marker.
Exercise successful release, failed child, busy baseline/check/receipt, ordinary
runs during contention, invalid paths and unchanged evidence. Preserve default
commands, failure propagation, retries and old CLI output. No daemon or local settings.

### [x] T2 — Show committed work in several checkouts
writes: install/skills/execution-methodology/scripts/goal.py, install/skills/execution-methodology/tests/test_goal.py
reads: docs/goals/S-12/spec.md, docs/goals/S-12/design.md#interfaces, install/skills/execution-methodology/scripts/goal.py, install/skills/execution-methodology/tests/test_goal.py, install/skills/execution-methodology/tests/fixtures/goal_fixture.py
tests-may-change: install/skills/execution-methodology/tests/test_goal.py
AC1. Add portfolio in main before ordinary single-goal resolution. Reuse parsing
and readiness rules. Add a dedicated PortfolioTest(RepoCase) with
test_portfolio_keeps_roots_independent covering
multiple repos and a failed input, dirty local edits, no approval, divergent approval,
parked and unknown dependencies, tagged milestones and legacy checkout. Assert
approval independently of action, including absent approval with a bad dependency. Check output
ordering and absence of checkout paths. No discovery, state writes or gate execution.

### [x] T3 — Check release evidence against an exact candidate
writes: install/skills/execution-methodology/scripts/goal.py, install/skills/execution-methodology/tests/test_goal.py
reads: docs/goals/S-12/spec.md, docs/goals/S-12/design.md#interfaces, install/skills/execution-methodology/scripts/goal.py, install/skills/execution-methodology/tests/test_goal.py, install/skills/execution-methodology/tests/fixtures/goal_fixture.py
tests-may-change: install/skills/execution-methodology/tests/test_goal.py
needs: T2
AC3, AC4. Add launch per design using done_rows. Extend DoneTest with
test_launch_separates_done_from_prepared. Cover fresh first and update candidates,
wrong identity, missing and malformed evidence, risky rehearsal, parked work, red
rows, a prior milestone's still-parked task on an otherwise complete later
candidate, and unchanged DONE before and after. Never output local evidence values or
claim that documentary completeness authenticates a deployment or live behavior.

### [x] T4 — Rehearse both installed copies
writes: install/skills/execution-methodology/tests/e2e_run.sh
reads: docs/goals/S-12/spec.md, docs/goals/S-12/design.md#interfaces, install/skills/execution-methodology/tests/e2e_run.sh, install/skills/execution-methodology/tests/fixtures/goal_fixture.py, install/tests/test_install.py
tests-may-change: install/skills/execution-methodology/tests/e2e_run.sh
gate: python3 -m unittest discover -s install/tests -t install/tests
needs: T1, T3
AC1–AC5. Add test_factory_round_trip in the existing shell rehearsal. Exercise
installed portfolio, gate admission, an incomplete and a documented first launch
against the exact disposable candidate. Check both harness homes and retain all
existing assertions, migration proofs, labelled review fixtures and rollback checks.
No authenticated provider, production credentials, network or real deployments.

### [x] T5 — Refactor the product and publish the local workflow in source
writes: README.md, AGENTS.md, docs/README.md, docs/product/prd.md, docs/product/features/portfolio.md, docs/product/features/release-preparation.md, docs/architecture/methodology.md, docs/runbooks/factory.md, docs/runbooks/codex.md, docs/decisions/decisions.md, install/README.md, install/skills/execution-methodology/SKILL.md, install/skills/execution-methodology/references/factory.md, install/skills/execution-methodology/references/close.md, install/skills/execution-methodology/references/planning.md, install/skills/execution-methodology/tests/test_rules.py, docs/architecture/personas.md, docs/architecture/repository-standard.md
reads: docs/goals/S-12/spec.md, docs/goals/S-12/design.md#interfaces, docs/goals/S-12/design.md#rollout-and-weekly-improvement, docs/product/prd.md, docs/architecture/methodology.md#shape, docs/architecture/repository-standard.md, docs/architecture/personas.md#what-each-file-guards-against, install/skills/execution-methodology/references/repository.md, install/skills/execution-methodology/tests/test_rules.py, install/tests/test_size.py, install/skills/execution-methodology/scripts/docs.py, install/skills/execution-methodology/references/roles.md, install/skills/execution-methodology/scripts/goal.py, install/skills/execution-methodology/scripts/gate.py
tests-may-change: install/skills/execution-methodology/tests/test_rules.py
gate: python3 -m unittest discover -s install/skills/execution-methodology/tests -t install/skills/execution-methodology/tests -p 'test_rules.py' && python3 -m unittest discover -s install/tests -t install/tests && cd install && ./install.sh --dry-run && ./verify.sh --no-suites
needs: T4
AC1–AC6. Reframe the PRD and seven-section README, including Current state. Add
feature pages with explicit limits and a first-launch runbook with launch JSON,
trusted lock location, prioritization, lightweight worktrees, coordination under
load, smoke checks, observation, containment, recovery, and elevated risk examples.
Include the shared installation and per-project adoption procedure. Show one
weekly comparison with partial adoption and unknown waiting time. Distinguish
gate duration from wait time. Explain how to keep, adjust or revert one practice
without blocking other projects. Cover these runbook sections in the named test.
Document manual release authority throughout, correcting automatic push language.
Keep execution-methodology as the skill ID. Add an on-demand reference capped at
400 words in SKILL_FILES and REFERENCE_WORDS, and test_factory_instructions_preserve_authority
in test_rules.py. Preserve ceilings. Use empty covers on new pages and regenerate
the index with docs.py, checking pointers. Append D42. No model, installer behavior,
guard changes, product identifiers or launch calendars.

## Decisions

- 2026-12-12 planning: lightweight development with worktrees and current checks,
  extra isolation reserved for risky release work (founder).
- 2026-12-12 planning: use GPT-6.3 Astra high for this instance's reviews in place
  of Claude (founder). Record the true identity locally. Existing row 8 does not
  accept this pair. Do not change its pins, forge a receipt or claim DONE.
- 2026-12-12 planning: one source milestone, compatibility first, no new packages,
  automatic deployments or home installation (default).
- 2026-12-12 planning: use the existing map for T1–T3, installer plus installed
  rehearsal for T4, rules plus installer and non-suite verification for T5. The
  clean full and separate E2E receipts remain required (default).
- 2026-12-12 planning: initial gate timing was invalidated when the design was
  written during the check. The child passed 80 tests but the gate refused the
  changed tree. Repeat after freezing the planning files (default).

- 2026-12-12 planning: unchanged-input repeat of the plan gate passed in 65.60 s,
  80 run / 0 failed / 0 skipped. This is a planning measurement only (default).
- 2026-12-12 planning: design R1 resolved in the proposal by reporting approval
  separately and giving dependency failures precedence. Design R2 covers all
  parked tasks at HEAD across milestones. T2 and T3 test these cases (default).

- 2026-12-12 planning: plan review PASS. R1 uses dedicated test classes to
  avoid inherited reruns. R2 removes the duplicate T4 invocation since installer
  discovery runs the rehearsal. Keep the distinct clean E2E receipt (default).
- 2026-12-12 planning, after review: deliver a best-effort first version, roll
  it out across local projects and improve it from weekly observations (founder).
  AC6 and T5 now cover that procedure. Local adoption follows source verification
  as a distinct operation. No up-front experiment or new service is required.

- 2026-12-12 T1: Wrap gate dispatch in one descriptor lifetime so recovery and module evidence share admission. (default).
- 2026-12-12 T1: Reject paths inside a checkout to keep lock state out of the work and evidence. (default).
- 2026-12-12 T1: Use a temporary local queue while older worktrees lack the lock. Record wait separately from runtime (default).

- 2026-12-12 T2: Share ready_tasks(plan, mid) with next and resume. Sort goals by committed path inside each slot (default).
- 2026-12-12 T2: Require simple identifiers matching goal directories so invalid input cannot expose paths or prose (default).
- 2026-12-12 T2: Filter inherited Git overrides and disable transports and lazy fetching for local portfolio reads (default).

- 2026-12-12 T3: Use stable field and reason names for gaps so the output never echoes private record values (default).
- 2026-12-12 T3: Open each record path component without following symlinks. Reject nonregular records and invalid JSON (default).
- 2026-12-12 T3: Read the committed plan with explicit tag references. Limit Git side effects in the launch process and restore its environment (default).

- 2026-12-12 T4: Reuse the completed fixture and a local clone for distinct portfolio and admission states (default).
- 2026-12-12 T4: Synchronize the two processes with markers and a private lock separate from the outer gate (default).
- 2026-12-12 T4: Record the standalone shell rehearsal with --count none, as in S-8. Check its exit and explicit PASS line (default).

- 2026-12-12 T5: Keep the existing workflow version and installed identifier, with factory guidance loaded on demand (default).
- 2026-12-12 T5: Use a hypothetical weekly comparison to distinguish unknown waits from measured runtime and show a reversible decision (default).
- 2026-12-12 T5: Verify shared source once and use installed-only parity after authorized installation, then verify the selected installed path per checkout (default).
- 2026-12-12 T5: Consolidate decision links to keep the always-loaded files within their existing word limit (default).

- 2026-12-12 T1 R6: Check the parent for a Git directory so a persistent lock cannot occupy an index lock path (default).

- 2026-12-12 T2 R1: Stop at an unmatched closing delimiter before parsing another value (default).

- 2026-12-12 T2 R4: Reject an empty argument before path normalization while keeping explicit dot valid (default).

- 2026-12-12 T2 R5: Share committed touch validation between launch and portfolio without consulting dirty plans (default).

- 2026-12-12 T3 R2: Read the goal tag namespace directly for the two factory commands so branch fallback cannot grant approval or hide milestones (default).

- 2026-12-12 T3 R3: Only launch compares files without configured clean and process drivers. Ordinary done retains Git conversions (default).

- 2026-12-12 follow-up: the founder retains manual installation and migration in
  product projects. Keep the work here local to source and disposable verification.
- 2026-12-12 T5: reopen the documentation pass and include the personas and
  repository standard pages. Recheck the four freshness warnings after the review
  fixes without changing protected files or the freshness rules (default).
- 2026-12-12 M1: the founder closed row 8 by exception for this milestone only.
  Retain the original GPT-6.3 Astra high review and its six verified fixes.
  No second review. Keep the standard checker and report its actual result separately.
- 2026-12-12 T5 R7: the chief identified outdated guidance in the four freshness
  warnings after review. Check both reviewer assignments against the executable
  settings in a regression test and verify freshness at the committed revision (default).

## Parked

- Shared reviewer policy, model benchmarking, generalized sandboxing, real
  installation, product-specific deployment actions and any expansion of authority
  remain outside this goal.
