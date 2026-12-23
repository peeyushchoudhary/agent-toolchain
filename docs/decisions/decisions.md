---
summary: Decision index and retained history. D29–D40 define local goal execution and evidence. Both D41 records remain, covering immutable-test migrations and reviewer effort. D42 names Agentic Factory and its local coordination and release preparation. D44 records private reporting and local worktree retirement; D45 replaces its queue with a waiting lock, D46 sets every role's current model and effort, D47 puts the merge review before the full gate and reviews every later change, and D48 lets a standing line authorize a goal's merge and sizes process to the change.
read-when: Making or citing a decision, or asking why the methodology is the way it is
covers: []
last-verified: 2026-12-23
---

# Decisions

A **standing** decision is in force; other rows are history. D1–D19 keep their full text because
the S-1 plan protects it, so a section whose row is not standing is rationale only. Removed text is
at commit `7bf35e7`, D28 at `archive/v6-followups-2026-10-09`.

| Id | Date | Decision | Status |
|---|---|---|---|
| [D1](#d1--the-readme-is-a-fourth-disclosure-layer-not-part-of-the-agent-route) | 2026-07-26 | The README is a fourth disclosure layer | superseded by D29; its questions restored as prose by D36 |
| [D2](#d2--secret-scanning-and-branch-protection-run-locally-not-on-github) | 2026-07-26 | Secret scanning and branch protection run locally | standing |
| [D3](#d3--the-secret-scan-reads-every-commit-in-the-pushed-range-not-the-net-diff) | 2026-07-26 | The secret scan reads every commit in the pushed range | standing |
| [D4](#d4--merge-commits-never-squash) | 2026-07-26 | Merge commits, never squash | standing |
| [D5](#d5--history-is-link-checked-but-never-crawled) | 2026-07-26 | History is link-checked but never crawled | superseded by D29 |
| [D6](#d6--budgets-and-depth-apply-to-the-route-not-to-everything-reachable) | 2026-07-26 | Budgets and depth apply to the route only | superseded by D29 |
| [D7](#d7--persona-definitions-are-generated-not-hand-maintained-per-harness) | 2026-07-26 | Persona definitions are generated | superseded by D29 |
| [D8](#d8--judges-cannot-edit-structurally) | 2026-07-26 | Judges cannot edit, structurally | loop half superseded by D29; judges stay read-only |
| D9 | 2026-07-26 | Cross-harness dispatch rejected | removed |
| D10 | 2026-07-26 | Implementation split into two tiers | removed |
| [D11](#d11--only-the-graphs-learnings-are-committed-not-the-graph) | 2026-07-26 | Only the graph's learnings are committed | superseded by D29 |
| [D12](#d12--report-never-scaffold-at-session-start) | 2026-07-26 | Report, never scaffold, at session start | superseded by D29 |
| D13 | 2026-08-08 | A documentation/tooling taxonomy of its own | removed |
| D14 | 2026-08-08 | Bounded repairs and review | removed |
| D15 | 2026-08-08 | Read-only judges test writable copies | removed |
| D16 | 2026-08-21 | Onboarding and conformance stay two skills | removed |
| [D17](#d17--this-repository-complies-with-the-standard-it-ships) | 2026-08-22 | This repository complies with the standard it ships | standing; its layout and validator superseded by D30 and D36 |
| [D18](#d18--the-decisions-record-stays-one-file-inside-docsdecisions) | 2026-08-22 | The decisions record stays one file | standing; the README beside it removed at S-1 |
| [D19](#d19--no-compression-proxy-in-this-repository) | 2026-08-22 | No compression proxy in this repository | standing |
| D20 | 2026-08-22 | The conformance skill is published | removed |
| D21 | 2026-08-22 | The vendored conformance suite needs the layer installed | removed |
| D22 | 2026-08-22 | Publishing a skill and mirroring it to Codex came apart | removed |
| D23 | 2026-08-22 | The ninth conformance check reports and owns no repair | removed |
| D24 | 2026-08-22 | The persona test directory is not vendored | removed |
| D25 | 2026-08-22 | The vendored-drift baseline names its findings | removed |
| D26 | 2026-08-25 | The vendored check reads the installer's preserve list | removed |
| D27 | 2026-10-06 | Approved completion and technical recovery | removed |
| D28 | 2026-10-08 | Review closure ends in fixes, not in grants | archived, never merged |
| [D29](#d29--simplified-goal-execution-methodology-v7-one-look-per-artifact-a-mechanical-gate-two-touchpoints) | 2026-10-09 | Simplified goal execution (methodology v7) | standing; pilot clause amended by D30, ended by D35; its single review round amended by D47 for changes after the merge review; its reviews and touchpoints amended by D48 |
| [D30](#d30--methodology-v71-context-roles-and-planning-documents-s-2) | 2026-10-09 | Methodology v7.1: context, roles and planning documents (S-2) | standing |
| [D31](#d31--the-skill-is-model-invocable-the-chief-is-the-root-session-never-a-subagent) | 2026-10-10 | The skill is model-invocable; the chief is the root session, never a subagent | standing |
| [D32](#d32--methodology-v72-each-tasks-gate-chosen-at-planning-builders-dispatched-by-dependency-s-6) | 2026-10-13 | Methodology v7.2: each task's gate chosen at planning, builders dispatched by dependency (S-6) | standing |
| [D33](#d33--methodology-v73-a-test-module-map-picks-task-gates-composes-the-full-gate-and-retries-a-failed-module-once-s-7) | 2026-10-13 | Methodology v7.3: a test-module map picks task gates, composes the full gate and retries a failed module once (S-7) | standing |
| [D34](#d34--post-merge-cleanup-the-chief-records-its-worktrees-and-removes-what-originmain-holds-s-8) | 2026-10-13 | Post-merge cleanup: the chief records its worktrees and removes what origin/main holds (S-8) | standing |
| [D35](#d35--the-pilot-and-its-stop-rule-have-ended-s-9) | 2026-10-13 | The pilot and its stop rule have ended (S-9) | standing |
| [D36](#d36--the-readme-answers-seven-questions-again-the-repository-rules-ship-with-the-skill-docspy-links-s-10) | 2026-10-14 | The README answers seven questions again; the repository rules ship with the skill; docs.py links (S-10) | standing |
| [D37](#d37--exact-model-ids-the-cross-vendor-review-runs-through-goalpy-review) | 2026-10-15 | Exact model IDs; the cross-vendor review runs through goal.py review | standing |
| [D38](#d38--the-module-map-may-grow-never-shrink-builders-never-route-around-a-guard) | 2026-10-16 | The module map may grow, never shrink; builders never route around a guard | standing; amends D33's protected map |
| [D39](#d39--a-re-approval-pushes-the-moved-approval-tag-with-a-lease) | 2026-10-16 | A re-approval pushes the moved approval tag with a lease | standing; closes S-9's parked merge-review R1 |
| [D40](#d40--a-full-gate-that-failed-only-on-named-tests-is-completed-by-rerunning-those-tests) | 2026-10-19 | A full gate that failed only on named tests is completed by rerunning those tests | standing; reverses the per-test rerun D33 rejected |
| [D41](#d41--the-gpt-6-astra-reviewer-runs-at-medium-effort) | 2026-11-01 | The gpt-6-astra reviewer runs at medium effort | standing; amends D37's reviewer effort |
| [D42](#d42--agentic-factory-keeps-local-development-and-release-authority-separate) | 2026-12-12 | Agentic Factory adds local coordination and release preparation | standing; its merge authority amended by D48 |
| [D43](#d43--pin-the-current-model-in-each-factory-role) | 2026-12-12 | Pin the current model in each Factory role | standing; its Claude pins amended by D46 |
| [D44](#d44--session-bound-checks-and-local-worktree-retirement) | 2026-12-13 | Session-bound checks and local worktree retirement | standing for usage, reporting and worktree retirement; its job queue and session tool superseded by D45 |
| [D45](#d45--a-waiting-heavy-lock-one-shared-receipt-and-a-stop-rule-s-15) | 2026-12-23 | A waiting heavy lock, one shared receipt and a stop rule (S-15) | standing; supersedes D44's queue and session tool |
| [D46](#d46--a-current-model-and-a-stated-effort-for-every-role-s-15) | 2026-12-23 | A current model and a stated effort for every role (S-15) | standing; amends D43's Claude pins |
| [D47](#d47--the-merge-review-before-the-full-gate-and-a-review-of-every-later-change-s-16) | 2026-12-23 | The merge review before the full gate, and a review of every later change (S-16) | standing; amends D29's single review round; its stage list amended by D48 |
| [D48](#d48--a-standing-merge-authorization-the-next-approved-goal-a-small-lane-and-an-eight-hour-stop-s-18) | 2026-12-23 | A standing merge authorization, the next approved goal, a small lane and an eight-hour stop (S-18) | standing; amends D29's reviews and touchpoints, D42's merge authority and D47's stage list |

---

## D1 — The README is a fourth disclosure layer, not part of the agent route

**Chose:** a separate seven-section contract for `README.md`, gated structurally.

**Over:** folding it into `docs/agents/`, or leaving it ungated.

**Why:** `AGENTS.md` routes an agent; `README.md` helps a human judge whether the project is real.
The validator proves structure; a PR-template check owns honesty.

---

## D2 — Secret scanning and branch protection run locally, not on GitHub

**Chose:** a `pre-push` hook.

**Over:** GitHub Secret Protection (~$19/committer/month) and a paid plan for protected branches.

**Why:** both are paid on private repos, and the operating model already says local gates are the
only gates. Zero cost, and it runs where the work happens.

**Consequence:** the guard is per-clone, because git never clones hooks. Session start flags a clone
that is missing it.

---

## D3 — The secret scan reads every commit in the pushed range, not the net diff

**Chose:** `git log -p` over the range.

**Over:** `git diff base..local`.

**Why:** a credential added in one commit and removed in the next still ships to the server and
stays recoverable, but the net diff cancels the two out. The net-diff version was written first and
verifiably missed exactly that case in testing.

---

## D4 — Merge commits, never squash

**Chose:** `gh pr merge --merge`, plus a milestone tag.

**Over:** squash (one clean commit per milestone) or rebase.

**Why:** with no CI, the commit history is the only audit trail. Squashing discards the per-commit
record, and a rebase rewrites the SHAs that tags and notes point at. The milestone tag is also what
the goal tools use to find a milestone's tree.

---

## D5 — History is link-checked but never crawled

**Chose:** exclude `docs/archive/`, `docs/superpowers/`, `docs/eval-reports/` from the disclosure
crawl while still validating links *into* them.

**Over:** crawling everything reachable.

**Why:** a plan written months ago should cite files that have since moved; that is what makes it
history. Crawling it produced 117 correct-by-the-letter stale-path warnings that buried the one
real breakage.

---

## D6 — Budgets and depth apply to the route, not to everything reachable

**Chose:** apply `--max-depth` and the guide budget only to entry files and `docs/agents/`.

**Over:** applying them to every crawled document.

**Why:** a 2,800-word PRD is not a disclosure failure; it is a PRD. Warning about it is correct by
the letter and wrong by the purpose, which is how a report gets ignored.

---

## D7 — Persona definitions are generated, not hand-maintained per harness

**Chose:** one harness-neutral source, rendered to Claude markdown and Codex TOML.

**Over:** maintaining both formats by hand, or a neutral format nobody authors in.

**Why:** two hand-maintained formats drift the first time anyone forgets, and silently, because a
harness quietly runs an older persona. Project-level agents also override a same-named user agent
wholesale, so "base persona plus project direction" cannot be expressed by file placement. A
project therefore adds whole personas under their own names and does not overlay a base persona.

---

## D8 — Judges cannot edit, structurally

**Chose:** an allow-list of read-only tools on Claude and `sandbox_mode = read-only` on Codex for
every judging persona, enforced by the renderer, which refuses a judging source that declares more.

**Over:** instructing them not to edit.

**Why:** "a builder never approves their own work" is only a guarantee if enforced. It also removes
the failure where a reviewer quietly patches the defect it found, so the defect is never recorded.
Because the renderer fixes the set of judging personas, a persona cannot leave it by editing its
own file.

---

## D11 — Only the graph's learnings are committed, not the graph

**Chose:** commit `graphify-out/reflections/` and `graphify-out/memory/` (~36 KB); keep the 22 MB
graph and 65 MB cache ignored.

**Over:** committing all of `graphify-out/` (168 MB), or none of it.

**Why:** every rebuild rewrites a reproducible 22 MB blob; the query lessons do not regenerate and
accumulate from real use.

---

## D12 — Report, never scaffold, at session start

**Chose:** session hooks that describe problems and name the fix command.

**Over:** hooks that create the missing files.

**Why:** they fire in every directory a session starts in, including scratch clones and
repositories that are not yours; files created there are unexplained untracked files in someone
else's tree. The hook tells; the human decides.

---

## D17 — This repository complies with the standard it ships

**Chose:** keep `docs/{agents,architecture,product,decisions,runbooks,archive}/`, each with a
`README.md` naming its purpose and authority, and run `validate_disclosure.py --standard` against
this repository from `install/verify.sh`.

**Over:** a documentation/tooling taxonomy of this repository's own, justified by "empty
application tiers would imply false authorities" and by the default route check being
authoritative; and over amending the standard so a tool repository needs fewer directories.

**Why:** the second premise of the own-taxonomy option was false, measured. The default route check
does not evaluate the standard at all; it prints `NOT RUN cross-project structure standard: not
requested`. Pointed at the standard, the same script reported seven errors and exit 1. The first
premise is true only of empty tiers, and every directory here holds real documents. Amending the
standard was rejected because its own words are "One layout for every project", and a tool
repository exempting itself from the layout it asks every other repository to adopt hides the
failure the exemption would cause.

**Consequence:** each move spends one route hop, and the validator warns `too-deep` past two, so
`docs/README.md` links every document directly as well as linking the six area indexes.

---

## D18 — The decisions record stays one file inside `docs/decisions/`

**Chose:** `docs/decisions/decisions.md`, with a short `README.md` beside it stating purpose and
authority.

**Over:** `docs/decisions/README.md` holding the record, and one file per decision.

**Why:** the word-budget exemption for an accreting record is keyed on the basename.
`validate_disclosure.py` matches
`^(measurements|benchmarks|decisions|adr|rulings|improvements|changelog|history)(?:[-_][a-z0-9]+)?\.md$`
against the file name, so `decisions.md` is exempt and `README.md` is not. A rename would have put a
file at 1,185 words under the 1,200-word guide budget. One file per decision would escape the budget
by sharding, which the validator's own source comment calls gaming the metric rather than answering
it, and it would break every `decisions.md#dNN` anchor, such as the one in `AGENTS.md`.

The budget check also narrows to entry files and `docs/agents/` once `docs/agents/README.md` exists,
so nothing under `docs/decisions/` is budgeted whatever it is called. That protection depends on
where the route index sits, so the rule is chosen over it deliberately.

---

## D19 — No compression proxy in this repository

**Chose:** reject `caveman` and `headroom` as in-repo dependencies; cut token cost by capping what
agents write and by pruning unused MCP servers on the workstation.

**Over:** wrapping the agent in a compression proxy.

**Why:** three independent reasons, any one sufficient.
- **Licence and stack.** caveman's engine is BSL-1.1 with Go binaries and a Node installer;
  headroom is a proxy plus a HuggingFace model and a torch tree. Neither enters a
  standard-library-Python public repository whose scripts write nothing.
- **Workload.** caveman's 33.2% is honestly measured, but its own `HONEST-NUMBERS.md` records a
  fixed per-turn overhead and a net loss on terse coding question-and-answer, which is this loop.
  Its paired arm put headroom at 6.7% with a confidence interval crossing zero.
- **Evidence.** headroom's accuracy table is GSM8K and SQuAD at n=100, with no agentic coding
  quality evidence.

**Also found:** the waste was structural, not linguistic. Judge output was uncapped, so verdicts ran
7.4 times the bytes of the cards they answered, and deleting 56 banned diff snapshots halved a
workspace's bytes with no finding lost, because git regenerates a diff from a commit range. A proxy
saving a third of a bill that should not be paid is worse than not paying it.

**Left to the workstation:** the harness prefix every subagent re-sends measures roughly 24,000
tokens of tool schema per call. Pruning unused MCP servers costs no lines and no quality.

**Known-wrong if:** a milestone stalls on a removed tool, or a verdict cap makes a judge drop a
finding rather than cut prose.

---

## D29 — Simplified goal execution (methodology v7): one look per artifact, a mechanical gate, two touchpoints

**Chose:** one `plan.md` per goal; `gate.py` receipts bound to the tree; an eight-row mechanical
`goal.py done` that reads no verdict, round, lock or grant; one adversarial review by the other
vendor (a read-only reviewer: Codex when Claude is the chief, Claude when Codex is) at design, at plan
and at merge, each a single round with no grant, where a blocking finding is closed by a named test
or by removing the work, or resolved in the document before the approval tag; a design page exists
only when a goal touches data, auth or an external interface; two founder touchpoints per milestone, the approval tag and the merge, with an
explicit list of what parks for the founder. One instruction source for both harnesses under a
1,350-word ceiling. The review loop (`review.py`), the driver, the persona generator, the
SessionStart report hooks, the route and GitHub checkers, graph context and the two 3,785-line
guards are removed; one guard of about 150 lines replaces the two after matching their fixtures.

**Over:** v6 as shipped (F-3) with its follow-ups F-4 (review-closure confirmation) and F-5 (graph
context), which are archived under `archive/v6-followups-2026-10-09` and never merged.

**Why:** measured on this repository and six product repositories (2026-10-09, two councils, two
adversarial passes). Founder decisions ran 10–13 per milestone against v6's contract of 2; all 29
rounds past the cap were granted; `install/` carried 5.7 lines of process-policing code per line of
done-check. Real-defect catches by round: this repository's diff reviews 20 at round one, 2 after;
150 sampled product findings 64, 9, 8. Every loop of five or more rounds was on a document and every
best-delivery week had task-sized commits, one round-one review and same-day merges. The guards had
no real catch in seven repositories. Vendor guidance for the current models says the same: short
instructions, done on evidence, one fresh-context reviewer, no verification scaffolding.

**Supersedes:** D7 (personas are hand-written agent files now), the loop half of D8 (judges stay
read-only; there is no round machinery to protect), D11 and D12 (graph and session-start reporting
are removed). D2–D4, D17 and D18 stand.

**Measured by:** a pilot on one product repository, migrated by the founder after S-1 M2, with a
first review after one week and the stop rule applied over four (a blocking escape in two
milestones, merges per week below baseline without external cause, founder decisions above four per
milestone twice, or more than one default in five reversed). Rollback is the tag
`methodology/v6-base` reinstalled.

**Known-wrong if:** the pilot's sampled follow-up reviews find a blocking escape that a second round
would demonstrably have caught, or product-repository merges per week fall below the best measured
periods under the new shape.

## D30 — Methodology v7.1: context, roles and planning documents (S-2)

**Chose:** a bounded document set per goal — `spec.md` (≤400 words, acceptance criteria as
observable behaviour, frozen whole at approval), `design.md` when `touches:` names data, auth,
external, interface or ui (its Interfaces and Data touched sections frozen), `plan.md` with a
`reads:` line per task — citing exhaustive repository documents (`docs/product/prd.md`,
`docs/product/features/*.md`, `docs/architecture/*.md`) by section. Exhaustive documents are
unbounded but addressable: frontmatter `summary` (≤120 words), `read-when`, `covers` and
`last-verified`; a generated index; anchors resolved to line ranges; pointer files for both
harnesses generated from `covers` and never hand-written; stale pages listed mechanically. Roles
declare their model and effort in agent files shipped to both harnesses: builders on the frontier
tier at high effort, scouts on the cheap tier, the reviewer the other vendor's strongest reasoning
model. Cost is recorded per session and never enforced; the caps stay structural. A goal runs in the founder's own console session, which is the chief: no launcher, no loop, no
Stop hook. Acceptance
criteria are traced to task sections by lint; `goal.py packet --approval` renders the approval page.

**Over:** restating product context in every Outcome; agent memory scopes, a graph or wiki; a
model-judged done; a second reviewer; a per-milestone dollar budget; hand-written pointer files;
mid-tier builders with the reviewer as backstop.

**Why:** after S-1 the three measured gaps were thin context delivery (packets with no reading
list), undeclared roles and models, and no planning layer above the Outcome. Vendor guidance
(context engineering: identifiers over pasted text, cheap tiers for reading, specs before
implementation; harness engineering: `AGENTS.md` as a table of contents with the knowledge in
`docs/`, garbage-collected) and the spec-driven tools (constitution, spec, plan, tasks; EARS
criteria) converge on this shape. The v6 lessons wiki and graph had no measured catch, so nothing
heavier is adopted. Founder decisions of 2026-10-09: no dollar budget; pointers generated from the
start; frontier builders; S-2's second milestone runs during the pilot.

**Amends:** D29's stop rule clause "no new mechanism enters `install/` during the pilot" admits
goal S-2; the four reverting conditions stand unchanged. D29 otherwise stands.

**Measured by:** the pilot's first milestones under v7.1: `cause:` tags on closed blocking
findings (whether context is the cause before any heavier mechanism is argued for), founder
decisions per milestone, review catches by stage, and the recorded cost per session.

**Known-wrong if:** `cause: context` stays above half of blocking findings after `reads:` lines
and generated pointers are in use, or the document set raises founder decisions per milestone above
the D29 contract.

## D31 — The skill is model-invocable; the chief is the root session, never a subagent

**Chose:** drop `disable-model-invocation: true` from the skill's frontmatter and ship no Codex
`allow_implicit_invocation: false` sidecar, so a session that finds `docs/goals/*/plan.md` with an
open milestone loads the skill on its own, as the always-loaded instructions have said since v7.
The human gates are the approval tag `goal/<id>/approved`, which the founder places or explicitly
tells the chief to place (the chief never creates it on its own initiative), and the merge. The
chief is the root session only: the skill never runs inside a subagent, and no subagent acts as
chief or spawns further agents.

**Over:** keeping the 2026-08-22 user-invoked gate and making the instructions ask the founder to
type `/execution-methodology <goal id>` every session (drafted as "Fix A" and dropped); a
chief-of-staff persona that orchestrates subagents.

**Why:** the 2026-08-22 rule ("a model may choose how to work; it may not authorise its own
promotion") was contradicted by the instruction to load the skill, so sessions read the skill's
source and followed it anyway: the gate changed the form, not the fact. The approval tag already
decides what may be executed, and the dropped gate had no measured catch, while its keep would cost
one founder touchpoint per session. A subagent chief fails on its own terms: a Claude Code subagent
has no Agent tool, so it cannot dispatch builders or reviewers; in both harnesses the pre-push
guard and the permission prompts answer to the root session; a subagent in the root checkout shares
its index (the staged-work leak behind the builder's `isolation: worktree`), and one in its own
worktree commits off the goal branch; and the v6 `chief.md` profile recorded that a chief layered
under another session "took most of the measured spend without adding judgement".

**Reverses:** the 2026-08-22 user-invoked marking of `execution-methodology` (commit 836f8eb). D29
and D30 stand.
## D32 — Methodology v7.2: each task's gate chosen at planning, builders dispatched by dependency (S-6)

**Chose:** each task names its own `gate:`, chosen at planning to run in 600 s or less alone (the
module's build, the named test, `tests-may-change`, the tests the writes reach), and the tasks it
`needs:`; `goal.py next` lists every ready task. The chief dispatches up to four builders at once,
one per ready task, each in a fresh isolated worktree from its HEAD, applies a diff only to a clean
checkout, runs one task check at a time and removes the worktree after the commit. The full gate
runs every third task commit in the background where it takes 600 s or less, otherwise only at
close. `gate.py` records every run in `checks.jsonl` and ends with a budget line; a task check may
force only its Gradle test tasks (`--rerun`); receipts and baselines still force everything.

**Over:** the plan's single gate after every task (v7.1); one reused worktree per dependency chain
(the founder's first choice); reusing Gradle's up-to-date test results in a task check; rerunning
only the failed tests after a load-caused failure, which was built and then removed: three merge
reviews blocked it, because `gate.py` cannot tell from runner output which tests ran, which never
ran, or why one failed. The founder replaced it with a per-repository test-module map, a later goal.

**Why:** measured 2026-10-09 to 13 on four repositories ([measurements](../product/measurements.md#2026-10-13--s-6-v72)):
the per-task gate was the full suite, 24 hours of chief gate time in four days and 38–39% of the
task cycle on the two slowest; the named test never failed at the chief, and half the reds came
from shared test support only a whole-suite run reaches, which the background and closing full
gates keep. Plans have width (ideal speedup 1.55× across 33 plans), but overlapped gates ran 1.3 to
3.7 times slower, so task checks stay one at a time. A fresh worktree from the goal branch already
carries every committed dependency, so reuse bought only warm caches and cost isolation. Targeted
tests rerun anyway, so test-result reuse gains nothing; `--rerun-tasks` recompiles every module.
The founder set the 600 s budget, the every-third cadence, the slow-repository exception, four
builders and the fresh worktree.

**Reverses:** nothing; D29 to D31 stand.
## D33 — Methodology v7.3: a test-module map picks task gates, composes the full gate and retries a failed module once (S-7)

**Chose:** a repository may commit `docs/goals/modules.json`, a map of its test modules: each with
the paths it owns, the modules it `needs` and one test command, plus the `shared` paths every module
reads, a `replaces` naming the single full-gate command the map stands in for, and a
`count: "none"` module that runs that command with its tests switched off. The chief drafts the map
from the build files at planning; the founder approves it with the plan, and it is protected from
then on. A task without a `gate:` line runs the modules its writes reach, which `goal.py next`
names, through `gate.py check --modules`; `check` and `receipt` run each module as its own process,
in map order. A plan may set `full_gate: modules`: the full gate is then `receipt --modules all`,
done row 7 needs a PASS module receipt for every module on HEAD's tree and no unmapped tracked
file, and lint requires `replaces` and a count-none module. A second `receipt --modules` on the
same tree keeps passed modules, runs unrun ones, retries a failed one once whatever the load, and
refuses a second failure until a fix commit. Every run records `started_at`, `load_before`,
`load_peak` and `cpus` as diagnostics no rule reads; the PR packet lists each retried module with
both runs' readings. `gate.py coverage` compares test counts as an advisory drafting aid. Module
receipts accept Gradle `--rerun`; `--cmd` receipts and baselines keep `--rerun-tasks`.

**Over:** per-test reruns, S-6's removed `--rerun-failed`; a retry gated on load evidence, the
founder's first choice, which the design review found unsound (a crashed run's registry entry
stayed running, entries collided within a second, readers raced writers, clock changes and other
local users faked overlap, pruning lost the evidence, one reading at the start vouched for late
failures); a coverage certificate for row 7, since equal counts prove neither the same checks nor
the same tests; command-keyed module receipts, which two modules or a `--cmd` receipt could share;
reusing a module's PASS across trees; inferring the map from imports or the build graph, one tool
per stack; YAML or TOML, a dependency or Python 3.11 where the installer accepts 3.10; running
modules in parallel, where they load each other.

**Why:** D32 left each task's gate to be sized by hand, and a failed full gate reran whole. A
committed map, reviewable for any stack, picks a task's gate from its writes and lets a failed full
gate rerun only the modules that failed. The founder answered on 2026-10-13: a committed map the
chief drafts and the founder approves; same-tree reuse only; one retry regardless of load, which
replaced the load-gated retry the founder first chose; module receipts accept `--rerun`; the
approved map is protected; it lives at `docs/goals/modules.json`. S-6's R24 had removed the
end-of-run load reading, which mostly measured the run itself; the founder flagged the removal, so
readings return, sampled before and during each run, shown beside a retry for the reviewer to
judge and read by no rule. Under `full_gate: modules` a check the map leaves out would stop running
unflagged, so the count-none module runs the replaced command without its tests, lint requires it,
and the approval page sets the replaced command beside every module for the founder to check. A
pass on retry may hide an intermittent bug, so the packet lists it for review at merge; a composed
full gate pays one process start per module and may be slower than one command.

**Reverses:** nothing; D29 to D32 stand. The "per-repository test-module map, a later goal" that
D32 names is this decision.
## D34 — Post-merge cleanup: the chief records its worktrees and removes what origin/main holds (S-8)

**Chose:** the chief records each worktree it uses for a goal with `goal.py own --goal <id>
<path>`: a builder's once the builder reports it, and a full-gate sample's once created. `own`
accepts only a linked worktree of this repository, neither the main worktree nor the one in use
here, and appends one line to `.runs/<id>/worktrees.jsonl` in the main worktree, so every checkout
reads and writes one record. After a milestone's merge and tag, `goal.py cleanup --goal <id>
[--apply]` fetches `origin/main` alone, with no tags and no prune, and considers only the
unfinished recorded entries. A recorded worktree is removed when its HEAD is in `origin/main` and
it is not in use here, not locked, holds no submodule, no untracked file and no unstaged change,
and its staged diff is empty or reverse-applies to `origin/main`'s tree; its recorded branch is
removed when its tip is in `origin/main` and no worktree has it checked out. Anything else is kept
with its reason printed; the default is a dry run, and `--apply` removes with `git worktree remove
--force` and `git branch -D`. The close runs `gh pr merge <n> --merge` once the founder says to
merge, adding `--delete-branch` only at the goal's last milestone, tags `goal/<id>/<milestone>` at
the PR's head commit, pushes the tag, then runs `goal.py cleanup --goal <id> --apply`.

**Over:** instructions alone, which left 118 worktrees in the pilot; everything provably merged,
repository-wide, the founder's first answer, which would remove a live session's clean worktree;
ownership by commit range, by location or by session locks, none of which proves which session
made a worktree; one combined `diff HEAD`, where an unstaged change can hide staged content;
comparing changed files with `origin/main`, which rejects changes beside later edits; `fetch
--prune`, `git worktree prune` and `origin/HEAD` as the base, which reach outside the goal's scope
or can name another branch; a separate script, which the protected module map would not cover;
`git push --delete` for the remote branch, a push apart from the merge.

**Why:** worktrees and branches piled up after every goal, and nothing removed them safely. The
founder answered on 2026-10-13: a subcommand, not instructions; scope narrowed from everything
merged to the worktrees the chief recorded, so another session's work is never inspected or
changed; ignored files in a recorded worktree are disposable, since a builder or a sample holds no
durable data; `--delete-branch` at the goal's last merge, which also deletes the local branch and
switches the checkout, so the tag names the head commit; cleanup right after the merge and tag. A
forgotten `own` leaves a worktree for hand removal, and worktrees from before S-8 are removed by
hand once.

**Reverses:** nothing; D29 to D33 stand. The close's "the founder merges and tags" is now the
chief's merge on the founder's word, then its tag and cleanup.

## D35 — The pilot and its stop rule have ended (S-9)

**Chose:** no stop rule. A change to `install/` is a goal the founder approves like any other.
`measurements.md` keeps recording numbers, and nothing reverts automatically.

**Over:** keeping the four triggers as watch items; a new stop rule.

**Why:** S-2, S-3 and S-6 to S-8 added mechanism to `install/` under the founder's approval, so
the clause no longer described practice (founder, 2026-10-13).

**Reverses:** D29's stop rule and D30's amendment of it. Both sections stay byte-identical as
rationale, and D29's table status names D35.

## D36 — The README answers seven questions again; the repository rules ship with the skill; docs.py links (S-10)

**Chose:** the skill's `references/repository.md`, shipped with the skill to every harness home,
with no presence check: the README's seven sections and its `covers` comment, the layout, the agent
files and the lifecycle. `docs.py links`, which each repository adds to its gate at its layout
migration. Every `AGENTS.md` with its `CLAUDE.md` twin. `global.md`'s reading rule: before editing
files in a directory, read each `AGENTS.md` between the repository root and it.

**Over:** the council's five README sections, or a one-paragraph rule; the rules only in
`repository-standard.md`; v6's validator and its full naming rules; the link check inside `lint`;
a generated routing table.

**Why:** five audits and a structure council on 2026-10-14 found every README's status stale. The
standard was not installed, so product repositories never read it. Broken links passed product
gates. Six `AGENTS.md` files were never loaded. Product gates and code read files in tool folders.
The founder chose the seven sections, the shipped reference, the naming rule and lessons as a
record (2026-10-14).

**Reverses:** D29's removal of the README contract, as prose; D1's questions return without its
structural gate.

## D37 — Exact model IDs; the cross-vendor review runs through goal.py review

**Chose:** every role names an exact model ID in `roles.md` and its agent file: the builder
`claude-opus-5-5` or `gpt-6.1-sol`, the scout `claude-haiku-5-5` or `gpt-6-luna`, the reviewer
`gpt-6-astra` when Claude is chief and `claude-opus-5-5` when Codex is, at `high`. `goal.py review`
builds the reviewer's call from one table, and `goal.py done` refuses a `review.md` whose reviewer
line names another model.

**Over:** the aliases `opus` and `haiku`; a review call each chief writes by hand from a runbook.

**Why:** on 2026-10-15 a product repository's chief found that every review since 2026-10-10 had
run on Codex's default model at default effort. `codex exec` reads no agent file, the installed
skill named no command, and the only written call, in an uninstalled runbook, left the model as a
placeholder. Both review directions were run live through `goal.py review`; the Codex session
record showed `gpt-6-astra` at `high`, read-only, and the Claude CLI reported `claude-opus-5-5`.

## D38 — The module map may grow, never shrink; builders never route around a guard

**Chose:**
- A map present at approval stays protected unless a task of the approved plan names
  `docs/goals/modules.json` exactly in its writes. Then the goal maintains it, and a task later
  widened to it with a Decisions line may edit it. A covering `protected:` entry still locks it.
- `goal.py done` row 5 compares the map at HEAD with the approved one and names what it takes from
  the checks: a removed module or need, a changed test or count, or a removed path or shared glob
  that leaves a tracked file it matched unmatched. A map HEAD cannot read is named too. Replacing
  globs with a wider one is growth. Judging HEAD against approval, not commit by commit, means no
  sequence of commits can hide a shrink.
- `gate.py` decodes git output with `surrogateescape`, so a tracked file that is not UTF-8 never
  crashes `done`.
- The builder never commits, not even WIP. It never creates, changes or routes around a guard,
  hook or private-identifier list. On a refusal it stops and reports the refusal's text. Its body
  ceiling is 400 words.
- `install.sh` records what it installed and from which source. It names each installed file
  edited in place before replacing it, and warns when the source is not a clean `main`.

**Over:**
- A per-task owner rule. It would have failed one product goal's lint and `done` on ten logged
  widenings until a re-approval.
- A map frozen whole at approval.
- Patching installed copies.

**Why:** on 2026-10-15, sessions in two product repositories patched the installed skill in
place. One installed from an unmerged branch. Another patched two installed scripts directly, with
two different map rules, and a UTF-8 fix with no test. The founder chose the plan-wide rule
(2026-10-16). The founder's own analysis found that it let a map edit silently drop tests, which
the row-5 check closes. Run on that goal's real history, every map edit was growth. A third
product repository's builder wrote a private-name list to pass the guard and made a local WIP
commit. A read-only `gpt-6-astra` review of the change found five bypasses
and robustness gaps, each closed with a test before merge.

## D39 — A re-approval pushes the moved approval tag with a lease

**Chose:** close step 3 pushes `goal/<id>/approved` and `goal/<id>/<milestone>` in one
`git push --atomic`. When a re-approval moved an approval tag an earlier milestone already pushed,
the push adds `--force-with-lease=refs/tags/goal/<id>/approved:<sha>`, `<sha>` being what
`git ls-remote` shows for it: both tags go, or neither, and a remote tag moved since is refused.

**Over:**
- Leaving the remote approval tag at the old commit: `done` judges against the local tag, so the
  published record would name an approval the milestone was not checked against.
- A new tag name per re-approval: every script reads `goal/<id>/approved`.
- A plain `--force`: it overwrites a tag moved by someone else.

**Why:** S-9's merge review parked R1: a plain push of a moved approval tag is rejected, and the
milestone tag can still go out alone. The founder chose the force-with-lease push (2026-10-16). It
was rehearsed in a scratch repository with the guard hooks installed: the plain push was rejected
and pushed nothing, a stale lease was rejected and pushed nothing, and the documented lease pushed
both tags.

Also on 2026-10-16: `docs.py links` no longer reads `\[text](path)` as a link; an inline link
needs an unescaped `[` before its `](`.

## D40 — A full gate that failed only on named tests is completed by rerunning those tests

**Chose:** `gate.py receipt --cmd <full> --rerun-failed <subset> --cause <text> --junit <glob>`. It
completes the FAIL receipt for HEAD's clean tree and `<full>` when that receipt's only reason is
`failures not in baseline` and its JUnit XML named every failure. A `--cmd` receipt stores the JUnit
IDs it executed and carries the last replaced PASS's IDs as its reference; without that, the newest
PASS of the command on another tree with IDs is the reference, and without any it refuses. The
subset's own XML, written after it starts, must show executed and passed, by exact `classname.name`,
each failure and each reference ID the failed run never reached, and the subset must pass the usual
rules. The receipt then turns PASS with the full run's counts and
records the failures, the chief's cause and every attempt under `rerun_failed`; `goal.py packet`
lists it under "Reran failed tests". Three attempts per receipt; a fourth needs the whole command.
A receipt whose PASS a later failing check superseded is never completed this way. Row 7 is unchanged:
it reads the receipt's verdict.

**Over:**
- S-6's `--rerun-failed`, removed after its round-3 merge review (R14–R23): it parsed console output
  and canonicalised test IDs across runners, and it judged the cause from exception classes and load.
  Here IDs come only from JUnit XML and match exactly, and nothing judges the cause: the chief's
  `--cause` is recorded beside both runs' load readings.
- D33's module retry alone: a full gate built from one command, not a module map, reran whole after
  one intermittent browser test.
- Unlimited attempts: rerunning until green.

**Why:** the founder asked on 2026-10-19 that an infrastructure failure's rerun, with every other test
passing in the full run, count as a passing full gate, after an hour-long full gate failed five
browser tests under load that had all passed on the same tree an hour earlier. That failed run also
counted 8 fewer tests than the passing one: a journey stops at its first failure, so rerunning only
the named failures would leave the tests after them unchecked (S-6's R16). The reference IDs make
those tests part of the rerun. Accepted risk: a test the reference never had, added since, that the
failed run also never reached, is invisible.

## D41 — Approval-frozen immutable-test migrations narrowly amend D38

**Chose:** an optional `docs/goals/<id>/test-migrations.json`, declared before approval, binds
one exact literal Python test-file substitution per named module. The closed version-1 schema
hashes unchanged tracked originals, names current successors and permits only `BYTES_ONLY`.
`migrations.py` validates it without another runner or dependency. All other D38 shrinkage rules
remain: commands outside the exact pair, module/count/needs/path/shared loss and accompanying
`replaces` changes fail. Declaration/originals are protected through intermediate commits too.

DONE adds current-tree PASS receipts for the replacement module, each successor alone and the
generated preservation command. `goal.py migration-proofs --goal <id>` emits their exact JSON
commands; preservation requires `--count none`. Test proofs need positive execution, zero
failures/skips and no baseline failures. Missing/stale/contradictory evidence refuses the exception;
full/E2E receipts, other-vendor review and DONE remain mandatory. Both gate modes remove only four
inherited pytest controls, preserving explicit commands and interpreters. The full protocol is
[test-migrations.md](../../install/skills/execution-methodology/references/test-migrations.md).

**Over:** rewriting immutable tests, broad command-edit permission, skips, expanded baselines,
installed-copy patches or calling byte preservation historical replay.

**Why:** an obsolete frozen route can need a named current successor without erasing its source
or silently reducing checks. Preservation proves bytes, never replay or semantic equivalence;
founder/reviewer judgment still assesses behavior. Protection lasts through this goal's close,
without permanent retention or deletion authority. Re-approval retains the local tag's trust model:
old declarations against already-replaced baselines fail; a separately founder-approved baseline
without one inherits no migration proofs. Chiefs/builders cannot re-tag or remove the artifact to
close the original goal. This adds no cryptographic identity or history-rewrite protection and
implies no installation, merge, release or live-provider claim.

## D41 — The gpt-6-astra reviewer runs at medium effort

**Chose:** when Claude is chief, `goal.py review` runs `gpt-6-astra` at `medium`, and done row 8
accepts `reviewer: codex gpt-6-astra at medium`. The Codex agent file and the runbook's command say
the same. A Codex chief's reviewer, `claude-opus-5-5`, stays at `high`.

**Over:** D37's `high` for both reviewers; a per-project override, which the founder declined in
favour of one setting everywhere.

**Why:** the founder asked on 2026-11-01 for the cross-vendor review to run gpt-6-astra at medium.

## D42 — Agentic Factory keeps local development and release authority separate

Agentic Factory names the product. Keep `execution-methodology` as the installed skill ID and
retain its paths, model pins, guard, instruction ceilings, reviews and receipts.

Explicit checkout roots produce a read-only portfolio of committed work. Chiefs prioritize
release blockers and returned changes, using existing worktrees. Participating expensive gates
share one trusted private lock outside repositories. Busy admission defers without evidence changes.

Launch preparation checks the exact candidate, DONE rows, parked work and local documentation.
A first launch needs containment and safe-state recovery without an earlier release. Elevated
risk or data, auth and external changes require isolated rehearsal evidence. Prepared means local
documentary completeness and always reports `authorized` false. Push, merge, deploy and publish
require explicit founder authorization.

Shared-home installation follows source verification and reconciliation of installed edits.
Each project verifies adoption independently. Weekly comparison accepts partial adoption and
unknown timings. Choose one reversible practice and retain evidence when reverting. This source
goal claims no real installation, deployment, live-provider behavior or measured improvement.

## D43 — Pin the current model in each Factory role

On 2026-12-12 we refreshed the model IDs in D37 and retained the review efforts from D41.
Use [the role table](../../install/skills/execution-methodology/references/roles.md) for current
assignments. The Codex builder moves to Sol 6.2 and the reviewer to Astra 6.3. Luna, Opus and
Haiku remain current in their respective families. The chief selects the session model.

Check [Codex models](https://developers.openai.com/codex/models/) and
[Claude models](https://platform.claude.com/docs/en/models/overview) against the available
clients at each refresh. Keep explicit IDs so a change is reviewable and reproducible.
Update the agent files, dispatch, guide, tests and fixtures together. The source gate checks
agreement offline. It cannot detect a future release or prove provider access.

Row 8 requires a single complete merge header for a current reviewer. A substring could
previously match a different CLI or a mention of the intended model. Preserve historical
reviews. If a pending close relies on a superseded pin, report it before requesting a new review.

## D44 — Session-bound checks and local worktree retirement

Keep one shared heavy slot and direct gates. Opt-in workers rotate waiting repositories within
each priority class at job boundaries. Bind one trusted invocation to a clean checkout, tree,
goal, session and job. The operator starts the local stdio tool explicitly. Reconnect to retrieve
accepted results and inspect any interrupted runner before acknowledging it. Keep the required
exact-tree receipts and review.

Use a private rolling report to compare wait and runtime and inspect same-tree matches.
Count recorded token usage across linked worktrees, with unknown measurements visible.
Weekly comparisons can inform one reversible practice while preserving required checks.

Audit selected roots offline. After local integration, preview a single recorded worktree and
apply only with explicit idleness and a fresh verification of ownership, ancestry and contents.
Keep retained paths and branches. The separate post-merge cleanup, installed instruction
ceilings and founder authority continue to apply.

## D45 — A waiting heavy lock, one shared receipt and a stop rule (S-15)

**Chose:**
- **Waiting lock.** A busy `--heavy-lock` prints `gate: waiting for the heavy slot` once, waits,
  then runs and records one `wait` row with `wait_s`, 0 when the slot was free. Exit 3 and
  `gate: DEFERRED` are gone. The holder sets `AGENTIC_FACTORY_HEAVY=1` for its children, and a
  heavy check started inside another exits 2 at once.
- **Two accepted limits.** A command that clears its environment (`env -i`) hides the marker, so a
  heavy check nested that way waits for its own parent until someone interrupts it. The slot
  belongs to the gate process: when that process alone is killed, a waiter starts even if the
  killed gate's command still runs, so two heavy checks may overlap; that costs time and can fail
  a check, but never records a result that did not happen. Never clear the marker inside a check,
  and stop a gate together with its command.
- **One receipt.** When `full_gate` already runs the milestone's e2e with the same assertions and
  the same build, planning gives `e2e` the same command, and one receipt serves both.
- **Stop rule.** The chief parks, with one founder decision (split, re-scope or drop), a task after
  three rounds without its `[Tn]` commit or once its `writes` more than doubles after approval, and
  a goal that waits only on something external. A round is one builder dispatch or chief repair.

This supersedes D44's job queue and session tool: `jobs.py`, `session.py` and `report.py --state`
with its `queued_jobs` field are removed, and `install.sh` removes the two scripts from both
harness homes on upgrade. D44's usage accounting, private report and worktree retirement stand.

**Over:** repairing the queue, which needed a clean committed tree that task gates never have;
waiting as a second option beside DEFERRED; letting the command inherit the lock, or a nested check
share its holder's slot; finding a nested holder by process ancestry; enforcing the stop rule in
`done` or `lint` ([design](../goals/S-15/design.md#rejected-options)).

**Why:** in ten days one product repository spent 58.8 h in full gates and browser suites, most of
it repeated, replaced or failed, and the queue ran one 31 s job
([measurement](../product/measurements.md#2026-12-23--december-gate-time-s-15)). The founder
approved deleting the queue and adding the stop rule on 2026-12-23. No saving is claimed until the next
five closed goals are compared ([weekly improvement](../runbooks/factory.md#weekly-improvement)).

## D46 — A current model and a stated effort for every role (S-15)

**Chose:** [the role table](../../install/skills/execution-methodology/references/roles.md):

| Role | Claude | Codex |
|---|---|---|
| Builder | `claude-opus-5-6` at `medium` | `gpt-6.2-sol` at `high` |
| Reviewer | `claude-opus-5-6` at `high` | `gpt-6.3-astra` at `medium` |
| Scout | `claude-haiku-5-5` at `medium` | `gpt-6-luna` at `high` |
| Chief | `claude-opus-5-6`, session setting | `gpt-6.3-astra`, session setting |

This amends D43's Claude pins, from `claude-opus-5-5` to `claude-opus-5-6`, and gives the scouts
an effort where they had none. The Codex builder and reviewer are unchanged; D41's reviewer effort
stands. A merge review naming `claude-opus-5-5` no longer passes row 8, so a goal in flight whose
review names it needs a new review, as D43 says.

**Over:** Sonnet 5.6 or Sol-class pricing for the Claude builder, half the price of Opus with no
recorded run here showing it holds quality; Fable 5.2 for the reviewer, twice the price with no
recorded miss a stronger reviewer would have caught; accepting both Opus versions in `REVIEWERS`,
which keeps a superseded pin alive ([design](../goals/S-15/design.md#why-these-models)).

**Why:**
- Opus 5.6 replaces 5.5 at the same price. Its vendor says to start at `medium` and retest,
  because a level does not mean the same amount of thinking as on 5.5.
- The Claude builder runs at `medium` because the gate and the merge review stand behind it. In
  December its 27 builds at `high` took a median 41.8 minutes, against 7.7 for 84 Codex builds;
  the tasks differ, so this shows where time goes, not which is better
  ([measurement](../product/measurements.md#2026-12-23--december-roles-s-15)).
- The Claude reviewer stays at `high`: nothing checks the reviewer, and one recorded December run
  is no evidence for lowering it.
- Explicit scout efforts survive a changed default or environment. Haiku's vendor warns that `low`
  skips searches; Luna's says to start at `high`, and a Luna scout took a median 0.6 minutes.

**Return rule:** the next ten Claude builds are compared with December on minutes, output tokens
and rounds per task. If more than two need a second round because the work was wrong or
incomplete, the Claude builder returns to `high`.

## D47 — The merge review before the full gate, and a review of every later change (S-16)

**Chose:**
- **Order.** Task gates, the merge review, its fixes and their fix review come first; then migration
  proofs, `full_gate` and `e2e`; then DONE. A proof or gate that fails after that is fixed,
  fix-reviewed and only then run again. No full-gate sample starts once a milestone's last task is
  committed.
- **Rule.** `goal.py done` compares content, not commits: every path, mode and blob at HEAD against
  the commit the merge review read, with the goal's `plan.md` read without its ticks and its
  Decisions and Parked lines. When they differ, row 8 needs a valid fix review of exactly HEAD's
  content that says PASS. Fixes of the merge review's own findings count as changes, and those
  findings still need their closures. No gate history is read.
- **Fix review.** `goal.py review --stage fix` names the whole difference by path, at any size, and
  keeps the first valid verdict for that content, PASS or BLOCK. An interrupted, refused or damaged
  review counts for nothing and allows another. After two BLOCK verdicts on one merge review the
  chief parks the task with one founder decision: split, re-scope or drop. That is an instruction;
  the command only prints the count.

This amends D29's single round per review for changes made after the merge review. The design, plan
and merge reviews stay one round each.

**Cost:** a fix review for nearly every milestone, about a minute each in the first three measured,
and the merge reviewer no longer sees a full-gate receipt: the recorded task gates and any sample are
its evidence, and the full gate still decides DONE. A goal in flight whose content changed after its
merge review needs one fix review before DONE.

**Accepted limits:** the review files are local and the chief can write them, as with the merge
review before, so the rule stops an unread change from being forgotten or relabelled, not forged. A
change made and fully undone after the merge review is not shown to the reviewer, since it does not
merge.

**Over:** S-14's rule, which asked for the follow-up only after a recorded late failure. It had to
decide from gate history what had failed, and three reviews each found a way for a retry, an upgrade
or a failed write to hide a failure. Also over exempting fixes of the review's own findings, which
rests on a label the chief writes; judging each later commit, which merges, empty commits and plan
edits slipped past; and repeating the whole merge review
([design](../goals/S-16/design.md#rejected-options)).

**Why:** 11 of 14 recent merge reviews blocked, and with the full gate run first each block threw
away a passing one: 10.5 h in ten days in one product repository
([measurement](../product/measurements.md#2026-12-23--review-and-gate-minutes-s-16)). Fixes made after
the review merged without an independent reader. The founder chose on 2026-12-23 that every code
change after the merge review is reviewed. No saving is claimed until the next five closed goals
under this order are compared ([weekly improvement](../runbooks/factory.md#weekly-improvement)).

## D48 — A standing merge authorization, the next approved goal, a small lane and an eight-hour stop (S-18)

**Chose:**
- **Standing authorization.** After DONE the chief pushes the goal branch, opens the PR, merges exactly
  the commit `done` passed and pushes the goal's tags unasked where the root `AGENTS.md` holds the
  founder's line; without it the chief waits for the founder's word.
- **Next goal.** After a goal's last milestone closes, the chief resumes the next goal holding an
  approval tag and an open milestone, lowest id first, on its own branch, or reports and stops when
  there is none.
- **Small changes.** A change only to `README.md` or Markdown under `docs/`, outside `docs/goals/`,
  is no goal, and a goal of at most two tasks with `touches: [none]`, no `design.md` and an approved
  commit adding only its own pages takes the two-line spec and no plan review.
- **Stuck task.** A task without its `[Tn]` commit after 8 active hours is parked with one founder
  decision, checked mid-build too, and a message ending a turn states each open task's rounds and
  active hours. Active hours are builder, gate and repair time as the chief counts them, an estimate
  no command records; a wait for the founder, the heavy lock or another task never counts.
- **One planning review.** The plan is reviewed once, with `design.md` when it exists.
- **Reviewer scope.** A defect only an operator forging, racing or corrupting test fixtures, evidence
  tooling or the chief's local records can trigger is never blocking.
- **Dependencies.** `needs:` is given only where a task reads or writes what an earlier task writes.
- **Proofs.** The close calls the migration proofs only where the goal declares test migrations.

The authorization line is the founder's: only the founder adds it, and only to a private repository.
It covers a goal's close and nothing else; deploy and publish always need explicit founder
authorization, and the chief still places no approval tag unasked. This public repository has no such line.

This amends D29's separate design review and its merge touchpoint, D42's rule that every merge needs
the founder's word at the time, and D47's list of a design review among the stages. The merge review,
the fix review, the full gate and what `goal.py done` checks stay as they are.

**Over:** a `goal.py` check for the authorization line, mechanism for a rule the chief can read; a
lane without merge review for small code goals, since that review has a record of real catches;
letting the line cover documentation-only PRs, which have no DONE to bind it to; batching small
follow-ups by rule, with no boundary for small enough; raising a word ceiling; and building the next
goal during the previous full gate, which stacks goals that each pay a full close
([design](../goals/S-18/design.md#rejected-options)).

**Why:** from 12 to 23 December nothing ran for 104 of 238 h, chiefs stopped 112 times, goals that
changed no code ran 15.3 h of gates, and one task ran 33 h with nothing accepted
([measurement](../product/measurements.md#2026-12-23--idle-time-and-waits-s-18)). Most of the loss was
waiting, not checking, so the waits go and the checks on code stay. No saving is claimed until the
next five closed goals are compared ([weekly improvement](../runbooks/factory.md#weekly-improvement)).
