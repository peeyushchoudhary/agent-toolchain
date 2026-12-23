---
goal: S-17
title: Two parked findings
gate: cd install/skills/execution-methodology/tests && python3 -B -m unittest test_rules test_docs && cd ../../../.. && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_records.py' && cd install && ./verify.sh --no-suites
full_gate: cd install && ./install.sh --dry-run && ./verify.sh
milestones:
  M1: {tasks: [T1], e2e: "cd install && ./install.sh --dry-run && ./verify.sh"}
touches: [none]
protected: [install/global.md, install/verify.sh, install/install.sh, install/skills/execution-methodology/scripts/**, docs/decisions/decisions.md]
---

## Outcome

The weekly comparison counts a passing full gate as replaced only when no milestone of its goal closed on its tree (AC1), and the
records test fails when D35's choice changes (AC2). See [spec](spec.md). No script, decision or installed copy changes.

## Tasks

### [x] T1 — Count replaced gates per milestone; assert what D35 chose
writes: docs/runbooks/factory.md, install/skills/execution-methodology/tests/test_rules.py, install/tests/test_records.py
tests-may-change: install/skills/execution-methodology/tests/test_rules.py, install/tests/test_records.py
reads: docs/goals/S-17/spec.md, docs/runbooks/factory.md#weekly-improvement, docs/decisions/decisions.md#d35--the-pilot-and-its-stop-rule-have-ended-s-9, install/tests/test_records.py, install/skills/execution-methodology/tests/test_rules.py
AC1, AC2.
- **Runbook.** In `docs/runbooks/factory.md`, section Weekly improvement, the sentence that defines a replaced gate becomes: each
  passing `full_gate` at close whose tree is none of the trees the goal's milestones closed on, which are the trees of its
  `goal/<id>/<milestone>` tags. The sentences on cause, purpose, samples, minutes and claiming no saving stay as they are.
- **Rules test.** In `test_rules.py`, `test_the_review_order_decision_is_recorded` adds two required phrases to its weekly list:
  `whose tree is none of the trees the goal's milestones closed on` and `` `goal/<id>/<milestone>` tags ``. It also asserts that
  `the one DONE passed on` is absent from the weekly section. Its existing phrases stay.
- **Records test.** In `test_records.py`, `test_d35_ends_the_pilot_and_updates_d29` also finds the section's line starting
  `**Chose:**` and asserts that the paragraph it starts, joined to one line up to the next blank line, holds
  ``A change to `install/` is a goal the founder approves like any other``. Its existing assertions stay.

See each new assertion fail before the runbook change (AC1) or against a copy of the section with the sentence removed (AC2).

## Decisions
- 2026-12-23 T1: built by the chief as a trivial task; both new assertions seen failing first (default).

## Parked
