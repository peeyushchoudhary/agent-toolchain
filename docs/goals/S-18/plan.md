---
goal: S-18
title: Less waiting, and process sized to the change
gate: cd install/skills/execution-methodology/tests && python3 -B -m unittest test_rules test_docs && cd ../../../.. && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_size.py' && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_records.py' && cd install && ./verify.sh --no-suites
full_gate: cd install && ./install.sh --dry-run && ./verify.sh
milestones:
  M1: {tasks: [T1, T2, T3], e2e: "cd install && ./install.sh --dry-run && ./verify.sh"}
touches: [interface]
protected: [install/global.md, install/verify.sh, install/install.sh, install/skills/execution-methodology/scripts/gate.py, install/skills/execution-methodology/scripts/guard.py, install/skills/execution-methodology/scripts/docs.py, install/skills/execution-methodology/scripts/migrations.py, install/skills/execution-methodology/scripts/git-hooks.sh, docs/decisions/decisions.md#D1-D47]
---

## Outcome

A chief merges a finished goal where the founder's standing authorization line allows it, bound to the commit `done` passed (AC1), and
resumes the next approved goal (AC2). Documentation-only changes need no goal and small goals need no plan review (AC3). A task parks after 8
active hours without a commit (AC4). The design is reviewed with the plan, once (AC5). Reviewers do not block on
defects only a dishonest operator can trigger (AC6). `needs:` marks real dependencies only (AC7), and migration proofs are called only
when declared (AC8). By the [design](design.md); see [spec](spec.md). No lock, gate order, fix review rule or installed copy changes.

## Tasks

Every word ceiling stays: the always-loaded files together 1,350 words, `close.md` and `planning.md` 400 each, the planning rules 200,
the reviewer body 350. Each task may shorten other sentences of the files it writes to make room, keeping their meaning and every phrase
an existing test asserts (`test_rules.py`, `install/tests/test_records.py`). A builder that cannot fit a wording stops and reports; it
does not raise a ceiling or drop a rule.

### [x] T1 — The chief merges where authorized, carries on, and parks a stuck task
writes: install/skills/execution-methodology/SKILL.md, install/skills/execution-methodology/references/close.md, install/skills/execution-methodology/scripts/goal.py, install/skills/execution-methodology/tests/test_rules.py, install/skills/execution-methodology/tests/test_goal.py
tests-may-change: install/skills/execution-methodology/tests/test_rules.py, install/skills/execution-methodology/tests/test_goal.py
reads: docs/goals/S-18/spec.md, docs/goals/S-18/design.md#interfaces, install/skills/execution-methodology/SKILL.md, install/skills/execution-methodology/references/close.md, install/skills/execution-methodology/scripts/goal.py, install/skills/execution-methodology/tests/test_rules.py, install/skills/execution-methodology/tests/test_goal.py
gate: cd install/skills/execution-methodology/tests && python3 -B -m unittest test_rules test_docs test_goal.TaskFieldTest && cd ../../../.. && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_size.py' && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_records.py' && cd install && ./verify.sh --no-suites
AC1, AC2, AC4, AC5, AC8. Apply design Interfaces 1 (except the runbook), 2, 4, 8 and the `SKILL.md` part of 5, in the wording given
there. In `goal.py` change only the one sentence of `cmd_resume`'s message. Do not touch `planning.md`, `design.md`, the agent files
or any other script.

Tests, in `test_rules.py` class `Close` unless said, each seen failing first:
- `test_a_standing_authorization_line_allows_the_merge`: `close.md` holds the quoted line `Standing authorization: after DONE the chief
  pushes the goal branch, opens the PR, merges it and pushes the goal's tags.`, `wait for the founder's word`, `Only the founder adds
  it, and only to a private repository` and `deploy and publish need explicit founder authorization`; `SKILL.md` Resuming still holds
  `Pushes require explicit founder authorization`.
- `test_standing_authorization_is_limited_to_the_completed_goal`: `close.md` holds `It covers that close only`; `SKILL.md` Authority
  holds `merge and any push the founder's word or a goal's standing authorization does not cover` and still `never request a grant`.
- `test_standing_merge_requires_the_done_head`: close step 2 holds `--match-head-commit`.
- `test_the_chief_resumes_the_next_approved_goal`: `SKILL.md` Resuming holds `After a goal's last milestone closes`, `resume the next
  goal holding an approval tag and an open milestone`, `on its own branch` and `with none, report and stop`; `chief places it only when
  told` is still in the file.
- Class `Loop`, `test_a_task_parks_after_eight_active_hours`: loop step 5 holds `8 active hours without it (waits excluded), checked
  mid-build too` and `states each open task's rounds and active hours`, and no `first dispatch`; the
  phrases its S-15 test asserts stay.
- `test_proofs_are_called_only_when_declared`: `close.md` holds `where the goal declares test migrations`.
- `test_the_design_is_reviewed_with_the_plan`: `SKILL.md` Review has no line starting `- **design**` and its `plan` bullet holds
  `with design.md when it exists` (code span as written) and `none for a small goal`.
- `test_goal.py`, class `TaskFieldTest` (beside `test_resume_reports_blocked_dependencies_without_suggesting_close`), `test_resume_points_to_the_close_at_done`: the message of `goal.py resume` holds `close by
  references/close.md` and no `Stop when`.

Change an existing assertion only where one of these wordings replaces the text it asserts, and say so in the report.

### [x] T2 — Small changes, one planning review, real dependencies, and what a reviewer may block on
writes: install/skills/execution-methodology/references/planning.md, install/skills/execution-methodology/references/design.md, install/skills/execution-methodology/agents/reviewer.md, install/skills/execution-methodology/agents/reviewer.toml, install/skills/execution-methodology/tests/test_rules.py
tests-may-change: install/skills/execution-methodology/tests/test_rules.py
reads: docs/goals/S-18/spec.md, docs/goals/S-18/design.md#interfaces, install/skills/execution-methodology/references/planning.md, install/skills/execution-methodology/references/design.md, install/skills/execution-methodology/agents/reviewer.md, install/skills/execution-methodology/agents/reviewer.toml, install/skills/execution-methodology/tests/test_rules.py
gate: cd install/skills/execution-methodology/tests && python3 -B -m unittest test_rules test_docs && cd ../../../.. && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_size.py' && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_records.py' && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_install.py' && cd install && ./verify.sh --no-suites
needs: T1
AC3, AC5, AC6, AC7. Apply design Interfaces 3, 6, 7 and the `planning.md` and `references/design.md` parts of 5. `needs: T1` because both
tasks write `test_rules.py`. Do not touch `SKILL.md`, `close.md` or any script. `reviewer.md` and `reviewer.toml` carry the same body text.

Tests, in `test_rules.py` class `Planning` unless said, each seen failing first:
- `test_small_changes_take_a_smaller_process`: `planning.md` holds `is no goal`, `outside docs/goals/` (code span as written), `a PR on
  the founder's word`, `at most two tasks`, `no design.md` (code span as written), `an approved commit adding only its own pages` and
  `the two-line spec and no plan review`.
- `test_needs_marks_a_real_dependency`: the planning rules hold `only where a task reads or writes what an earlier task writes`, and
  step 5 no longer holds `each with needs:` (code span as written).
- `test_one_review_covers_design_and_plan`: `planning.md` step 7 holds `reviews the plan, with the design, once`; `references/design.md`
  Design review holds `at the plan stage` and no longer `before the plan review`.
- Class `FilesAndNames`, `test_a_reviewer_does_not_block_on_a_dishonest_operator`: `reviewer.md` and `reviewer.toml` each hold `Never
  BLOCKING: a defect only an operator forging, racing or corrupting` inside the MUST section, before `## SHOULD`.

### [x] T3 — Record the decision, the measured baseline and what to compare
writes: docs/decisions/decisions.md, docs/product/measurements.md, docs/product/prd.md, docs/architecture/methodology.md, docs/runbooks/factory.md, docs/runbooks/codex.md, README.md, docs/README.md, install/skills/execution-methodology/tests/test_rules.py
tests-may-change: install/skills/execution-methodology/tests/test_rules.py
reads: docs/goals/S-18/spec.md, docs/goals/S-18/design.md, docs/decisions/decisions.md#d47--the-merge-review-before-the-full-gate-and-a-review-of-every-later-change-s-16, docs/product/measurements.md, docs/product/prd.md, docs/architecture/methodology.md, docs/runbooks/factory.md#weekly-improvement, docs/runbooks/codex.md, README.md
needs: T1, T2
AC1 to AC8, recorded.
- **D48** in `decisions.md`, appended after D47 with its table row (`standing; amends D29's reviews and touchpoints, D42's merge
  authority and D47's stage list`): `## D48 — A standing merge authorization, the next approved goal, a small lane and an eight-hour stop
  (S-18)`, with Chose, Over and Why paragraphs. Chose states the eight rules of the design in one sentence each, that the authorization
  line is the founder's, covers a goal's close only and is for private repositories, and that this public repository has none. The D29,
  D42 and D47 table rows gain `amended by D48`; their sections stay byte-identical.
- **Measurements**: a section `## 2026-12-23 — Idle time and waits (S-18)` with these figures and their window (12–23 December):
  `104 of 238 h` with nothing running; `112` chief stops; `37` after a finished goal; `10` for a merge; `15.3 h` of gates on goals
  that changed no code; `33 h` on one task with nothing accepted; and the sentence `No improvement is claimed`.
- **Pages** say the new rules wherever they restate the old ones: `methodology.md` (its summary, the close paragraph, the review
  paragraph and the `Two founder touchpoints` bullet: approval, and the merge unless the standing line covers it); `prd.md` (requirement
  1's `Review design and plan before founder approval` becomes one review of the plan with its design, none for a small goal; the
  touchpoints sentence); `README.md` (Product requirements and Current state); `runbooks/codex.md` (`it stops when goal.py done prints
  DONE` becomes the close by `references/close.md`); `runbooks/factory.md`, whose Weekly improvement adds what to compare over the next
  five closed goals: hours with nothing running, chief stops by reason, and gate hours on goals that changed no code. `docs/README.md`
  only if `docs.py index` changes it.

Test, class `FilesAndNames`, `test_the_flow_decision_is_recorded`, seen failing first: the D48 row links `(#d48--` and says `standing`;
the D29, D42 and D47 rows say `amended by D48`; the measurements section holds each figure above and `No improvement is claimed`; the
weekly section holds `hours with nothing running` and `chief stops by reason`; `prd.md` no longer holds `Review design and plan before
founder approval`.

## Decisions
- 2026-12-23 plan review: BLOCK, R1 to R21, all resolved in the spec, design and plan before approval; one round, the changes were
  not reviewed again (default). R2: `goal.py resume` no longer says to stop at DONE. R3: without the line the chief waits for the
  founder's word. R4: the authorization covers a goal's close only. R5: the merge is bound to the commit `done` passed. R6, R7: the next
  goal is resumed on its own branch after the last milestone. R8, R9: a small goal has no design and an approval commit holding only its
  pages. R10: the eight hours are checked while waiting. R11: the exception sits in the reviewer's class definition. R12, R13, R18:
  wording. R14 to R17, R21: pages, D29's row and `test_records.py` added. R19, R20: the follow-up rule and the installation exception dropped.
- 2026-12-23 T1: one helper, section(), added to test_rules.py; SKILL.md and close.md shortened without loss of a rule to hold 961 and 400 words; the chief restored the removed-by line's full form (default).
- 2026-12-23 T2: planning.md and the reviewer body shortened to hold 400 and 350 words; the design template's heading list moved to references/design.md and the spec template lost three hints (default).
- 2026-12-23 T3: last-verified dates left as the S-16 commits left them; the architecture summary reworded to stay within 120 words (default).
- 2026-12-23 merge review: PASS with R1 to R4, all non-blocking. R1 and R3 fixed in their own commits; R2 and R4 parked (default).
- 2026-12-23 full gate: FAIL on one test, `test_close_handles_reapproval_after_published_approval`: the chief's R3 fix had shortened a phrase that test asserts and was committed without rerunning the rules tests. The phrase is restored; the fix is reviewed again before the gate (default).
- 2026-12-23 re-approval: the founder approved 8 active hours; the first approved pages said 8 hours from first dispatch, which is
  clock time and would park a task that only waited. AC4, design Interface 4, the Outcome and T1's test now say active hours, counted
  by the chief as an estimate. T1's and T3's wording is amended after the tag; T3's D48 says the same.
- 2026-12-23 fix review 3: PASS with one non-blocking finding, parked (default).

## Parked
- Merge review R2: `close.md` no longer says to keep old reviews; `goal.py review` never overwrites one. Restore the sentence when the file has room.
- Merge review R4: `planning.md` no longer says a needed refactor gets its own task, only an earlier one.
- Fix review 3, R1: the design's rejected-options line cites a 6.2-hour ceiling that the public measurements do not record; it comes from the private council papers.
