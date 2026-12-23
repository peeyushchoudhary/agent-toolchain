# Agentic Factory

Run coding agents across several projects on one laptop, from the first task to the release decision.

[See the demo](#current-state) · [How it works](#architecture) · [Run locally](#run-locally) · [Factory runbook](docs/runbooks/factory.md) · [Documentation](docs/README.md) · [MIT](LICENSE)

![Three miniature production lines on a laptop converge at one inspection station with a manual lever.](.github/images/agentic-factory.webp)

## Overview

Agentic Factory shows which tasks are ready across your repositories.
Keep coding while another project runs expensive checks. You decide when to merge or release.

**Try it from the repository root** with Python 3.10+ and Git. No installation needed.

```bash
python3 install/skills/execution-methodology/scripts/goal.py portfolio "$PWD"
```

You get one slot per checkout root. Add more roots as arguments to compare projects.
The command reads committed plans and local tags without running project commands or
making network requests.

<details>
<summary>How to read the portfolio output</summary>

For example, if the first checkout is idle and the second path is invalid, both slots
appear in input order. The output omits paths and task descriptions.

```json
[
  {"slot": 1, "state": "idle", "goals": []},
  {"slot": 2, "state": "unavailable", "goals": []}
]
```

| Result | What to do next |
|---|---|
| `ok` | Follow the suggested action for each goal. Resolve blockers, seek approval, build or close. |
| `idle` | No active milestone is visible. This is normal when all milestones are tagged. |
| `unavailable` | Check the root, plan and [legacy layout](docs/runbooks/migrate-v5.md). Other slots still report results. Exit 1. |

Approval requires a local goal tag at the current commit or an ancestor.
Check uncommitted edits and overlapping work before dispatch.

</details>

## Current state

This repository uses Agentic Factory to run [project goals](docs/goals/) locally.
The `execution-methodology` skill ships for **Claude Code** and **Codex**.
No hosted CI or background scheduler is required.

<img src=".github/images/shared-checks.svg" alt="A runs a heavy check. B waits for the slot, runs focused tests meanwhile, then its heavy check runs after A finishes.">

[Set up the shared lock](docs/runbooks/factory.md#coordination-under-load)

On systems with POSIX `flock`, give participating `gate.py` runs expected to exceed two minutes
the same `--heavy-lock FILE`. Use an absolute path in a private directory outside all checkouts
and Git metadata. A busy slot prints `gate: waiting for the heavy slot`; **the check waits, then
runs**. Run it in the background where the harness limits command time, and inspect a holder that
seems stuck. The timeline's timing is illustrative.

When a milestone's full gate already runs its end-to-end suite, one receipt serves both. Work that
is not converging is parked with one founder decision. The independent merge review comes before the
full gate, and any code change after it needs a short follow-up review before the milestone is done.
Small changes take less process: a change only to the README or Markdown under `docs/`, outside
`docs/goals/`, needs no goal, and a small goal needs no plan review. In a private repository, the founder's standing authorization line lets the chief
merge a goal that is done; without it the chief waits for the founder's word. After a goal closes,
the chief starts the next approved one.
Every dispatched role runs a pinned model at a stated effort, listed in the
[role guide](install/skills/execution-methodology/references/roles.md).
Whether these save time is not yet measured; the weekly comparison tracks it.

Use the private report to review heavy-slot waits and possible repeat checks. Audit linked
worktrees and preview one retirement after integration. Retirement keeps legacy checkouts without
a registration marker. If one linked worktree contains another, it keeps both.
[Weekly report](docs/runbooks/factory.md#weekly-improvement) ·
[Worktree retirement](docs/runbooks/factory.md#retire-an-integrated-worktree)

## Product requirements

| Question | Where to look |
|---|---|
| Who is this for, and what belongs in the product? | [Product requirements](docs/product/prd.md) |
| How do projects share the same machine? | [Portfolio and shared checks](docs/product/features/portfolio.md) |
| What evidence does a first release or update need? | [Release preparation](docs/product/features/release-preparation.md) |
| What has actually been measured? | [Measurements and limitations](docs/product/measurements.md) |

<details>
<summary>How a feature becomes an approved goal</summary>

![A goal starts with spec.md, includes design.md when needed and ends with a task plan in plan.md.](.github/images/goal-design.webp)

| [Spec](install/skills/execution-methodology/references/planning.md#templates) | [Design](install/skills/execution-methodology/references/design.md) | [Plan](install/skills/execution-methodology/references/planning.md) |
|---|---|---|
| Name the user, problem and observable acceptance criteria. | Describe interfaces, data, risks and alternatives. Skip only for `touches: [none]`. | Give each task a scope, dependencies, a named test and a check to run. |

The other vendor reviews the plan once, with its design when present; a small goal skips this
review. Resolve blocking findings
before the founder approves the goal with a Git tag.

</details>

## Architecture

The **chief** is your main session in each repository. Independent builders work in parallel
once their dependencies are committed. The chief integrates one change at a time.

![The chief assigns approved work to separate Git worktrees, integrates changes and obtains an independent merge review, then fixes and a fix review, then full and end-to-end checks before checking completion.](.github/images/milestone-flow.svg)

<details>
<summary>Who can change code, and what evidence is required?</summary>

| Role | Responsibility | Boundary |
|---|---|---|
| Scout | Find relevant files, patterns and tests | Read-only |
| Builder | Implement a ready task in its own worktree | Stay within the task's files and stage the change |
| Chief | Integrate, test, commit and collect receipts | After review, record full and end-to-end results for the exact tree, plus required migration proofs |
| Reviewer | Check the milestone diff, then every later change, against the approved criteria | Read-only review by the other vendor |

The merge review comes before the full gate. Any content changed after it, fixes of its findings
included, needs a passing fix review and fresh test results before the milestone is done.

</details>

### From completed work to release

![A test receipt, an inspection kit and a manual switch represent development checks, release evidence and founder approval.](.github/images/release-checks.webp)

| Is development complete? | Is the release prepared? | Who authorizes it? |
|---|---|---|
| `goal.py done` checks the plan, commits, review findings and test receipts for this Git tree. | `goal.py launch` checks the exact commit and tree for missing evidence, parked work and failed checks. | The founder decides after checking the evidence. Even when `prepared`, the result says `"authorized": false`. |

<details>
<summary>What can still block a first release or an update?</summary>

| Situation | Evidence to check |
|---|---|
| Every candidate | Exact commit and tree, critical journey, smoke result, observation window, stop conditions, containment and recovery |
| First release | How to restore safe state without a previous version |
| Update | The previous working version and how to restore any changed state |
| Data, authentication, external changes or elevated risk | An isolated rehearsal with synthetic data |

A milestone can pass `done` with a documented parked task. Any parked task in the goal
blocks `launch`, which also requires a matching [local evidence record](docs/runbooks/factory.md#first-launch-and-updates).
The read-only launch check disables Git clean and process filters, so its view of the
working tree can differ from the ordinary completion check.

</details>

[Architecture and trade-offs](docs/architecture/methodology.md) · [Agent roles](docs/architecture/personas.md) · [Launch record example](docs/runbooks/factory.md#first-launch-and-updates)

## Components

The [installer source](install/) contains everything shipped to both coding environments.

| Entry point | Responsibility | Guide |
|---|---|---|
| [`goal.py`](install/skills/execution-methodology/scripts/goal.py) | Read portfolios, find ready tasks, check milestones and releases, and report repository token usage | [Workflow](docs/runbooks/factory.md) |
| [`gate.py`](install/skills/execution-methodology/scripts/gate.py) | Run checks, coordinate heavy work and record receipts | [Shared checks](docs/runbooks/factory.md#coordination-under-load) |
| [`report.py`](install/skills/execution-methodology/scripts/report.py) | Compare private wait, runtime, possible repeats and token usage | [Weekly improvement](docs/runbooks/factory.md#weekly-improvement) |
| [`workspaces.py`](install/skills/execution-methodology/scripts/workspaces.py) | Audit linked worktrees and retire one verified idle checkout | [Worktree retirement](docs/runbooks/factory.md#retire-an-integrated-worktree) |
| [`SKILL.md`](install/skills/execution-methodology/SKILL.md) | Guide the chief through an approved goal | [Methodology](docs/architecture/methodology.md#shape) |
| [`agents/`](install/skills/execution-methodology/agents/) | Pin the model and permissions for each builder, scout and reviewer | [Models and roles](install/skills/execution-methodology/references/roles.md) |

<details>
<summary>Installation, verification and repository safeguards</summary>

| Entry point | Responsibility | Guide |
|---|---|---|
| [`install.sh`](install/install.sh) | Install, update or remove shared files | [Installation](install/README.md) |
| [`verify.sh`](install/verify.sh) | Verify the source or compare installed copies | [Repository gate](install/README.md#the-gate) |
| [`global.md`](install/global.md) | Supply operating rules across projects | [Instructions](docs/architecture/methodology.md) |
| [`modmap.py`](install/skills/execution-methodology/scripts/modmap.py) | Select test modules from the files a task may change | [Module map](install/skills/execution-methodology/references/modules.md) |
| [`migrations.py`](install/skills/execution-methodology/scripts/migrations.py) | Validate approved test replacements and their required proofs | [Test migrations](install/skills/execution-methodology/references/test-migrations.md) |
| [`docs.py`](install/skills/execution-methodology/scripts/docs.py) | Check links and freshness, generate the index and pointers | [Repository rules](install/skills/execution-methodology/references/repository.md) |
| [`guard.py`](install/skills/execution-methodology/scripts/guard.py) and [`git-hooks.sh`](install/skills/execution-methodology/scripts/git-hooks.sh) | Check commits for private data and guard pushes | [Git hooks](docs/runbooks/github.md#the-guard) |

</details>

## Run locally

### Verify a fresh clone

Run the source checks from the repository root. Installed files stay untouched.

```bash
(cd install && ./install.sh --dry-run && ./verify.sh)
```

After `verify: PASS`, rehearse the workflow in disposable homes for both tools. This separate
end-to-end check makes no live model calls.

```bash
install/skills/execution-methodology/tests/e2e_run.sh
```

### Adopt the workflow

**Shared installation affects every project using that home.** Review the dry run and preserve
any local edits before replacing them. After authorizing the change, install and check the
installed files against the source.

```bash
(cd install && ./install.sh && ./verify.sh --installed-only)
```

| When | Next step |
|---|---|
| After installation | Restart sessions and [verify each checkout](docs/runbooks/factory.md#per-project-adoption) with its own hooks and tests. |
| A project still has `docs/agents/execution/runtime.json` | Follow the [legacy migration guide](docs/runbooks/migrate-v5.md) before adoption. |
| Other compatibility issues | Keep the existing workflow. Review the [repository layout](docs/runbooks/migrate-layout.md) or [rollback](install/README.md#rollback). |
| Each week | Compare completed work, repairs and founder time. Separate waiting from runtime and [adjust one practice](docs/runbooks/factory.md#weekly-improvement). |

## Working in this repository

Agents start with [AGENTS.md](AGENTS.md). The [repository gate](#verify-a-fresh-clone) must end
with `verify: PASS`. Keep private evidence under ignored `.runs/` and edit shipped behavior in
`install/`.

Work lands through [one pull request per milestone](docs/runbooks/github.md#rules) after review
and `goal.py done`. Push, merge, deploy and publish each require explicit founder authorization.

<!-- covers: [install/install.sh, install/verify.sh, install/global.md, install/skills/execution-methodology/SKILL.md, install/skills/execution-methodology/scripts/**, install/skills/execution-methodology/agents/**, .github/images/**] -->
