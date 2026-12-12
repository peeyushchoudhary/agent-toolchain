# Agentic Factory — repository contract

Local tooling for development across projects and first-release preparation. Read [docs/README.md](docs/README.md) for task context.

## Verification

The repository gate is `cd install && ./install.sh --dry-run && ./verify.sh`; its last line,
`verify: PASS`, is the verdict. During a goal, run it through `gate.py receipt`: a failure recorded
in the goal's baseline is not attributed to the change, and a new one is.

## Boundaries and authority

This public repository must contain no project names, personal paths, account identifiers, or
private business facts — in commit messages as well as files: no `Claude-Session:` trailers here.
Nothing enforces the commit-message half; it is a rule, not a guard.

`install/` authors shipped skills and hooks. Edit source, never installed copies. Executable tooling and tests override prose.
Claims need executable or documented evidence; measurements route to
[measurements.md](docs/product/measurements.md).

Keep false starts and reversals as labelled rationale, never as current authority. `gh` and `ripgrep`
remain optional to the core. This repository follows its shipped standard in [D17](docs/decisions/decisions.md#d17--this-repository-complies-with-the-standard-it-ships).

## Methodology

- Rules: [the execution-methodology skill](install/skills/execution-methodology/SKILL.md) (v7.3).
- Goals: [docs/goals/](docs/goals/), each a `spec.md`, a `design.md` unless `touches` is `none`,
  and a `plan.md`.
- Pages: frontmatter on each; `docs.py` generates the index and pointer files, never hand-edited.
- Design and accepted risks: `docs/architecture/methodology.md`.
- Decisions and retained history: [decisions.md](docs/decisions/decisions.md).
- Local workflow: [factory.md](docs/runbooks/factory.md).

Push, merge, deploy and publish require explicit founder authorization. DONE and launch
preparation establish evidence only. Keep private records in ignored storage.
