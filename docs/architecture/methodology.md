---
summary: How a goal runs under methodology v7.3 and why: three bounded documents per goal (`spec.md`, `design.md` when `touches` names anything but `none`, `plan.md` with `reads:` per task) frozen at the approval tag; pages disclosed in layers (frontmatter, index, anchors, generated pointers and stale warnings); builder, reviewer and scout roles with declared models; the founder's own session as the chief, with cost recorded, never enforced; gate receipts, the eight-row done check, one read-only other-vendor review per stage except `fix`, one guard, founder approval, merge authorization. Includes the shared heavy-check lock, private reporting and worktree retirement. Also what v6 was and the measurements that retired it, the accepted risks, the ended stop rule, the v6 lessons that still hold, and the rollback.
read-when: Changing anything under `install/`, or asking how a goal runs, what v7 replaced, its risks or its rollback
covers: [install/**]
last-verified: 2026-12-13
---

# Agentic Factory and methodology v7.3

Agentic Factory coordinates local development and first-release preparation. The
`execution-methodology` skill retains the goal workflow. The rules are in the
[skill](../../install/skills/execution-methodology/SKILL.md); the decisions are
[D29](../decisions/decisions.md#d29--simplified-goal-execution-methodology-v7-one-look-per-artifact-a-mechanical-gate-two-touchpoints),
[D30](../decisions/decisions.md#d30--methodology-v71-context-roles-and-planning-documents-s-2),
[D32](../decisions/decisions.md#d32--methodology-v72-each-tasks-gate-chosen-at-planning-builders-dispatched-by-dependency-s-6),
[D33](../decisions/decisions.md#d33--methodology-v73-a-test-module-map-picks-task-gates-composes-the-full-gate-and-retries-a-failed-module-once-s-7),
[D34](../decisions/decisions.md#d34--post-merge-cleanup-the-chief-records-its-worktrees-and-removes-what-originmain-holds-s-8),
[D35](../decisions/decisions.md#d35--the-pilot-and-its-stop-rule-have-ended-s-9), [D37](../decisions/decisions.md#d37--exact-model-ids-the-cross-vendor-review-runs-through-goalpy-review)
[D38](../decisions/decisions.md#d38--the-module-map-may-grow-never-shrink-builders-never-route-around-a-guard)
and [D44](../decisions/decisions.md#d44--session-bound-checks-and-local-worktree-retirement).

## Shape

Across explicitly selected checkouts, `goal.py portfolio ROOT [ROOT ...]` verifies each root,
HEAD and committed plan independently, rejecting malformed or legacy inputs. It uses
`git for-each-ref` under exact local `refs/tags/goal/<id>/` namespaces, never branch fallback.
Approval is valid only at HEAD or an ancestor. Milestone tags must resolve to commits.
Input slots identify repositories without exposing paths. No sibling discovery, project commands
or network reads run. Selection remains manual. Recheck local changes and write overlap before dispatch.

Heavy `gate.py check|baseline|receipt` invocations, those expected to exceed two minutes, may
share `--heavy-lock FILE`, one stable absolute regular file in a trusted private directory outside
checkouts and Git metadata. POSIX flock covers execution and evidence updates. Never unlink the file.
A busy slot prints `gate: waiting for the heavy slot` and waits; nothing is read or written before
admission, and an admitted run under a goal records one `wait` row with `wait_s`. The holder sets
`AGENTIC_FACTORY_HEAVY=1` for its children, so a heavy check started inside another exits 2 at once.
Where the harness limits command time, run a locked check in the background; inspect a holder that
seems stuck. Check a holder's surviving children after an abnormal exit before rerunning heavy work.
Ordinary checks remain available. Required samples, retries, full gates and receipts retain their rules.

`report.py` reads the current checkout's check history, where only heavy runs record a wait, and
labels repository-wide token usage separately. A rolling window compares wait and runtime
in seconds and same-tree digests flag possible repeats for inspection.

`workspaces.py audit` inventories selected roots offline, including legacy ownership records.
At first ownership, `goal.py own` marks the Git registration with a digest of the goal and
record. Retirement requires that marker and checks ancestry against the integrating HEAD.
It keeps both linked checkouts when one contains the other. Staged-only entries must match
the integrated tree, including deletions.
A missing prunable checkout requires an unchanged administrative index. Apply rechecks the
target and requires explicit idleness. Branches are preserved and D34's post-merge workflow
retains its own rules. See the [local procedures](../runbooks/factory.md#retire-an-integrated-worktree).

`goal.py launch --goal ID --milestone MID` checks the exact committed candidate and ignored
`.runs/<id>/launch-<mid>.json`. It reports failed DONE rows, all parked tasks and evidence gaps.
It uses exact local tag objects and reuses DONE rows without running tests or project commands.
Launch disables Git clean/process drivers, external diff, textconv and fsmonitor, prevents lazy
fetching and transport, and avoids optional Git locks. Ordinary DONE retains Git conversions,
so cleanliness results can differ. Evidence values are neither executed, dereferenced nor echoed.
Prepared means local documentary completeness, with `authorized` always false. A human verifies
identity, evidence and authority. Shared-home adoption is separate from source verification and
requires installed parity, refreshed sessions and guard and workflow checks per checkout.
Blocked projects continue their existing workflow. Isolated risky rehearsals, weekly comparisons
and first-launch recovery follow the [factory runbook](../runbooks/factory.md).
Push, merge, deploy and publish require explicit founder authorization; for a goal's close in a
private repository, the founder's standing line can give the push and merge in advance (D48).

- **Three documents.** A goal is `docs/goals/<id>/`: `spec.md` (at most 400 words: users and
  problem, what changes for the user, `ACn WHEN … THE SYSTEM SHALL …` criteria, non-goals,
  constraints; or the two-line form when nothing changes for the user), `design.md` whenever
  `touches:` names anything but `none`, and `plan.md`: frontmatter (gates, milestones, `touches`,
  `protected`), Outcome, tasks with `writes`, `reads:` and `tests-may-change`, Decisions, Parked.
  The tag `goal/<id>/approved` freezes the plan's frontmatter, Outcome and task headers, the spec
  whole, and the design's Interfaces and Data touched. `goal.py lint` fails a task with `writes` and
  no `reads:`, a spec out of shape and a criterion named in no task. A goal approved without a spec
  is a v7 goal and lints as one. Templates: [planning.md](../../install/skills/execution-methodology/references/planning.md).
- **Disclosure in layers.** Every page under `docs/` but the index and `docs/goals/**` starts with
  `summary` (at most 120 words), `read-when`, `covers` and `last-verified`. `docs.py index`
  generates the table in `docs/README.md`; `docs.py reads <Tn>` turns each `reads:` entry into a
  line range by its heading anchor; `docs.py pointers` generates, from `covers`,
  `.claude/rules/<page-slug>.md` for Claude Code and a marked block in the nearest `AGENTS.md`,
  which `global.md`'s reading rule has both harnesses read, never over an unmarked file; `docs.py
  lint` checks the frontmatter, the index and the pointers in the gate. `docs.py links` checks
  links, anchors and each `AGENTS.md`'s `CLAUDE.md` twin. `docs.py stale` compares covered commits
  with `last-verified` and, on the same day, the page's own commit timestamp. README freshness
  uses its own last commit. Uncommitted edits are unseen. `verify.sh` treats findings as warnings.
  Generated navigation stays tracked, private evidence stays ignored in `.runs/`. Packets carry
  identifiers, never pasted text. The skill's
  [repository.md](../../install/skills/execution-methodology/references/repository.md) carries the
  README, layout and lifecycle rules every repository follows.
- **Roles** ([roles.md](../../install/skills/execution-methodology/references/roles.md)) use exact
  model IDs and stated efforts. The builder works in its own worktree. The scout uses a small model for read-only
  searches. The other vendor handles read-only review. Agent files
  ship to both harnesses, marked: `agents/*.md` to `~/.claude/agents/`, `agents/*.toml` to
  `$CODEX_HOME/agents/` ([personas.md](personas.md) holds the evidence). The caps are structural:
  one builder per task at a time, at most four at once, one review round per stage except `fix`, the builder's and the
  scout's `maxTurns`, at most five planning questions.
- **Gates sized at planning (v7.2, D32).** Each task names its `gate:`, at most 600 s alone, and the
  tasks it `needs:`; `goal.py next` lists the ready ones and the chief dispatches a builder per
  ready task, each in a fresh isolated worktree from the goal branch, which carries every committed
  dependency. Task checks run one at a time; the full gate runs every third task commit in the
  background, in a detached worktree, where it takes 600 s or less, else only at close; no sample,
  new or pending, starts once a milestone's last task is committed (S-16). The chief
  records each builder's worktree and each sample's with `goal.py own` (D34). `gate.py` records
  every run in `.runs/<id>/checks.jsonl`.
- **Module map (v7.3, D33).** A repository may commit `docs/goals/modules.json`: each test module's
  paths, the modules it `needs` and one test command, the `shared` paths, the full-gate command it
  `replaces` and a `count: "none"` module running that command without its tests. The chief drafts
  it at planning and the founder approves it with the plan; it is protected after, unless an approved
  task's `writes:` names `docs/goals/modules.json` exactly: then the goal may grow it, never shrink it
  (D38), except the exact approval-frozen substitution in D41. A task without
  `gate:` runs the modules its writes reach (`gate.py check --modules`). With `full_gate: modules`
  the full gate is `receipt --modules all`; on the same tree it keeps passed modules, retries a
  failed one once and refuses a second failure. Load readings are diagnostics beside a retry.
  A `--cmd` receipt that failed only on tests its JUnit XML named is completed by rerunning just
  those tests (`receipt --rerun-failed`, at most three attempts, the cause recorded, D40).
- **Immutable-test migrations (D41).** Optional `docs/goals/<id>/test-migrations.json` freezes
  original hashes and exact literal Python before/after commands at approval. The standard-library
  `migrations.py` helper validates this closed declaration; it admits only the declared substitution
  and retains the other D38 command/count/coverage restrictions. Declaration and originals remain
  protected throughout the goal's commit history; restoring a bad intermediate command does not
  erase it. `goal.py migration-proofs --goal <id>` emits exact version-1 JSON descriptors without
  executing them. Applied migrations need current-tree module, individual-successor and generated
  preservation receipts, in addition to full/E2E and review. Test proofs require positive execution,
  zero failures/skips and no baseline failures; preservation permits zero tests only with
  `--count none`. Missing or inconsistent evidence refuses DONE. Protocol and commands:
  [test-migrations.md](../../install/skills/execution-methodology/references/test-migrations.md).
- **The session is the chief.** The founder's own open session runs the goal on the founder's word,
  from `goal.py resume`; it loads the skill itself when a plan has an open milestone (D31 dropped the
  2026-08-22 user-invoked gate; the approval tag, placed by the founder or by the chief on the
  founder's explicit word, is the human gate). The chief is never a subagent:
  a Claude Code subagent has no Agent tool, so it could not dispatch builders or reviewers; in both
  harnesses the pre-push guard and the permission prompts answer to the root session; a subagent in
  the root checkout shares its index (the leak behind the builder's `isolation: worktree`) and one in
  its own worktree commits off the goal branch; and v6 measured a nested chief as spend without
  judgement. No launcher starts the session, and no loop or Stop hook restarts it (the installer
  registers none, and drops the one a v7.0 install wrote). Pushes pass the guard's pre-push hook and
  the harness's own permission prompts. `goal.py cost` and the packet summarize recorded
  input and output tokens across the repository's registered worktrees since the approval commit
  time by default. `cost --json` adds cached input, reasoning where available and identifiable
  Codex automatic review usage. Missing measurements are unknown. Usage is informational.
- **Gate receipts.** `gate.py` records PASS or FAIL against the tree that ran. Both module and
  command children strip inherited `PYTEST_ADDOPTS`, `PYTEST_PLUGINS`, `PYTEST_XDIST_WORKER` and
  `PYTEST_XDIST_WORKER_COUNT`. Explicit command assignments, interpreter and unrelated environment
  stay intact; this does not sandbox arbitrary Python startup behavior.
- **Eight-row done.** `goal.py done`: tasks ticked or parked; clean tree; every commit names a task
  or is plan-only; each task commit inside its `writes` as read at its parent, never in
  `protected` (the spec and the design's frozen sections included); no test changed outside
  `tests-may-change`; frozen view unchanged; `full_gate`, `e2e` and applied-migration proofs on
  HEAD's tree; no open blocking review finding, each closed by a named test or by removal, under a reviewer line naming
  the pinned model, and a fix review's PASS on HEAD's content when that differs from what the merge
  review read in more than ticks, Decisions or Parked (S-16). Row 5 also names each way the map
  at HEAD shrank the approved one. It counts no round or grant.
- **The close** ([close.md](../../install/skills/execution-methodology/references/close.md)): the
  merge review, its fixes and their fix review, then the declared migration, `full_gate` and `e2e`
  receipts, `goal.py done` printing DONE, then the branch push, PR, merge and tag pushes on the founder's word, or unasked where the
  root `AGENTS.md` of a private repository holds the founder's standing authorization line, which covers that close only
  ([D48](../decisions/decisions.md#d48--a-standing-merge-authorization-the-next-approved-goal-a-small-lane-and-an-eight-hour-stop-s-18)). A proof or gate
  that fails after the review is fixed, fix-reviewed and only then run again. The chief runs `gh pr merge
  <n> --merge --match-head-commit <the commit done passed>`, with `--delete-branch` only at the goal's last milestone; tags
  `goal/<id>/<milestone>` at the PR's head commit and pushes it with `goal/<id>/approved` in one
  atomic push, leased with `--force-with-lease` when a re-approval moved a pushed approval tag; then
  runs `goal.py cleanup --goal <id> --apply`, which removes only the recorded worktrees, and their
  branches, whose work `origin/main` holds (D34). After the goal's last milestone it resumes the next
  approved goal with an open milestone, or stops when there is none.
- **One review by the other vendor** per stage, read-only and adversarial, with `agents/reviewer.md`,
  run only by `goal.py review --chief <claude|codex> --stage <s>`, which passes the exact model and
  effort ([D37](../decisions/decisions.md#d37--exact-model-ids-the-cross-vendor-review-runs-through-goalpy-review)).
  Claude chiefs use `gpt-6.3-astra` at `medium`, Codex chiefs use `claude-opus-5-6` at `high`.
  The wrapper passes the reviewer body and restricts CLI tools or sandbox access. Tests check
  model/effort agreement, read-only declarations and twin bodies. DONE checks review ancestry,
  exactly one merge header matching the current CLI, model and effort, and blocking closures.
  The header records the requested model and cannot authenticate the provider. Stages are
  plan, with `design.md` when it exists, before the approval tag and none for a small goal, merge on the milestone diff (with
  the security checklist when `touches` names data, auth or external), and fix on everything changed
  since the merge review. One round each except fix, no grant.
- **The fix review (S-16)** judges content, not commits: every path, mode and blob of HEAD, with
  `plan.md` read without its ticks, Decisions and Parked. `goal.py review --stage fix` gives the
  reviewer the whole difference by path and keeps one verdict per content, PASS or BLOCK, in
  `.runs/<id>/fix-review-<key>.md`; a damaged file counts for nothing and allows another run. No gate
  history is read. After two BLOCK verdicts on one merge review the chief parks the task with one
  founder decision; the command only prints the count. `goal.py packet` lists each fix review.
- **Finding causes and the approval page.** Each closed blocking finding carries
  `cause: context|logic|spec`, which `goal.py packet` counts;
  `goal.py packet --approval` renders the spec, the design's Structure and Interfaces, the task table
  and the open questions as `.runs/<id>/approval.html` for the approval touchpoint.
- **One guard.** `guard.py`, installed per clone by `git-hooks.sh`: home paths, emails, private
  names and secrets at commit; secrets, files over 10 MB and direct pushes to the default branch at
  push.
- **Two founder touchpoints** per milestone: approval, and the merge unless the founder's standing
  authorization line covers it. Reversible choices in scope are
  defaulted and logged; scope, data, auth, cost, secrets and external actions park.
- **One instruction source** for both harnesses, at most 1,350 words always loaded; the references
  and agent files load on demand. `install.sh` records the hash of each file it installs and names
  any installed copy edited in place, and a source that is not a clean `main` (D38).
- **The stop rule, ended.** During the pilot, D29's stop rule with D30's one amendment let only goal
  S-2's mechanism into `install/` (Accepted risks). The pilot and D29's stop rule ended with
  [D35](../decisions/decisions.md#d35--the-pilot-and-its-stop-rule-have-ended-s-9): a change to
  `install/` is an ordinary goal the founder approves.

## What it replaced

v6 (tag `methodology/v6-base`) had review rounds with grants, a driver and session hooks, a persona
generator, route and GitHub checkers, graph context and two 3,785-line guards. Measured 2026-10-09
across this repository and six product repositories: this repository's diff reviews
found 20 real defects in round one and 2 after; 150 sampled product findings split 64, 9 and 8
across rounds one, two and three-plus; the guards had no real catch in seven repositories; founder
decisions ran 10–13 per milestone against a contract of 2; `install/` carried 5.7 lines of process
policing per line of done-check. See [measurements.md](../product/measurements.md).

## Accepted risks

- **One round can miss what a second would catch.** Real late catches exist (a write-skew
  defect at round three, a fail-open gate found by a whole-diff pass). The merge review reads the
  whole milestone diff, and `e2e` on real services is mandatory: it caught errors every review missed.
- **Migration preservation is limited.** `BYTES_ONLY` is neither historical replay nor semantic
  equivalence; unavailable historical environments remain unavailable. Successor coverage is a
  founder/reviewer judgment. Protection is goal-scoped through close, without permanent retention
  or deletion authority. A local approval tag is the trust root: re-approval with the old declaration
  against an already-replaced map fails; a separately founder-approved baseline without it inherits
  no migration proofs. Chiefs/builders cannot re-tag to close the original goal. No cryptographic
  identity or history-rewrite protection is added.
- **Review files are local.** The chief can write the merge review and the fix reviews in ignored
  `.runs/<id>/`. The rule stops an unread change from being forgotten or relabelled, not forged. A
  change made and fully undone after the merge review is not shown to the reviewer, since it does
  not merge.
- **The evidence is observational**; quota, availability or hosting may explain part of it.
- **The cross-vendor case rests on n=1.** No comparison has run since D35 ended the pilot.
- **Stop rule.** Until D35 ended it, any one of these reverted over four weeks on the pilot
  repository: a blocking escape in two milestones; merges per week below the recomputed baseline
  without a logged external cause; founder decisions above four per milestone twice; more than one
  default in five reversed at merge. No new mechanism was to enter `install/` during the pilot
  except goal S-2
  ([D30](../decisions/decisions.md#d30--methodology-v71-context-roles-and-planning-documents-s-2)).

Six v6 lessons hold:

- A check this repository ships runs against this repository in `verify.sh`, or is not claimed.
- A printed failure is also a failing exit; the tested tree is rechecked after the run.
- Resume from the branch, its `goal/<id>/` tags and `.runs/<id>/progress.md`, not from main.
- Report each tool's unit separately; a ratio of different units is invented.
- A helper growing machinery while delivery waits is the failure, not the fix.
- Count what actually stopped a run before adding an approval.

## Rollback

```bash
(cd install && ./install.sh --uninstall)                   # on the current tree
git rm -r -q install && git checkout methodology/v6-base -- install && (cd install && ./install.sh)
```

`git rm` first: a plain checkout overlays the older tree on the current one and keeps the files
only the current tree has, which the older installer would copy. To return to v7 rather than v6,
check out `goal/S-1/M2` in place of `methodology/v6-base`; to return to v7.2, `goal/S-6/M1`.

A migrated project reverts its migration commit ([migrate-v5.md](../runbooks/migrate-v5.md)).
