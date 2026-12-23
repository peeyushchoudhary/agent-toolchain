---
summary: The dated numbers the decisions and the methodology cite: cross-vendor review cost and findings, token prices, v5.1 and v6 load and waste, real defects by review round, the v6 guards' catches, founder decisions per milestone. Also the size of `install/` per ref and the always-loaded word count, the ended pilot's measures, definitions and stop rule, and the records of the end-to-end runs.
read-when: Citing a number or recording a measurement
covers: []
last-verified: 2026-10-09
---

# Measurements

The numbers the decisions and the [methodology](../architecture/methodology.md) cite, each dated.

## Dated

| Date | Measure | Value |
|---|---|---|
| 2026-07-26 | Cross-vendor review, a 34-line class with two planted bugs (n=1) | Codex with repository and scoped prompt: 5 grounded findings, 186K input tokens, $0.367; Claude subagent: 5 grounded, 30K, $0.212; both found both bugs, Codex also a nonexistent method. Naive and no-repository Codex calls: 2 findings each, ungrounded or shallow |
| 2026-07-26 | Floor of any `codex exec` call | about 23K input tokens; a naive call cost 84% more |
| 2026-08 | Criterion ids on tests, four product repositories | 0 of 5,866 `@Test` methods |
| 2026-09-23 | Price per million tokens, uncached in / cached in / out | [Claude Opus 5.5](https://platform.claude.com/docs/en/models/opus-5-5/overview) $4 / $0.20 / $20; [GPT-6 Sol](https://developers.openai.com/api/docs/models/gpt-6-sol) $2 / $0.20 / $10; one cross-vendor review re-priced at about 0.77× an in-harness one |
| 2026-10-06 | v5.1 load | 47,500 words of prose, 25,500 script lines, 46,000 test lines; 15,800 words before a task |
| 2026-10-06 | v5.1, one six-task milestone | 70–90 agent steps, 30+ contexts, 4–7 founder transactions |
| 2026-10-06 | v5.1 review | 11 of 13 task reviews blocked in round one, 6 of 6 acceptances passed; 0.74 blockers per design artifact, 0.09 per implementation artifact |
| 2026-10-06 | v5.1 machinery | task cards 2,256 lines for 18 keys; a 1,630-line review-budget checker; 99% of builders on the expensive tier; every sampled failure a test judge reported environmental or pre-existing |
| 2026-10-06 | v5.1 waste | 116 of 558 files out of scope; 68% of one project's spend in the controller; 31% of tool calls polling |
| 2026-10-09 | Real defects by review round | this repository's diff reviews 20, then 2; 150 sampled product findings 64, 9, 8 (rounds one, two, three-plus) |
| 2026-10-09 | Two v6 guards, seven repositories | 3,785 lines, 0 real catches, 3 legitimate pushes blocked |
| 2026-10-09 | v6 `install/` | 5.7 lines of process policing per line of done-check |
| 2026-10-09 | Founder decisions per v6 milestone | 10–13, against a contract of 2 |

## `install/` size

Newlines of every file in `git ls-tree -r <ref> install`; test files are under `tests/` or named
`test_*`.

| Ref | Files | Lines | Non-test | Test |
|---|---|---|---|---|
| `methodology/v6-base`, also `goal/S-1/approved` | 73 | 22,428 | 11,300 | 11,128 |
| S-1 T7 (`f3cf892`) | 26 | 4,165 | 1,937 | 2,228 |

Always-loaded prose after S-1 T6: 1,263 words of 1,350.

## Pilot

Ended by D35 on 2026-10-13; kept as the record.

One product repository, migrated after S-1 M2, reviewed after a week and judged over four; its
baseline is first recomputed from its own history under these definitions.

| Measure | Definition |
|---|---|
| Accepted merges per week | `git log --first-parent --merges` per ISO week |
| Rework | fix commits ÷ task commits per milestone |
| Escapes | confirmed post-merge defects from the other vendor's sampled follow-up review (all data or auth goals, half the rest); blocking 3, non-blocking 1 |
| Founder decisions per milestone | approval, merge, and founder lines in Decisions and Parked |

Tasks ticked and founder days absent are recorded too.

Any one reverts: a blocking escape in two milestones; merges per week below baseline without a
logged external cause; founder decisions above four per milestone twice; more than one default in
five reversed at merge.

## End-to-end run

S-1 T9 records here: each harness's wall time and sessions, and one unattended session's recurring
cost.

## 2026-10-09 — S-1 T9 (v7, M2)

- Unattended two-task goal (`e2e_run.sh`): the loop is proven with a fake harness (three sessions,
  `[T1]` and `[T2]` commits, `DONE`, `packet.md`); live `claude -p` and `codex exec` sessions were
  skipped by founder decision (no credentials in disposable homes), so wall time, session count,
  reported cost, the push-denial probe and the `--settings` merge question are owed to the first
  authenticated run.
- `install/` lines: 2,025 non-test, 2,469 test
  (`git ls-files install | grep -v '/tests/' | xargs cat | wc -l`, and the same with `grep '/tests/'`).
- Always-loaded words: 1,263 (`global.md` + `AGENTS.md` + `SKILL.md`, `wc -w`); ceiling 1,350.
- One unattended session runs one fresh `claude -p` or `codex exec`, a `goal.py done` per stop
  (blocked at most three times), and two `goal.py`/`gate.py` calls in `run.sh`. Claude reports
  `total_cost_usd`, Codex tokens only; both go to `.runs/<id>/progress.md`. Dollar cost unmeasured.
- Review catches, S-1: M1 15 blocking in one round, all closed by fix commits with closing tests;
  M2: see `.runs/S-1/review.md` (filled at the M2 close).

## 2026-10-09 — S-2 (v7.1)

Taken on the T11 tree before its commit; every number with the command that printed it.

- `install/` lines: 2,738 non-test, 3,214 test (`git ls-files install | grep -v /tests/ | xargs wc -l`,
  and the same with `grep /tests/`).
- `goal.py` 751 lines, `docs.py` 244
  (`wc -l install/skills/execution-methodology/scripts/goal.py install/skills/execution-methodology/scripts/docs.py`).
- Always-loaded words: 1,319 of the AC11 ceiling 1,350; `global.md` 133, `AGENTS.md` 256, `SKILL.md`
  930 (`wc -w install/global.md AGENTS.md install/skills/execution-methodology/SKILL.md`).
- On-demand reference words: `design.md` 212, `planning.md` 396, `roles.md` 136,
  `security-checklist.md` 101; 845 in all (`wc -w install/skills/execution-methodology/references/*.md`).
- Agent body words, after the frontmatter as `test_rules.py` counts them: builder 348, reviewer 331,
  scout 137, against ceilings of 350, 350 and 200 (`awk 'c==2{print} /^---$/{c++}' agents/<name>.md | wc -w`).
- This goal's tokens from the approval tag to the T11 build, recorded, never enforced (AC11), as
  `python3 install/skills/execution-methodology/scripts/goal.py --goal S-2 cost` printed them in the
  main checkout (Claude's input includes cache reads and writes):

  ```
  claude: input 66517152 output 220853 (11 transcripts)
  codex: input 664283 output 7678 (1 transcripts)
  ```

- End to end: `e2e_run.sh` drives the v7.1 fixture goal (spec, `reads:`, one page with `covers`, its
  generated pointers, `docs.py lint` in the gate) to `DONE M1` in both harnesses with no launcher,
  writes the approval page, and prints `unknown` cost for each harness (a scratch HOME has no
  transcripts); `e2e_install.sh` installs both homes, writes no settings or hooks file and uninstalls.

## 2026-10-13 — S-6 (v7.2)

Measured 2026-10-09 to 13 on four repositories, anonymised A to D, from each goal's gate logs (a
run's start stamp to its log's last write) and `git log`. A chief task check is the plan's `gate`
run by `gate.py check`; the cycle is one task commit to the next.

| Repository | Chief checks | Median min | p90 min | Total h | Full gate median min | Task cycle median min | Gate share of cycle |
|---|---|---|---|---|---|---|---|
| A | 100 | 1.4 | 3.3 | 2.9 | 8.1 | 15 | 9% |
| B | 144 | 4.2 | 7.7 | 10.6 | 5.0 | 11 | 38% |
| C | 52 | 8.9 | 30.9 (max 44.5) | 10.5 | 37 | 23 | 39% |
| D | 5 | 0.3 | | | 91 | 6 | 5% |

- A check overlapping another gate ran 1.31× (A), 1.40× (B) and 3.68× (C) slower than alone.
- Across 33 plans: 233 tasks whose critical paths sum to 150, an ideal speedup of 1.55×; median
  width 2; 11 plans with three or more independent tasks.
- Worktrees left behind: 108 (B), 11 (A), 9 (C).
- This repository at approval: the `execution-methodology` suite took 767 s and failed two `goal.py
  packet` tests at the fixture's 120 s timeout, because the fixtures passed the real home and
  `goal.py cost` scanned 26 GB of Codex session files; with a scratch home (S-6 T5) `test_goal.py`
  ran 67 tests in 191 s, against 530 s before.


## 2026-10-20 — S-11 prior task checks and clean full sample

Completed evidence before T6, from `.runs/S-11/checks.jsonl`, serial gate logs and the
clean-sample receipt. Seconds below are orchestration wall time; all checks ran through
`gate.py` under the shared serial lock.

T1–T4 command (each chief check ran the whole command):

```bash
python3 -m unittest discover -s install/skills/execution-methodology/tests -t install/skills/execution-methodology/tests -p 'test_modmap.py' && python3 -m unittest discover -s install/skills/execution-methodology/tests -t install/skills/execution-methodology/tests -p 'test_gate.py' && python3 -m unittest discover -s install/skills/execution-methodology/tests -t install/skills/execution-methodology/tests -p 'test_goal.py' && python3 -m unittest discover -s install/skills/execution-methodology/tests -t install/skills/execution-methodology/tests -p 'test_docs.py' && python3 -m unittest discover -s install/tests -t install/tests && cd install && ./install.sh --dry-run && ./verify.sh --no-suites
```

| Check | Recorded base HEAD tree | Accepted commit | Seconds | Actual verdict/counts (run/failed/skipped) |
|---|---|---|---|---|
| T1 chief | `a0161e04098da08d4a9b12b33d6947695b4526d4` | `5bf9f9a` | 380.692 | PASS 311/0/0; `verify: PASS` |
| T2 chief | `8e83ebefb0d6aa45e0eb45ef516236c856c2076b` | `6dfb961` | 375.395 | PASS 300/0/0; `verify: PASS` |
| T3 chief | `87b990bc86824ebd4828dc1e7473fdea410dbe2c` | `621bdbe` | 533.356 | PASS 321/0/0; `verify: PASS` |
| T4 chief | `f58ead6297ca2a80e08d97e4bfbe7b531867ff6a` | `4abcfa8` | 570.139 | PASS 328/0/0; `verify: PASS` |
| T5 chief | `a1505141db4c8d92cf5d41940b14b304500180ae` | `0f6d94f` | 168.964 | PASS 44/0/0 |

T5 command: `python3 -m unittest discover -s install/tests -t install/tests`. It includes
one installed migration rehearsal in disposable homes, retaining the existing identity/rollback
checks; its review records are explicitly fixtures, not independent reviews.

These are staged task checks: the recorded tree identifies base HEAD, while the working/index
diff was under test. The accepted commits include the integration/tick changes. These checks
are not clean-tree receipts for either the base tree or the accepted commit.

The separate clean T3 full sample ran `cd install && ./install.sh --dry-run && ./verify.sh`
through `gate.py receipt --goal S-11 --name full_gate --cmd <command>` at `621bdbe`, tree
`f58ead6297ca2a80e08d97e4bfbe7b531867ff6a`: 766.077 seconds, exit 0,
`verify: PASS`, `gate: PASS · exit 0 · 393 run / 0 failed / 0 skipped`.
The receipt binds that tree only; over 600 seconds selects full validation only at close.
It predates T4/T5 and cannot establish the final milestone's evidence.

Final close receipts/logs stay ignored under `.runs/` and in the PR packet; tracked measurements
are not edited after those receipts. No installed parity, authenticated provider behavior,
merge, publication or release was established by these local checks.

## 2026-12-23 — December gate time (S-15)

One product repository, unnamed, over the ten days to 2026-12-23, from its gate logs and
`.runs/<id>/checks.jsonl`. The baseline for [D45](../decisions/decisions.md#d45--a-waiting-heavy-lock-one-shared-receipt-and-a-stop-rule-s-15).

| Full gates and browser suites | Hours |
|---|---|
| Final passing full gates | 18.4 h |
| Browser suites repeating tests the full gate had run | 21.5 h |
| Passing full gates replaced after review | 10.5 h |
| Failed full gates | 8.3 h |
| Total | 58.8 h |

- The S-13 job queue ran one 31 s job in all.
- One task took 25 h with nothing accepted.
- Hours from the last tick to DONE, defects found after merge and rounds per task have no December
  figure. The first goals and builds compared set theirs.

The next five closed goals are compared against this as
[the runbook](../runbooks/factory.md#weekly-improvement) says. No improvement is claimed before then.

## 2026-12-23 — December roles (S-15)

Dispatched roles from 2026-12-01 to 2026-12-23, from local transcripts, projects unnamed.
Minutes, output tokens and cached input are medians per run. The baseline for
[D46](../decisions/decisions.md#d46--a-current-model-and-a-stated-effort-for-every-role-s-15).

| Role | Runs | Minutes | Output tokens | Cached input |
|---|---|---|---|---|
| Claude builder, Opus 5.5 at `high` | 27 | 41.8 min | 55.0k | 6.39M |
| Codex builder | 84 | 7.7 min | 12.8k | 4.09M |
| Codex scout | 20 | 0.6 min | | |
| Claude reviewer | 1 | | | |
| Claude scout | none | | | |

The harnesses' tasks differ, so these runs show where time goes; the harnesses cannot be compared
for quality. The next ten Claude builds are compared against this on minutes, output tokens and
rounds per task, as [the runbook](../runbooks/factory.md#weekly-improvement) says. No improvement
is claimed before then.

## 2026-12-23 — Review and gate minutes (S-16)

Projects unnamed. The baseline for
[D47](../decisions/decisions.md#d47--the-merge-review-before-the-full-gate-and-a-review-of-every-later-change-s-16),
with the full gate still run before the merge review.

| Measure | Value |
|---|---|
| Recent merge reviews that blocked | 11 of 14 |
| Fix review, three measured on 2026-12-23 | 1.0 to 1.1 min each |
| Merge review, one measured | 2.1 min |
| This repository's full gate | 11 to 13 min |
| Passing full gates replaced after review, one product repository, ten days | 10.5 h |

The 10.5 h is the row in [December gate time](#2026-12-23--december-gate-time-s-15), not a further
cost. Four timed reviews are a small sample. Fix reviews per goal have no figure yet.

The next five closed goals under the new order are compared against this as
[the runbook](../runbooks/factory.md#weekly-improvement) says. No improvement is claimed before then.

## 2026-12-23 — Idle time and waits (S-18)

Across the product repositories, unnamed, 12–23 December. The baseline for
[D48](../decisions/decisions.md#d48--a-standing-merge-authorization-the-next-approved-goal-a-small-lane-and-an-eight-hour-stop-s-18).

| Measure | Value |
|---|---|
| Hours with nothing running | 104 of 238 h |
| Chief stops | 112 |
| Chief stops after a finished goal | 37 |
| Chief stops for a merge | 10 |
| Gates on goals that changed no code | 15.3 h |
| One task with nothing accepted | 33 h |

The next five closed goals are compared against this as
[the runbook](../runbooks/factory.md#weekly-improvement) says. No improvement is claimed before then.
