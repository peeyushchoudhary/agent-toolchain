---
summary: Install shared instructions, adopt them per project, select local work, coordinate heavy checks and prepare first releases with manual authority. Compare one practice weekly using local evidence, including partial adoption and unknown timing.
read-when: Adopting Agentic Factory, coordinating local projects or preparing a first release
covers: []
last-verified: 2026-12-12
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
Use the same option on heavy `baseline` and `receipt --name e2e` runs, or on `--modules all`
in place of `--cmd` for a module full gate. Ordinary focused checks omit the option.

Exit 0 reports success under the existing gate rules. Exit 1 reports a failed check or evidence
refusal. Exit 2 reports usage, file or platform errors. Exit 3 prints `gate: DEFERRED` before
children, receipts or retries change. Never tick deferred work. Continue ordinary work and retry
the required gate after the holder finishes, giving a waiting release priority over a sample.
Avoid busy polling. Keep required full samples, retries, E2E, migration proofs and review.
The lock coordinates participating processes only. After abnormal exit inspect surviving children
before retrying. Never unlink or replace the lock file while it is in use.

## First launch and updates

Complete the existing close checks, including full_gate, e2e, declared migration proofs and the
pinned merge review. Then assess the exact committed candidate from its checkout.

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
needs matching records and required receipts again.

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
runtime. Waiting starts when ready work is deferred and ends at admission. Record those timestamps
separately. Missing waiting time is unknown, never zero. Load readings cannot supply it.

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

To revert optional coordination stop supplying the option after active runs finish. Keep the
lock and all evidence. To revert instructions use the previous reviewed source, reconcile local
edits, reinstall only with authorization and repeat parity and per-project checks. Do not overwrite
modified harness files. Product release decisions remain separate from practice changes.
