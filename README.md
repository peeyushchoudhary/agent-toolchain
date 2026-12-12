# Agentic Factory

## Overview

Agentic Factory coordinates local development across projects and prepares first releases.
A founder and repository chiefs use approved goals, lightweight task worktrees and local checks.
A read-only portfolio helps select work, participating heavy checks share one slot, and release
preparation exposes evidence gaps for an exact candidate. The founder authorizes external actions.
There is no hosted service or CI.

## Current state

In use for goal execution. Source also ships portfolio selection, optional heavy-gate admission
and first-release/update preparation. The installed skill remains `execution-methodology` for
Claude Code and Codex. Existing guards, model pins, reviews, full/E2E checks and migration proofs
remain required. Source verification and disposable installed rehearsal establish their exercised
scope. Local rollout and live-provider checks require separate evidence and authorization.
Work in flight is under [docs/goals/](docs/goals/). The [factory runbook](docs/runbooks/factory.md)
covers shared-home adoption, per-project verification and weekly improvement.

## Product requirements

| Page | What it holds |
|---|---|
| [prd.md](docs/product/prd.md) | Users, jobs, principles, surface and non-goals |
| [Portfolio](docs/product/features/portfolio.md) | Committed work selection and cooperative heavy checks |
| [Release preparation](docs/product/features/release-preparation.md) | Candidate evidence and limits of prepared |
| [measurements.md](docs/product/measurements.md) | The numbers behind the methodology's choices |

## Architecture

```mermaid
flowchart LR
    tag["Founder's approval tag"] --> chief["Chief session"]
    chief --> builders["Builders in worktrees"]
    builders --> receipts["gate.py receipts"]
    receipts --> review["Other vendor's review"]
    review --> done["goal.py done"]
    done --> authority["Founder authorization"]
    done --> launch["Local launch preparation"]
    launch --> authority
    authority --> merge["PR merge or release action"]
```

Once the founder tags a goal approved, the chief session hands each task to a builder in its own
worktree, records gate receipts, has the other vendor review the milestone diff, and prepares the PR
once `goal.py done` passes. Push, merge, deploy and publish require explicit founder authorization.
Launch reads committed state and local evidence without running tests or changing project state.
Its cleanliness check disables Git clean/process drivers, while ordinary DONE retains Git
conversions, so their cleanliness results can differ. Prepared reports documentary completeness
and always returns `authorized` false. Design, reasons and accepted risks are in
[methodology.md](docs/architecture/methodology.md).

## Components

| Component | Responsibility | Entry point | Page |
|---|---|---|---|
| `install.sh` | Installs, updates or uninstalls the skill, global file and agent files in both homes, naming any installed file edited in place | `install/install.sh` | [install/README.md](install/README.md) |
| `verify.sh` | The repository gate; its last line is the verdict | `install/verify.sh` | [install/README.md](install/README.md#the-gate) |
| `global.md` | The global instruction file both harnesses load | `install/global.md` | [methodology.md](docs/architecture/methodology.md) |
| The skill | The rules for running a goal, with references loaded on demand | `install/skills/execution-methodology/SKILL.md`, `references/` | [methodology.md](docs/architecture/methodology.md#shape) |
| `goal.py` | Goal execution, read-only portfolio, launch preparation and migration proof descriptors | `scripts/goal.py` | [methodology.md](docs/architecture/methodology.md#shape) |
| `gate.py` | Runs gates with optional `--heavy-lock` admission and tree-bound receipts | `scripts/gate.py` | [methodology.md](docs/architecture/methodology.md#shape) |
| `modmap.py` | Loads the test-module map and picks the modules a task's writes reach | `scripts/modmap.py` | [modules.md](install/skills/execution-methodology/references/modules.md) |
| `migrations.py` | Validates exact immutable-test substitutions and generates proof descriptors | `scripts/migrations.py` | [test-migrations.md](install/skills/execution-methodology/references/test-migrations.md) |
| `docs.py` | Page lint, index, pointers, `reads:` ranges, links and the stale warning | `scripts/docs.py` | [repository.md](install/skills/execution-methodology/references/repository.md) |
| `guard.py` with `git-hooks.sh` | Blocks private facts, secrets and direct default-branch pushes at commit and push | `scripts/guard.py`, `scripts/git-hooks.sh` | [github.md](docs/runbooks/github.md) |
| The agent files | The builder, reviewer and scout roles for each harness | `agents/` | [roles.md](install/skills/execution-methodology/references/roles.md) |

Paths under `scripts/` and `agents/` are inside `install/skills/execution-methodology/`.

## Run locally

From a fresh clone, with Python 3.10+ and Git, verify source without changing harness homes.

```bash
(cd install && ./install.sh --dry-run && ./verify.sh)
python3 install/skills/execution-methodology/scripts/goal.py portfolio "$PWD"
```

Append other trusted checkout roots as separate arguments. Portfolio verifies each is a checkout
root with a readable HEAD and valid committed plans, and rejects legacy checkouts independently.
It resolves only local `refs/tags/goal/<id>/*` through `git for-each-ref`, so lookalike branches
cannot grant approval or hide milestones. Approval must be an ancestor of HEAD. It runs no
project commands or network requests. Unavailable inputs remain visible and exit 1.

After authorized local rollout and reconciliation of installed edits, install once per harness home.

```bash
(cd install && ./install.sh && ./verify.sh --installed-only)
```

Shared-home changes affect all projects using them. Adoption is a separate operation with
installed parity, refreshed sessions and guard and workflow checks per checkout. Blocked projects
continue their existing workflow. Follow the [factory runbook](docs/runbooks/factory.md) for
these checks and first-launch JSON. Heavy checks share one stable absolute lock file in a
trusted private directory outside checkouts and Git metadata. The runbook works from source
before installation. Installation options and rollback are in [install/README.md](install/README.md).

## Working in this repository

Agents start at [AGENTS.md](AGENTS.md). The gate is `cd install && ./install.sh --dry-run &&
./verify.sh`, and its last line, `verify: PASS`, is the verdict.

Work lands as goals under [docs/goals/](docs/goals/), each milestone merged by PR. After the merge
review and `goal.py done` pass, explicit founder authorization permits the branch push and PR.
Merge and release actions each require founder authority.

[MIT license](LICENSE)

<!-- covers: [install/install.sh, install/verify.sh, install/global.md, install/skills/execution-methodology/SKILL.md, install/skills/execution-methodology/scripts/**, install/skills/execution-methodology/agents/**] -->
