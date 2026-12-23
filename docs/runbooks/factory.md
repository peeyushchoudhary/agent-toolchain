---
summary: Install shared instructions, adopt them per project, select local work, coordinate heavy checks, retire verified idle worktrees and prepare first releases with manual authority. Compare one practice weekly using private evidence, including partial adoption and unknown measurements.
read-when: Adopting Agentic Factory, coordinating local projects or preparing a first release
covers: []
last-verified: 2026-12-13
---

# Local factory workflow

Push, merge, deploy, publish, visibility changes and spending require explicit founder
authorization. DONE and prepared establish evidence only. Keep root lists, product details and
release records in ignored local storage. The following commands use generic local examples.

## Shared installation

From a fresh clone with Git and Python 3.10+, inspect and verify source without changing homes.
Save the absolute script directory for use from product checkouts.

```bash
factory_scripts="$PWD/install/skills/execution-methodology/scripts"
(cd install && ./install.sh --dry-run && ./verify.sh)
```

After founder authorization for local rollout, reconcile reported installed edits and preserve
local differences before replacement. Use a reviewed source revision. Install once per harness
home, then check parity.

```bash
(cd install && ./install.sh && ./verify.sh --installed-only)
```

The shared skill affects every project using that home. Keep the `execution-methodology` ID and
existing paths. The installer skips an absent Codex home. Record source revision, selected homes,
parity result and blocked projects locally. This procedure conveys no release authorization.

## Per-project adoption

Refresh each harness session so it loads the updated instructions. Point commands at that
harness's actual installed skill after the source checks and installed parity pass. For Claude
Code select this directory.

```bash
factory_scripts="$HOME/.claude/skills/execution-methodology/scripts"
```

For Codex select its configured home instead.

```bash
factory_scripts="${CODEX_HOME:-$HOME/.codex}/skills/execution-methodology/scripts"
```

Confirm the selected directory exists and was covered by the shared parity check. Repeat
`./verify.sh --installed-only` from the source `install/` directory if the home changes.
This checks installed files without repeating the full source suite for each project.

In each selected checkout read AGENTS.md, inspect the current goal and compatibility, and
follow the [repository minimum](../../install/skills/execution-methodology/references/repository.md#layout).
Legacy `docs/agents/execution/runtime.json` requires [migration](migrate-v5.md) first.
On an authorized adoption, install existing guard hooks per clone.

```bash
test -f "$factory_scripts/guard.py"
bash "$factory_scripts/git-hooks.sh" --guard "$factory_scripts/guard.py" .
factory_hooks="$(git rev-parse --path-format=absolute --git-path hooks)"
grep -n 'GUARD=' "$factory_hooks/pre-commit" "$factory_hooks/pre-merge-commit" \
  "$factory_hooks/commit-msg" "$factory_hooks/pre-push"
python3 "$factory_scripts/docs.py" lint
python3 "$factory_scripts/docs.py" links
python3 "$factory_scripts/goal.py" resume --goal G-1
```

Inspect those GUARD assignments for the selected installed absolute path. An existing
unowned hook refusal stops adoption for that clone.
Run that project's declared gate and installed workflow rehearsal per checkout. Record revision,
skill source, commands, actual results and incompatible projects. Source parity alone proves
neither project compatibility nor provider behavior. Continue existing workflows for blocked
projects and allow partial adoption. Do not overwrite modified installations to force adoption.

## Prioritization and worktrees

From any directory inspect only trusted roots supplied by the operator.

```bash
python3 "$factory_scripts/goal.py" portfolio "${first_root:?}" "${second_root:?}"
```

Set root variables to selected checkout roots privately. Slots follow input order. JSON reports
state and each active goal's approval, action, ready IDs and parked IDs. Unavailable inputs exit 1
while retaining other results. Resolve malformed roots or dependency problems before dispatch.
Committed plans omit dirty edits. Recheck current state and overlapping writes locally.

Finish release blockers, integrate returned changes, then start ready tasks. Keep one chief per
repository, serial integration and existing fresh task worktrees with committed dependencies.
Record worktrees with `goal.py own --goal G-1 <path>`. Retain the four-builder ceiling per chief.
Use everyday development checks while another project's heavy check runs. Reserve extra isolation
for hazardous release work.

### Retire an integrated worktree

Inventory selected repositories offline from any directory. Each input slot reports counts of live,
missing or prunable, recorded or unrecorded, dirty, ignored, locked and nested linked worktrees.
The JSON omits paths and branches and distinguishes unavailable roots from Git errors.

```bash
python3 -B "$factory_scripts/workspaces.py" audit "${first_root:?}" "${second_root:?}"
```

Audit counts legacy records. Retirement requires the private registration marker created
when `goal.py own` first records a path. Repeating `own` cannot restore missing proof.
If one linked worktree contains another, retirement keeps both.

After integration, preview one target from the integrating checkout. Set `factory_worktree`
privately to the recorded builder or sample path and `factory_worktree_head` to its full
commit from the ownership record.

```bash
python3 -B "$factory_scripts/workspaces.py" retire --goal G-1 \
  --head "${factory_worktree_head:?}" -- "${factory_worktree:?}"
```

`retire: eligible (preview)` means the current checks passed. Before applying, confirm that no
session, job or child is using the target. Run the same command with `--apply --idle` before `--`
to attest idleness and repeat every check. The tool verifies a unique ownership record matching
path, HEAD and branch, and requires the target HEAD to be an ancestor of the integrating HEAD.
For staged-only work, every changed index entry, including deletions, must match the integrated
tree. A missing prunable checkout needs proof its administrative index is unchanged. Retirement
acts on one registration and preserves branches.

If you see `retire: retained` or an error, leave the target and its registration in place. Inspect
the reason locally. Have its owner preserve any edits and ignored or untracked files before
resolving the issue and previewing again. Treat unknown idleness as a reason to keep the target.
Avoid force removal and blanket pruning. The existing [post-merge cleanup](../decisions/decisions.md#d34--post-merge-cleanup-the-chief-records-its-worktrees-and-removes-what-originmain-holds-s-8)
continues to follow its own workflow.

## Coordination under load

Choose one stable lock in a trusted private local directory outside all checkouts. All
participating chiefs must use the same absolute file. For example, initialize this location once
and share its value privately. Ensure its parents are trusted and the directory is owned by you.

```bash
factory_state="${XDG_STATE_HOME:-$HOME/.local/state}/agentic-factory"
mkdir -p -m 700 "$factory_state"
factory_lock="$factory_state/heavy.lock"
python3 "$factory_scripts/gate.py" check --goal G-1 \
  --cmd "<task gate from the plan>" --heavy-lock "$factory_lock"
python3 "$factory_scripts/gate.py" receipt --goal G-1 --name full_gate \
  --cmd "<full_gate from the plan>" --heavy-lock "$factory_lock"
```

Run these from the selected checkout, replacing angle-bracket commands with its actual gates.
Take the lock only for a check expected to exceed two minutes: heavy `baseline`, `receipt --name e2e`
and full-gate runs, or `--modules all` in place of `--cmd` for a module full gate. Ordinary focused
checks omit the option.

When the slot is busy the gate prints `gate: waiting for the heavy slot` once on stderr, waits,
then runs once admitted. It reads and writes nothing while it waits, so the tree that runs is the
tree after the wait, and an interrupted wait leaves no evidence. Once admitted, a run under a goal
appends one `wait` row with `wait_s` to `.runs/<id>/checks.jsonl`; without the option there is
none. Where the harness limits command time, run a locked check in the background and continue
ordinary work. The operating system picks the next waiter; there is no order guarantee.

Exit 0 reports success under the existing gate rules. Exit 1 reports a failed check or evidence
refusal. Exit 2 reports usage, file or platform errors, and a heavy check started inside another:
the holder sets `AGENTIC_FACTORY_HEAVY=1` for its children, so drop the option in commands a heavy
check runs. Never clear `AGENTIC_FACTORY_HEAVY` inside a check: a command that clears its
environment, as `env -i` does, hides the marker, so a heavy check nested that way waits for its own
parent until someone interrupts it. Stop a gate together with its command: the slot belongs to the
gate process, so killing the gate alone frees the slot and admits a waiter while the killed gate's
command may still run, and the two heavy checks overlap.
Keep required full samples, retries, E2E, migration proofs and review.
The lock coordinates participating processes only. If a holder seems stuck, inspect it and its
children before stopping anything. Check a holder's surviving children after an abnormal exit before rerunning heavy work.
Never unlink or replace the lock file while it is in use.

## First launch and updates

Complete the existing close checks in order: the pinned merge review, its fixes and their fix review,
then declared migration proofs, full_gate and e2e. A failure there is fixed, fix-reviewed and only
then run again. Then assess the exact committed candidate from its checkout.

```bash
git rev-parse HEAD 'HEAD^{tree}'
python3 "$factory_scripts/goal.py" launch --goal G-1 --milestone M1
```

Create `.runs/G-1/launch-M1.json` locally with the following shape. Replace identity placeholders
with the full hashes printed above and every description with independently checked evidence.
Keep `.runs/` ignored. Use short non-sensitive references. No value is executed or dereferenced.

```json
{
  "version": 1,
  "goal": "G-1",
  "milestone": "M1",
  "head": "<full candidate commit SHA>",
  "tree": "<full candidate tree SHA>",
  "mode": "first",
  "risk": "ordinary",
  "target": "approved exposure boundary",
  "journey": "critical user journey and expected result",
  "smoke": "candidate smoke procedure and recorded outcome",
  "observe": "observation window and responsible operator",
  "stop": "failure thresholds that stop exposure",
  "contain": "disable exposure and pause writes",
  "recover": "restore safe empty state and verify it"
}
```

For updates set `mode` to `update` and add nonblank `previous` naming the known working version.
Add nonblank `rehearsal` for data, auth or external touches, or `risk` set to `elevated`.
Examples include schema changes, permission changes, payments and outbound notifications.
Rehearse with disposable resources and synthetic data isolated from production. When unavailable,
leave the evidence missing. Unknown fields, duplicate keys, symlinks and mismatched identity fail.

The result contains goal, milestone, head, tree, failed_rows, parked, gaps, status and authorized.
Exit 1 is incomplete, exit 2 is usage or unreadable state, and exit 0 is prepared.
All parked goal tasks, including earlier milestones, prevent preparation. `authorized` is always
false. Prepared means documentary completeness only. A human verifies candidate identity,
evidence, deployment conditions and release authority independently. Every changed candidate
needs matching records and required receipts again, and a fix review when its content changed beyond
ticks, Decisions and Parked.

## Smoke checks and observation

Before authorized exposure, name the critical journey, its expected result and operator. Record
smoke results against the exact candidate. Observe the defined window with explicit error,
data-integrity or unexpected-external-action thresholds. Stop on a breached threshold and retain
evidence. Disposable rehearsal proves its exercised scope. Real provider and production behavior
need their own authorized checks. Launch runs none of these checks for you.

## Containment and recovery

For a first launch describe how to disable exposure, pause writes or outbound work, and restore
safe state without a previous production release. Verify the critical journey and state after
recovery before requesting renewed exposure. For updates name the working version and any state
restoration steps. A binary rollback alone may leave changed data or external effects. Stop and
park hazardous recovery that lacks authority or a safe rehearsal. Retain observations and receipts.

## Weekly improvement

Use the first week of actual use as baseline. Keep private notes per project with adoption state,
accepted milestones, repairs, founder effort and heavy-check waiting. Gate `duration_s` measures
runtime. A `--heavy-lock` run records its wait from asking for the slot to admission in a `wait` row.
A check without that row has no recorded wait; the report leaves it out, never counts it as zero.
Missing waiting time is unknown. Load readings cannot supply it.

The waiting lock, shared receipt and stop rule
([D45](../decisions/decisions.md#d45--a-waiting-heavy-lock-one-shared-receipt-and-a-stop-rule-s-15))
are compared over the next five closed goals against the
[December gate time](../product/measurements.md#2026-12-23--december-gate-time-s-15): `wait_s` from
the `wait` rows, repeated passing gates, hours from the last tick to DONE, and defects found after
merge, which must not rise. The last two have no December figure, so the first of the five goals sets
theirs; rounds per task are judged by the count below alone. The role settings
([D46](../decisions/decisions.md#d46--a-current-model-and-a-stated-effort-for-every-role-s-15)) are
compared over the next ten Claude builds against the
[December roles](../product/measurements.md#2026-12-23--december-roles-s-15): minutes, output tokens
and rounds per task. If more than two of the ten need a second round because the work was wrong or
incomplete, the Claude builder returns to `high`. The harnesses' tasks differ, so compare each with
its own December figures, never with the other. Claim no saving before each set is measured.

The review order
([D47](../decisions/decisions.md#d47--the-merge-review-before-the-full-gate-and-a-review-of-every-later-change-s-16))
is compared over the next five closed goals that use it, against the
[review and gate minutes](../product/measurements.md#2026-12-23--review-and-gate-minutes-s-16): fix
reviews per goal and their minutes, and passing full gates replaced after review, whose target is
zero. Count the fix reviews from the goal's `.runs/<id>/fix-review-<key>.md` files and the replaced
gates from its `checks.jsonl`: each passing `full_gate` at close whose tree is none of the trees the goal's
milestones closed on, which are the trees of its `goal/<id>/<milestone>` tags. The log names neither cause nor purpose, so each counts, a step 8 sample included; a goal that
ran samples states their number beside the count. No command records a review's minutes, so note them privately when it runs; a missing note is
unknown. Claim no saving before the five are measured.

The waits and the small lane
([D48](../decisions/decisions.md#d48--a-standing-merge-authorization-the-next-approved-goal-a-small-lane-and-an-eight-hour-stop-s-18))
are compared over the next five closed goals against the
[idle time and waits](../product/measurements.md#2026-12-23--idle-time-and-waits-s-18): hours with nothing running,
chief stops by reason, and gate hours on goals that changed no code. No command records the first
two, so note them privately; a missing note is unknown. Claim no saving before the five are measured.

From a selected checkout, review its goal's private rolling report. The default window is seven
days, and `--days` accepts integers from 1 to 365. Use JSON by default, or save the offline HTML
to ignored local storage. The report uses the same inclusive UTC cutoff for all its sections.

```bash
python3 -B "$factory_scripts/report.py" --goal G-1 --days 7 --html
python3 -B "$factory_scripts/goal.py" cost --json --goal G-1
```

Check history comes from this checkout's `.runs/<id>/checks.jsonl`. The report tracks heavy-slot
wait and runtime separately in seconds, including measurement coverage, medians, p95 and failures.
For possible repeats, inspect same-tree command digests, then confirm the overlap of nested checks
in private commands and gate logs. Keep required samples, retries, full_gate,
e2e, migration proofs and review even when nested checks overlap.

The report's usage covers all goals across the repository's registered worktrees. `goal.py cost
--json` uses the approval tag's commit time by default, or the inclusive commit time of
`--since REF`. Usage counts tokens and transcripts. Gross tokens are input plus output.
Cached input is already part of input, and reasoning tokens are part of output where available.
Uncached tokens are gross minus cached input. Identifiable Codex automatic review is a subset
of Codex usage. Recorded responses are deduplicated and legacy counter growth still counts
where it adds usage. `null` or “Unknown” means unavailable. Check coverage before comparing
weeks, and keep waiting time separate from time saved.

This worked comparison is hypothetical. Its numbers illustrate decisions and are not measurements
of this product. Projects A and B adopt the workflow. C remains blocked by incompatible local
instructions and continues its existing workflow. Compare the same small work categories in both
weeks, recording changed scope separately.

| Project and comparable work | Baseline week | Following week |
|---|---|---|
| A, two small documentation milestones | 2 accepted, 0 repairs, 30 founder minutes | 2 accepted, 0 repairs, 25 founder minutes |
| A, full gate duration and waiting | 120 s runtime, waiting unknown | 118 s runtime, 12 min waiting |
| B, one focused bug-fix milestone | 1 accepted, 1 repair, 40 founder minutes | 1 accepted, 0 repairs, 35 founder minutes |
| B, full gate duration and waiting | 300 s runtime, 8 min waiting | 295 s runtime, 6 min waiting |
| C, blocked adoption | existing workflow, excluded from adoption comparison | still blocked, progress recorded separately |

In this example keep prioritizing returned work for one more week because accepted work holds
steady and repairs and founder effort do not rise. A's baseline wait is unknown, so aggregate
waiting improvement is unknown. The next week's success measure is the same accepted work with
no increase in repairs or founder minutes. Revert this practice if either rises for comparable
work. Record waiting timestamps in A before drawing a waiting-time conclusion.

Choose one reversible practice, such as prioritizing returned work before new dispatch. Record
its success measure and a revert condition before trying it. Next week keep it if comparable
observations support it, adjust it if evidence identifies a specific issue, or revert it if it
raises repairs or founder effort. With sparse evidence keep observing. Fix serious regressions
immediately. Unaffected projects continue their existing workflow.

To revert optional coordination, let active heavy checks finish, then stop supplying the lock
option. Keep the lock, private state and all evidence. To revert
instructions use the previous reviewed source, reconcile local edits, reinstall only with
authorization and repeat parity and per-project checks. Do not overwrite
modified harness files. Product release decisions remain separate from practice changes.
