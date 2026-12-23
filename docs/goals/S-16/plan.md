---
goal: S-16
title: Review first, and review every later change
gate: cd install/skills/execution-methodology/tests && python3 -B -m unittest test_rules test_goal.ReviewRowTest test_goal.ReviewCommandTest
full_gate: cd install && ./install.sh --dry-run && ./verify.sh
milestones:
  M1: {tasks: [T1, T2, T3], e2e: "cd install && ./install.sh --dry-run && ./verify.sh"}
touches: [interface]
protected: [install/global.md, install/verify.sh, install/install.sh, install/skills/execution-methodology/scripts/gate.py, install/skills/execution-methodology/scripts/guard.py, install/skills/execution-methodology/scripts/git-hooks.sh, install/skills/execution-methodology/scripts/migrations.py]
---

## Outcome

The merge review runs before the full gate. When the content to be closed differs from what that review read in more than ticks,
Decisions or Parked lines, DONE needs an independent follow-up review that passed exactly that content, by the interfaces in the [design](design.md). See [spec](spec.md). Gate history plays no
part in that rule. Closing of merge findings, receipts, migration proofs, reviewer models and founder authority stay. No installation, product
repository change or external action.

## Tasks

The local branch `s14-review-first` holds S-14's blocked attempt. Its wording may be reused where it is true of this design; its `late_failures`,
numbered attempts, stdin transport and gate-history code may not. New text says S-16.

### [x] T1 — Require a follow-up review of every later change
writes: install/skills/execution-methodology/scripts/goal.py, install/skills/execution-methodology/tests/test_goal.py, install/skills/execution-methodology/tests/fixtures/goal_fixture.py, install/skills/execution-methodology/tests/e2e_run.sh
tests-may-change: install/skills/execution-methodology/tests/test_goal.py, install/skills/execution-methodology/tests/fixtures/goal_fixture.py, install/skills/execution-methodology/tests/e2e_run.sh
reads: docs/goals/S-16/spec.md, docs/goals/S-16/design.md#interfaces, install/skills/execution-methodology/scripts/goal.py, install/skills/execution-methodology/tests/test_goal.py, install/skills/execution-methodology/tests/fixtures/goal_fixture.py, install/skills/execution-methodology/tests/e2e_run.sh
gate: cd install/skills/execution-methodology/tests && python3 -B -m unittest test_goal.ReviewRowTest test_goal.ReviewCommandTest test_goal.FixReviewTest test_goal.DoneTest test_goal.ModuleRowTest test_goal.SharedReceiptTest test_goal.MigrationGoalTest && ./e2e_run.sh
AC2, AC3, AC4. Build the design's Interfaces except the Samples line. The merge, design and plan stages keep their arguments, packets, files and assertions; T2 alone
changes the shared reviewer text. In
`ReviewRowTest`, tests that accept a fix commit gain a passing fix review, and `test_a_non_fix_commit_after_reviewed_is_named` and
`test_row8_accepts_plan_only_commit_after_review` take the new rule and message; every other assertion stays. New class `FixReviewTest`:
- `test_changed_content_needs_a_passing_fix_review`: a finding fix, a gate fix, a commit whose subject looks plan-only, a widened `writes`, a duplicate task
  field and a changed file mode of `plan.md` are each refused without one and accepted with one; ticks, Decisions and Parked need none;
- `test_a_merge_cannot_hide_unreviewed_content`: diverged branches, one reviewed, merged with either tree;
- `test_gate_history_does_not_change_the_rule`: the same answer with no, passing, failing and unparseable `checks.jsonl` rows;
- `test_one_verdict_per_content`: a second call after PASS or BLOCK is refused, also after an empty task commit or a tick; content changed and
  restored keeps its first verdict; a review under another merge review does not count;
- `test_a_damaged_review_neither_counts_nor_blocks_a_retry`: truncated at every line, edited, wrong model, stage, range or `reviewed:`, a PASS copied
  from other content's file, a PASS with an
  open BLOCKING line, and a reviewer that exits without a verdict;
- `test_concurrent_reviews_keep_the_first_verdict`: two calls on one HEAD, the later one PASS, leave the first BLOCK in place, with
  no earlier file and with a damaged one;
- `test_the_reviewer_gets_the_whole_difference_by_path`: a diff over 2 MB still launches, a changed binary file's bytes are in it, the prompt names the diff, merge review, earlier fix reviews and
  checklist, and HEAD moving during the review refuses the result;
- `test_a_closure_must_name_its_own_finding`: with a passing fix review, a merge closure citing another finding's commit is still refused;
- `test_blocks_are_counted_per_merge_review`: the printed count, with a block under another merge review left out;
- `test_the_key_encoding_is_fixed`: a small fixture tree gives one literal key written in the test;
- `test_the_packet_lists_fix_reviews`.
The rehearsal in `e2e_run.sh` closes a finding after the merge review and shows DONE refused, then reached through a stub reviewer's fix review.

### [x] T2 — Put the review before the full gate
writes: install/skills/execution-methodology/SKILL.md, install/skills/execution-methodology/references/close.md, install/skills/execution-methodology/references/roles.md, install/skills/execution-methodology/references/security-checklist.md, install/skills/execution-methodology/agents/reviewer.md, install/skills/execution-methodology/agents/reviewer.toml, install/skills/execution-methodology/tests/test_rules.py, docs/architecture/methodology.md, docs/architecture/personas.md, docs/runbooks/codex.md, docs/runbooks/factory.md, README.md, .github/images/milestone-flow.svg
tests-may-change: install/skills/execution-methodology/tests/test_rules.py
needs: T1
reads: docs/goals/S-16/spec.md, docs/goals/S-16/design.md#interfaces, docs/architecture/personas.md, install/skills/execution-methodology/SKILL.md, install/skills/execution-methodology/references/close.md, install/skills/execution-methodology/references/roles.md, install/skills/execution-methodology/references/security-checklist.md, install/skills/execution-methodology/agents/reviewer.md, install/skills/execution-methodology/agents/reviewer.toml, install/skills/execution-methodology/tests/test_rules.py, docs/architecture/methodology.md, docs/runbooks/codex.md, docs/runbooks/factory.md, README.md, .github/images/milestone-flow.svg
gate: cd install/skills/execution-methodology/tests && python3 -B -m unittest test_rules && cd ../../../.. && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_size.py' && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_install.py' && cd install && ./verify.sh --no-suites
AC1, AC5. `close.md` carries the design's order, the fix review, "fix, fix review, then the gate again" and parking after two BLOCK verdicts on one merge review.
`SKILL.md`: done row 8, step 8's last-task rule and the Review section's `fix` stage. `reviewer.md` and `reviewer.toml` keep one shared body: the `fix`
subject (each fix, its effect, any loosened test, and whether each earlier finding is closed), and that the recorded task gates are the evidence, since no
milestone receipt exists yet. `roles.md`: one review per stage except `fix`. `personas.md` states the same evidence. The architecture page, both runbooks, the README and its diagram show the
same order. Make room under the word ceilings by shortening, losing no rule: the separate e2e receipt under `full_gate: modules`, the check for jobs before
retiring a worktree and founder authority for each external action stay. Tests: `test_close_reviews_before_the_full_gate`,
`test_the_fix_review_rule_is_stated_everywhere`, `test_two_blocks_park_the_task`,
`test_no_sample_new_or_pending_starts_after_the_last_task`. Models and efforts do not change.

### [x] T3 — Record the decision and what to compare
writes: docs/decisions/decisions.md, docs/product/measurements.md, docs/runbooks/factory.md, README.md, docs/README.md, docs/architecture/methodology.md, install/skills/execution-methodology/tests/test_rules.py
tests-may-change: install/skills/execution-methodology/tests/test_rules.py
needs: T2
reads: docs/goals/S-16/spec.md, docs/goals/S-16/design.md, docs/decisions/decisions.md#d45--a-waiting-heavy-lock-one-shared-receipt-and-a-stop-rule-s-15, docs/product/measurements.md#2026-12-23--december-gate-time-s-15, docs/runbooks/factory.md#weekly-improvement, README.md#current-state, install/skills/execution-methodology/references/repository.md, install/skills/execution-methodology/tests/test_rules.py
gate: cd install/skills/execution-methodology/tests && python3 -B -m unittest test_rules test_docs && cd ../../.. && ./install.sh --dry-run && ./verify.sh --no-suites
AC1, AC2. Append and index D47: the order, the rule, its cost, its accepted limit and why S-14's version was dropped. Add a dated measurement section with the design's
review and gate minutes and the 11 of 14. The runbook's weekly section adds, for the next five closed goals: fix reviews per goal and
their minutes, and passing full gates replaced after review, whose target is zero. Update Current state. Named test:
`test_the_review_order_decision_is_recorded`. Claim no improvement before it is measured.

## Decisions

- 2026-12-23 founder decision: every code change after the merge review needs a follow-up review, fixes of its findings included.
- 2026-12-23 planning: S-16 closes by its own rule: after T1, `done` in this checkout already requires the fix review (default).
- 2026-12-23 planning: a change to any other part of `plan.md` counts as content to review; ticks, Decisions and Parked lines do not (default).
- 2026-12-23 design review: R1, R2, R4 and R6 are closed by judging the content that merges instead of each commit. R3 adds a hash line, R7 an
  exclusive link, R5 keeps the closure's finding name, R8 puts the two-block rule in the design, R9 names the row 8 tests that change (default).
- 2026-12-23 design review, R10: `goal.py review` gains `--stage fix`, `done` row 8 its messages, and `goal.py packet` a list of fix reviews (default).
- 2026-12-23 plan review: R1 ties a file to its own content and R2 publishes under a lock, which closes design R7. R3 puts binary bytes in the diff. R4 names the
  second row 8 test, which closes design R9. R5 stops pending samples too. R6 adds two tests for the two-block rule. R7 widens T1's gate to the classes that use
  row 8 and the packet; its present parts took 159, 186 and 57 s side by side, all passing. R8 adds `personas.md`, R9 and R10 clear up prompts and reads,
  R11 fixes the key's bytes, R12 adds Smallest change (default).
- 2026-12-23 planning: the full gate and `e2e` are one command, since the rehearsal is part of the full gate (default).
- 2026-12-23 T1: a closure's commit must name its own finding, checked per closure; the fix stage exits 1 when a verdict already exists and 2 when there is nothing to review; the diff ignores local Git display settings (default).
- 2026-12-23 T1: its gate passed in 1,046 s on a busy machine, over the 600 s target; its parts take about 610 s. A chief repair renames
  the key test's fixture file, whose name the repository's dangling-names check forbids; T1's gate does not run that check (default).
- 2026-12-23 T2: existing sentences were shortened to stay under the word ceilings, with every rule kept; the fix stage's exit codes and block count are in the Codex runbook; the security checklist names both reviewers (default).
- 2026-12-23 T3: `writes` gains the architecture page, whose summary still says one review per stage and feeds the generated index (default).
- 2026-12-23 T3: D47 amends D29's single review round; the comparison covers goals that use the new order, with review minutes noted privately (default).
- 2026-12-23 merge review: BLOCK with R1 to R10, each code or text finding closed by its own fix commit and test. R1 refuses to replace a verdict it
  cannot read. R2 and R3 give the reviewer the commit list and the security checklist as files inside the checkout. R4 exempts ticks only in task
  headings. R5 says a fix review is never edited. R6 needs a pinned merge review. R10 reruns T1's gate on the final content (default).
- 2026-12-23 fix review 1: BLOCK. R1: the content key names sections as the plan parser does, so `## Tasks (M1)` is Tasks; the frontmatter also counts
  whole, a gap of the same kind the chief found. R2: the checklist copy is renamed into place whole. R3: every replaced full gate counts, samples
  included. R4: all three task gates are run again on the final content before the second fix review (default).
- 2026-12-23 fix review 2: PASS on the final content, with one non-blocking finding, parked (default).

## Parked
- Fix review 2, R1: the runbook's count of replaced full gates compares against the final DONE tree, so a goal with several milestones counts
  an earlier milestone's accepted gate. Compare per milestone in a later goal.
