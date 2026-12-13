---
summary: How this repository applies the rules the skill's `references/repository.md` sets for every repository: where each kind of file belongs, from the contract and `install/` to the product, architecture, decision, runbook, goal and archive pages and the generated pointer files. Which pages are dated records, `docs/agents/lessons.md` among them where one exists, and which state only what is true now. What enforces the standard in `install/verify.sh`: `docs.py links`, the dangling-name check, `docs.py lint` and the always-loaded size ceiling. The product minimum is in the reference.
read-when: Adding, moving or removing a file, or deciding where something belongs
covers: [docs/**]
last-verified: 2026-12-13
---

# Repository standard

The layout this repository keeps:

```
README.md                      front page for a human: the seven sections of the skill's
                               references/repository.md
AGENTS.md                      the contract, at most 300 words; CLAUDE.md is the one line @AGENTS.md
install/                       the single authored source of everything installed
docs/README.md                 prose, then the index table docs.py index prints: one line per page
docs/architecture/             how it works and why
docs/decisions/                decisions.md, one record
docs/product/prd.md            the product: users, jobs, principles, surface, non-goals
docs/product/features/         one page per feature
docs/product/measurements.md   dated numbers
docs/runbooks/                 procedures
docs/goals/<id>/               spec.md, design.md unless touches is none, plan.md; one per goal
                               optional approval-frozen test-migrations.json
docs/goals/modules.json        the test-module map (D33): each module's paths, needs and test
                               command; approved with a plan, protected after; a task
                               whose writes name it may grow it, never shrink it (D38),
                               except D41's exact declared substitution
docs/archive/                  pointers to tags; nothing current
.claude/rules/<page-slug>.md   generated: one pointer file per page with a non-empty covers; the
                               slug is the page's path under docs/ with `/` as `--`
AGENTS.md pointer block        generated: in the nearest AGENTS.md, which must carry the markers (an
                               unmarked one is reported, never written), the pages covering that
                               directory; docs/AGENTS.md holds only this page's block, since the
                               root AGENTS.md is a table of contents under the 1,350-word ceiling
```

The rules every repository follows (the README, the layout, the agent files, the lifecycle and the
product minimum) are the skill's
[references/repository.md](../../install/skills/execution-methodology/references/repository.md);
this page is how this repository applies them.

The optional goal-local `test-migrations.json` is a closed, approval-frozen declaration, not a
map override or general retirement list. It binds unchanged originals and named successors;
`migrations.py` validates it, and `goal.py migration-proofs` prints the exact evidence commands.
It and its originals are implicitly protected throughout the goal. The
[test-migrations reference](../../install/skills/execution-methodology/references/test-migrations.md)
sets command grammar, receipts, goal-scoped preservation and approval-tag trust limits.

**Generated files.** The index table, the pointer files and the block between
`<!-- docs.py pointers -->` and `<!-- /docs.py pointers -->` are written by `docs.py` from each
page's frontmatter (`summary` of at most 120 words, `read-when`, `covers`, `last-verified`), never
by hand.

**Records and pages.** `decisions.md`, `measurements.md`, `docs/goals/<id>/**` and, in a
repository that has one, `docs/agents/lessons.md` are records: dated entries that may name removed
components as rationale.
`decisions.md` and past reviews retain the model used at the time. Check
[roles.md](../../install/skills/execution-methodology/references/roles.md) for current pins.
The tests compare those pins with both harnesses' agent files, the review command and
the examples in the [Codex runbook](../runbooks/codex.md).
`docs/goals/modules.json` states the current map. Every other page states what is true now; history
stays in git and its tags.

Private root lists, launch evidence, review output, worktree ownership and saved reports stay
in ignored `.runs/`, outside generated navigation. Shared job state belongs in an absolute,
user-owned mode 0700 directory outside checkouts and Git metadata. Audit supplied roots offline.
Targeted retirement checks the integrated HEAD and matches the ownership record to a private
marker in Git's worktree administration directory. Audits count legacy records. Retirement
keeps unmarked worktrees and both linked checkouts when one contains the other. See the
[worktree procedure](../runbooks/factory.md#retire-an-integrated-worktree).
Source verification precedes adoption. Shared installed parity and each checkout's
compatibility, guards and workflow checks are separate operations in the
[factory runbook](../runbooks/factory.md).

**Enforcement** is in `install/verify.sh`. The link check `docs.py links` checks that
every relative link in `AGENTS.md`, `README.md` and `docs/` resolves, anchors included, and each
`AGENTS.md` has its `CLAUDE.md` twin. `docs.py lint` checks the four frontmatter keys on pages
other than the index, goals and agent files, the generated index table and `docs.py pointers
--check`. The dangling-name check rejects retired names outside its documented exclusions.

`docs.py stale` uses committed covered paths only. A later day than `last-verified` is stale.
On the same day, a covered commit is stale only when its committer timestamp is later than the
page's own last commit. README uses the first covers comment outside a fence and compares
committer timestamps directly with its own last commit. Uncommitted changes do not count.
Recheck freshness at integrated HEAD after committing the verified pages. Empty covers opt out.
`docs.py stale` exits 1 for findings, which `verify.sh` reports as a warning without failing.
Tracked generated files count when covered, ignored private evidence does not. The size
test caps `AGENTS.md`, `install/global.md` and the skill's `SKILL.md` at 200 lines each and 1,350
words together. Review checks the layout itself.

A product repository needs less: the product minimum in
[references/repository.md](../../install/skills/execution-methodology/references/repository.md#layout).
