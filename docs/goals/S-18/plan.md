---
goal: S-18
title: Less waiting, and process sized to the change
gate: cd install/skills/execution-methodology/tests && python3 -B -m unittest test_rules test_docs && cd ../../../.. && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_size.py' && cd install && ./verify.sh --no-suites
full_gate: cd install && ./install.sh --dry-run && ./verify.sh
milestones:
  M1: {tasks: [T1, T2, T3], e2e: "cd install && ./install.sh --dry-run && ./verify.sh"}
touches: [interface]
protected: [install/global.md, install/verify.sh, install/install.sh, install/skills/execution-methodology/scripts/**, docs/decisions/decisions.md#D1-D47]
---

## Outcome

A chief merges a finished goal where the founder's standing authorization line allows it (AC1) and starts the next approved goal (AC2).
Documentation-only changes need no goal and small goals need no plan review (AC3). A task parks 8 hours after its first dispatch without a
commit (AC4). The design is reviewed with the plan, once (AC5). Reviewers do not block on defects that need a dishonest operator (AC6).
`needs:` marks real dependencies only (AC7), and migration proofs are called only when declared (AC8). By the [design](design.md); see
[spec](spec.md). No script, lock, gate order, fix review rule or installed copy changes.

## Tasks

Every word ceiling stays: the always-loaded files together 1,350 words, `close.md` and `planning.md` 400 each, the planning rules 200,
the reviewer body 350. Each task may shorten other sentences of the files it writes to make room, keeping their meaning and every phrase
an existing test asserts. A builder that cannot fit a wording stops and reports; it does not raise a ceiling or drop a rule.

### [ ] T1 — The chief merges where authorized, carries on, and parks a stuck task
writes: install/skills/execution-methodology/SKILL.md, install/skills/execution-methodology/references/close.md, install/skills/execution-methodology/tests/test_rules.py
tests-may-change: install/skills/execution-methodology/tests/test_rules.py
reads: docs/goals/S-18/spec.md, docs/goals/S-18/design.md#interfaces, install/skills/execution-methodology/SKILL.md, install/skills/execution-methodology/references/close.md, install/skills/execution-methodology/tests/test_rules.py
AC1, AC2, AC4, AC5, AC8. Apply design Interfaces 1, 2, 4, 8 and the `SKILL.md` part of 5, in the wording given there.
Do not touch `planning.md`, `design.md`, the agent files or any script.

Tests, in `test_rules.py` class `Close` unless said, each seen failing first:
- `test_a_standing_authorization_line_allows_the_merge`: `close.md` holds the quoted line `Standing authorization: after DONE the chief
  pushes the goal branch, opens the PR, merges it and pushes the goal's tags.`, `Only the founder adds it, and only to a private
  repository`, and `deploy and publish need explicit founder authorization`; `SKILL.md` Authority holds `merge and any push lacking
  the founder's word or standing authorization` and its Resuming section still holds `Pushes require explicit founder authorization`.
- `test_the_chief_starts_the_next_approved_goal`: `SKILL.md` Resuming holds `start the next goal holding an approval tag and an open
  milestone` and `with none, report and stop`; `chief places it only when told` is still in the file.
- Class `Loop`, `test_a_task_parks_eight_hours_after_its_first_dispatch`: loop step 5 holds `8 hours after its first dispatch without
  it` and `states each open task's rounds and hours`; the S-15 phrases its existing test asserts stay.
- `test_proofs_are_called_only_when_declared`: `close.md` holds `where the plan declares test migrations`.
- `test_the_design_is_reviewed_with_the_plan`: `SKILL.md` Review has no line starting `- **design**` and its `plan` bullet holds
  `with design.md when it exists` (code span as written) and `none for a small goal`.

Change an existing assertion only where one of these wordings replaces the text it asserts, and say so in the report.

### [ ] T2 — Small changes, one planning review, real dependencies, and what a reviewer may block on
writes: install/skills/execution-methodology/references/planning.md, install/skills/execution-methodology/references/design.md, install/skills/execution-methodology/agents/reviewer.md, install/skills/execution-methodology/agents/reviewer.toml, install/skills/execution-methodology/tests/test_rules.py
tests-may-change: install/skills/execution-methodology/tests/test_rules.py
reads: docs/goals/S-18/spec.md, docs/goals/S-18/design.md#interfaces, install/skills/execution-methodology/references/planning.md, install/skills/execution-methodology/references/design.md, install/skills/execution-methodology/agents/reviewer.md, install/skills/execution-methodology/agents/reviewer.toml, install/skills/execution-methodology/tests/test_rules.py
gate: cd install/skills/execution-methodology/tests && python3 -B -m unittest test_rules test_docs && cd ../../../.. && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_size.py' && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_install.py' && cd install && ./verify.sh --no-suites
needs: T1
AC3, AC5, AC6, AC7. Apply design Interfaces 3, 6, 7 and the `planning.md` and `references/design.md` parts of 5. `needs: T1` because both
tasks write `test_rules.py`. Do not touch `SKILL.md`, `close.md` or any script. `reviewer.md` and `reviewer.toml` carry the same body text.

Tests, in `test_rules.py` class `Planning` unless said, each seen failing first:
- `test_small_changes_take_a_smaller_process`: `planning.md` holds `is no goal`, `outside docs/goals/` (code span as written),
  `at most two tasks`, `the two-line spec and no plan review` and `joins the next goal`.
- `test_needs_marks_a_real_dependency`: the planning rules hold `only where a task reads or writes what an earlier task writes`.
- `test_one_review_covers_design_and_plan`: `planning.md` step 7 holds `reviews the plan, with the design, once`; `references/design.md`
  Design review holds `at the plan stage` and no longer `before the plan review`.
- Class `FilesAndNames`, `test_a_reviewer_does_not_block_on_a_dishonest_operator`: `reviewer.md` and `reviewer.toml` each hold `needs
  the operator to forge, race or corrupt` under AVOID.

### [ ] T3 — Record the decision, the measured baseline and what to compare
writes: docs/decisions/decisions.md, docs/product/measurements.md, docs/architecture/methodology.md, docs/runbooks/factory.md, docs/runbooks/codex.md, README.md, docs/README.md, install/skills/execution-methodology/tests/test_rules.py
tests-may-change: install/skills/execution-methodology/tests/test_rules.py
reads: docs/goals/S-18/spec.md, docs/goals/S-18/design.md, docs/decisions/decisions.md#d47--the-merge-review-before-the-full-gate-and-a-review-of-every-later-change-s-16, docs/product/measurements.md, docs/architecture/methodology.md, docs/runbooks/factory.md#weekly-improvement, docs/runbooks/codex.md, README.md#current-state
needs: T1, T2
AC1 to AC8, recorded.
- **D48** in `decisions.md`, appended after D47 with its table row (`standing; amends D42's merge authority and D47's stage list`):
  `## D48 — A standing merge authorization, the next approved goal, a small lane and an eight-hour stop (S-18)`, with Chose, Over and
  Why paragraphs. Chose states the eight rules of the design in one sentence each, that the authorization line is the founder's and for
  private repositories, that this public repository has none, and that tasks dispatched before installation keep the old stop rule. D42's
  and D47's table rows gain `amended by D48`; their sections stay byte-identical.
- **Measurements**: a section `## 2026-12-23 — Idle time and waits (S-18)` with these figures and their window (12–23 December):
  `104 of 238 h` with nothing running; `112` chief stops; `37` after a finished goal; `10` for a merge; `15.3 h` of gates on goals
  that changed no code; `33 h` on one task with nothing accepted; and the sentence `No improvement is claimed`.
- **Pages**: `methodology.md` (the close paragraph and the review paragraph), `runbooks/codex.md`, `README.md` Current state and
  `runbooks/factory.md` say the new rules where they restate the old ones; `factory.md` Weekly improvement adds what to compare
  over the next five closed goals: hours with nothing running, chief stops by reason, and gate hours on goals that changed no code.
  `docs/README.md` only if `docs.py index` changes it.

Test, class `FilesAndNames`, `test_the_flow_decision_is_recorded`, seen failing first: the D48 row links `(#d48--` and says `standing`;
D42's and D47's rows say `amended by D48`; the measurements section holds each figure above and `No improvement is claimed`; the weekly
section holds `hours with nothing running` and `chief stops by reason`.

## Decisions

## Parked
