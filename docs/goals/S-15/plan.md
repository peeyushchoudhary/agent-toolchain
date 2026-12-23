---
goal: S-15
title: A waiting lock, no queue, one shared receipt and current models
gate: cd install/skills/execution-methodology/tests && python3 -B -m unittest test_rules test_goal.SharedReceiptTest
full_gate: cd install && ./install.sh --dry-run && ./verify.sh
milestones:
  M1: {tasks: [T1, T2, T3, T4, T5], e2e: "cd install && ./install.sh --dry-run && ./verify.sh"}
touches: [interface]
protected: [install/global.md, install/verify.sh, install/skills/execution-methodology/scripts/guard.py, install/skills/execution-methodology/scripts/git-hooks.sh, install/skills/execution-methodology/scripts/workspaces.py, install/skills/execution-methodology/scripts/usage.py]
---

## Outcome

A busy heavy check waits instead of polling, and the unused job queue and session tool are gone. A gate that contains
the e2e suite needs one receipt. Work that is not converging is parked with one founder decision. Builder, reviewer and scout
run the models and efforts in the [design](design.md), in both harnesses. See [spec](spec.md). `gate: DEFERRED` with
exit 3, `jobs.py`, `session.py` and `report.py --state` with its `queued_jobs` field are removed interfaces. The close order, DONE's rules, exact-tree
receipts, the merge review and founder authority stay. No installation, product repository change or external action.

## Tasks

T1 to T3 port reviewed work from the local branch `s14-review-first`; read a source commit with `git show <commit> -- <path>`. Port only
what the task names. Nothing about a `fix` review stage, a late failure or reviewing before the full gate may come across, and new text says
S-15, not S-14.

### [x] T1 — Wait for the heavy slot instead of deferring
writes: install/skills/execution-methodology/scripts/gate.py, install/skills/execution-methodology/tests/test_gate.py, install/skills/execution-methodology/tests/fixtures/goal_fixture.py, install/skills/execution-methodology/tests/e2e_run.sh, install/skills/execution-methodology/tests/test_rules.py, install/skills/execution-methodology/references/factory.md, install/tests/test_jobs.py, docs/runbooks/factory.md, docs/architecture/methodology.md, docs/product/features/portfolio.md, README.md, .github/images/shared-checks.svg, .github/images/shared-checks.gif
tests-may-change: install/skills/execution-methodology/tests/test_gate.py, install/skills/execution-methodology/tests/fixtures/goal_fixture.py, install/skills/execution-methodology/tests/e2e_run.sh, install/skills/execution-methodology/tests/test_rules.py, install/tests/test_jobs.py
reads: docs/goals/S-15/spec.md, docs/goals/S-15/design.md#interfaces, install/skills/execution-methodology/scripts/gate.py, install/skills/execution-methodology/tests/test_gate.py, install/skills/execution-methodology/tests/e2e_run.sh, install/skills/execution-methodology/tests/fixtures/goal_fixture.py, docs/runbooks/factory.md#coordination-under-load, docs/architecture/methodology.md#shape, README.md#current-state
gate: cd install/skills/execution-methodology/tests && python3 -B -m unittest test_gate test_rules && cd ../../../.. && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_jobs.py' && install/skills/execution-methodology/tests/e2e_run.sh && cd install && ./verify.sh --no-suites
AC1. Port `661be2f`, then its corrections `d7a0a07`, `73499e2` and `5428f5f`. Named test: `test_heavy_gate_waits_across_repositories`, which
replaces `test_heavy_gate_defers_across_repositories` and keeps its stable-inode, path-refusal and ordinary-check assertions. Also carry
`test_nested_heavy_gate_is_refused`, `test_wait_is_recorded_when_all_module_receipts_are_kept`, the killed-waiter and failed-holder cases and the
proof that this repository's suites pass under a held lock. Every wait in a test is bounded, and the interrupted-waiter test must pass whether
or not the caller ignores SIGINT. Pages say: take the lock only for checks expected to exceed two minutes, run them in the background where
the harness limits command time, inspect a holder that seems stuck, look for surviving children after a holder exits abnormally, never clear
`AGENTIC_FACTORY_HEAVY` inside a check, and stop a gate together with its command. The design accepts the two limits behind the last two rules.
The ceiling on `references/factory.md` is 400 words and the queue text still fills it, so here that file takes only `661be2f`'s edit; its corrections, the last
two rules and their assertions in `test_rules.py` wait for T2. The runbook and other pages take them now. The
README uses the SVG alone; delete the GIF. `jobs.py` still works until T2. Do not touch the queue sections or add options.

### [x] T2 — Remove the job queue and session tool
writes: install/install.sh, install/tests/test_install.py, install/skills/execution-methodology/scripts/jobs.py, install/skills/execution-methodology/scripts/session.py, install/skills/execution-methodology/scripts/report.py, install/skills/execution-methodology/scripts/gate.py, install/tests/test_jobs.py, install/tests/test_session.py, install/tests/test_report.py, install/skills/execution-methodology/tests/e2e_run.sh, install/skills/execution-methodology/tests/test_rules.py, install/skills/execution-methodology/references/factory.md, docs/goals/modules.json, docs/runbooks/factory.md, docs/runbooks/codex.md, docs/architecture/methodology.md, docs/product/prd.md, docs/product/features/portfolio.md, install/README.md, README.md
tests-may-change: install/tests/test_install.py, install/tests/test_jobs.py, install/tests/test_session.py, install/tests/test_report.py, install/skills/execution-methodology/tests/e2e_run.sh, install/skills/execution-methodology/tests/test_rules.py
needs: T1
reads: docs/goals/S-15/spec.md, docs/goals/S-15/design.md, install/skills/execution-methodology/scripts/report.py, install/skills/execution-methodology/scripts/gate.py, install/tests/test_report.py, install/tests/test_map.py, install/skills/execution-methodology/tests/e2e_run.sh, install/skills/execution-methodology/tests/test_rules.py, docs/runbooks/factory.md, docs/runbooks/codex.md, docs/goals/modules.json
gate: python3 -B -m unittest discover -s install/tests -t install/tests && cd install/skills/execution-methodology/tests && python3 -B -m unittest test_gate test_rules && cd ../../.. && ./install.sh --dry-run && ./verify.sh --no-suites
AC2. Port `7aebbf7`, then `340cd14`, and the paragraph in `docs/runbooks/codex.md` that replaces the session tool with `--heavy-lock`. Delete the
two scripts, their two test files and the `integrity` callback in `gate.py` that only the queue used. `report.py` takes the helpers it needs from `jobs.py`,
drops `--state` and the queue block, and reads the wait rows. Named test: `test_upgrade_removes_jobs_and_session_from_both_harnesses`; also
`test_upgrade_without_manifest_leaves_no_retired_tools`. `test_private_wait_report` keeps its coverage of known and unknown waits, repeats, window,
privacy and unchanged evidence. `test_factory_operating_contract` replaces `test_session_factory_operating_contract`, keeps its report and
worktree words and asserts that no shipped file but the installer's list names the removed tools. Drop the two paths from the module map
and change nothing else in it. With the queue text gone, bring `references/factory.md` the corrections and two rules T1 left for this task, with
their assertions, within its 400 words. Do not touch worktree retirement, usage accounting or any user's state files.

### [x] T3 — Reuse one receipt and stop work that is not converging
writes: install/skills/execution-methodology/SKILL.md, install/skills/execution-methodology/references/planning.md, install/skills/execution-methodology/references/close.md, install/skills/execution-methodology/references/roles.md, install/skills/execution-methodology/tests/test_rules.py, docs/architecture/methodology.md
tests-may-change: install/skills/execution-methodology/tests/test_rules.py
needs: T2
reads: docs/goals/S-15/spec.md, docs/goals/S-15/design.md, install/skills/execution-methodology/SKILL.md, install/skills/execution-methodology/references/planning.md, install/skills/execution-methodology/references/close.md, install/skills/execution-methodology/references/roles.md, install/skills/execution-methodology/tests/test_rules.py, install/tests/test_size.py, docs/architecture/methodology.md
gate: cd install/skills/execution-methodology/tests && python3 -B -m unittest test_rules && cd ../../../.. && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_size.py' && cd install && ./verify.sh --no-suites
AC3, AC4. Take only these sentences from `425058a` and `39f98e5`. `planning.md`: when `full_gate` already runs the milestone's e2e with the same
assertions and the same build, give `e2e` the same command, so one receipt serves both. `close.md`: when both are the same command, run
one receipt. `SKILL.md` step 5: replace "a task that stays red is parked" with parking, with one founder decision (split, re-scope or drop), a task after
three rounds without its `[Tn]` commit or once its `writes` more than doubles after approval, and a goal that waits only on something
external; a round is one builder dispatch or chief repair. Limit the `writes` widening default to at most double.
`roles.md`: "one builder per task" becomes "one builder per task at a time"; its review limit stays one per stage. Cut existing words to stay
under the ceilings, keep every rule and raise no ceiling. Named test: `test_the_stop_rule_parks_with_one_decision`, without its
assertions about a `fix` stage; also
`test_planning_reuses_one_receipt_only_for_the_same_assertions_and_build` and `test_close_reuses_identical_full_gate_and_e2e_receipt`. In
`docs/architecture/methodology.md` the builder cap also becomes one per task at a time. Do not change the close order, step 8's samples, the Review section or row 8.

### [x] T4 — Give every role a current model and a stated effort
writes: install/skills/execution-methodology/agents/builder.md, install/skills/execution-methodology/agents/reviewer.md, install/skills/execution-methodology/agents/scout.md, install/skills/execution-methodology/agents/scout.toml, install/skills/execution-methodology/references/roles.md, install/skills/execution-methodology/scripts/goal.py, install/skills/execution-methodology/tests/test_goal.py, install/tests/test_install.py, docs/architecture/personas.md, docs/architecture/methodology.md, docs/runbooks/codex.md
tests-may-change: install/skills/execution-methodology/tests/test_goal.py, install/tests/test_install.py
needs: T3
reads: docs/goals/S-15/spec.md, docs/goals/S-15/design.md, install/skills/execution-methodology/references/roles.md, install/skills/execution-methodology/scripts/goal.py, install/tests/test_install.py, install/skills/execution-methodology/tests/test_goal.py, docs/architecture/personas.md#what-each-file-guards-against, docs/runbooks/codex.md
gate: cd install/skills/execution-methodology/tests && python3 -B -m unittest test_rules test_goal.ReviewRowTest test_goal.ReviewCommandTest && cd ../../../.. && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_install.py' && python3 -B -m unittest discover -s install/tests -t install/tests -p 'test_size.py' && cd install && ./verify.sh --no-suites
AC5. Set these exact values and change no other agent field or body line:
- `builder.md`: `model: claude-opus-5-6`, `effort: medium`. `reviewer.md`: `model: claude-opus-5-6`, `effort: high`.
- `scout.md`: keep `claude-haiku-5-5`, add `effort: medium`. `scout.toml`: keep `gpt-6-luna`, add `model_reasoning_effort = "high"`.
- `goal.py`: `REVIEWERS["codex"]` becomes `("claude", "claude-opus-5-6", "high")`; the `"claude"` entry stays.
- `roles.md`: the Claude cells of builder, reviewer and chief become `claude-opus-5-6`; the scout's stays `claude-haiku-5-5`. The Effort column gives both harnesses for every dispatched role as
  `<level>` for Claude, `<level>` for Codex; the chief stays "session setting".

`builder.toml` and `reviewer.toml` stay. Update the pins `personas.md`, `methodology.md` and `codex.md` repeat. Tests that name the Claude pin
move to it, and so do the exact tables in `test_codex_agent_toml_parses_with_exactly_the_schema_keys` (scout `high`) and
`test_claude_agent_frontmatter_pins_exact_model_ids` (builder `medium`, scout `medium`); a review header naming `claude-opus-5-5` joins the refused headers in `test_goal.py`. Named test, in `test_install.py`:
`test_every_role_effort_matches_the_guide`, which reads the Effort column and compares each level with that role's Claude and Codex agent
file, and fails when a file states none. Extend `test_all_role_pins_match_the_guide_and_codex_commands` so `codex.md` must also carry
`--model <model> --effort <effort>` from the Claude reviewer file. No alias, fallback, environment variable or new option.

### [x] T5 — Record the decision and the measurements to compare against
writes: docs/decisions/decisions.md, docs/product/measurements.md, docs/runbooks/factory.md, docs/architecture/methodology.md, README.md, docs/README.md, install/skills/execution-methodology/tests/test_rules.py
tests-may-change: install/skills/execution-methodology/tests/test_rules.py
needs: T4
reads: docs/goals/S-15/spec.md, docs/goals/S-15/design.md, docs/decisions/decisions.md#d43--pin-the-current-model-in-each-factory-role, docs/decisions/decisions.md#d44--session-bound-checks-and-local-worktree-retirement, docs/product/measurements.md, docs/runbooks/factory.md#weekly-improvement, README.md#current-state, install/skills/execution-methodology/references/repository.md
gate: cd install/skills/execution-methodology/tests && python3 -B -m unittest test_rules test_docs && cd ../../.. && ./install.sh --dry-run && ./verify.sh --no-suites
Append D45 for the waiting lock, the shared receipt and the stop rule: it supersedes D44's queue and session tool and keeps D44's usage and worktree
parts. Append D46 for the role table: it amends D43's Claude pins and sets the scouts' efforts; give the design's reasons and its return-to-`high`
rule. Mark D43 and D44 in the index. In `measurements.md` add two dated, unnamed December sections:
- gate time: 58.8 h in ten days, of which 18.4 h final passing gates, 21.5 h browser suites repeating tests the full gate had run, 10.5 h
  passing gates replaced after review and 8.3 h failed; one 31 s queue job; one task of 25 h with nothing accepted;
- roles, 2026-12-01 to 2026-12-23, from local transcripts: Claude builder at Opus 5.5 high, 27 runs, median 41.8 min, 55.0k output tokens, 6.39M
  cached input; Codex builder, 84 runs, 7.7 min, 12.8k, 4.09M; Codex scout, 20 runs, 0.6 min; Claude reviewer, 1 run; Claude scout, none. State
  that the tasks differ, so harnesses cannot be compared for quality.

The runbook's weekly section names the comparison for the next five closed goals: `wait_s`, repeated passing gates, hours from the last tick to
DONE and defects found after merge, which must not rise; and for the next ten Claude builds: minutes, output tokens and rounds per task.
Update Current state. Named test: `test_the_december_comparison_is_recorded`: D45 and D46 are indexed, D43 and D44 marked, both
sections carry their date and figures, and the runbook names what to compare. Claim no improvement before it is measured.

## Decisions

- 2026-12-23 founder decision: S-14 is split. S-15 carries the parts whose reviews closed; the review-first order and late-fix rule go to S-16.
- 2026-12-23 founder request: analyse the model and effort of every persona in both harnesses, and update them in S-15.
- 2026-12-23 founder approval (S-14): delete S-13's queue; park after three rounds without a commit, or once `writes` more than doubles.
- 2026-12-23 planning: the full gate and `e2e` are one command, since the rehearsal is part of the full gate (default).
- 2026-12-23 planning: explicit `gate:` lines replace the derived modules, whose suites would repeat most of the full gate per task (default).
- 2026-12-23 planning: the close order and step 8's samples stay as they are; moving them belongs with the rule that makes it safe (default).
- 2026-12-23 design review: R1 and R2 are accepted as stated limits of the lock, with two runbook rules, since both fixes add
  machinery or let a stray helper hold the slot for good. R3 checks the runbook's Claude command. R4 gives T3 the role guide and drops
  the `fix` assertions. R5 names the removed field, R6 and R7 correct the rollback and size claims (default).
- 2026-12-23 plan review: R1 moves the factory reference's corrections to T2, where the queue text makes room. R2 and R3 name the scout's
  exact expectations and guide cell. R4 carries the close-receipt test, R5 the architecture page's builder cap, R6 drops deleted files
  from `reads:` (default).
- 2026-12-23 T1: the two rules on cleared environments and killed gates are in the runbook now and join the factory reference in T2 (default).
- 2026-12-23 T2: the queue's assertions go with it; an ordinary receipt now feeds the rehearsal's report, whose wait counts must match the recorded wait rows (default).
- 2026-12-23 T3: S-14's shorter phrasings make room under the word ceilings, with every rule kept (default).
- 2026-12-23 T4: the reviewer command's test is renamed with its pin; the effort test reads only backticked levels, so a cell with none fails (default).
- 2026-12-23 T5: D43 gains the index row it lacked, and the role figures are medians per run (default).
- 2026-12-23 merge review: BLOCK with R1 to R8, each closed by its own fix commit and test. R1 keeps a separate e2e receipt under
  `full_gate: modules`; R2 restores the check for jobs before a worktree is retired. R5 states which December figures were never
  measured instead of estimating them (default).

## Parked
