# S-18 design

## Structure

No component is added. Eight instruction changes land in the files that already hold each rule, one sentence of `goal.py resume`'s
message changes, and D48 records them. `goal.py` already allows the rest: `lint` accepts the two-line spec, `done` reads no design or
plan review file, and `migration-proofs` prints a version-1 object with an empty `migrations` list when the goal declares none.

## Interfaces

Each is the wording to ship; a builder may tighten other sentences of the same file to stay inside its ceiling, keeping their meaning
and every phrase a test asserts.

1. **Standing authorization (AC1).** It covers the close of a goal that printed DONE and nothing else.
   - `references/close.md`, replacing the sentence that starts `After DONE, branch push`: `After DONE, deploy and publish need explicit
     founder authorization. So do branch push, PR, merge and tag pushes: wait for the founder's word, unless the root AGENTS.md holds the
     founder's line "Standing authorization: after DONE the chief pushes the goal branch, opens the PR, merges it and pushes the goal's
     tags." It covers that close only. Only the founder adds it, and only to a private repository:`
   - Close step 2 becomes `gh pr merge <n> --merge --match-head-commit <the commit done passed>`, keeping its `--delete-branch` clause.
   - `SKILL.md` Authority, Park list: `merge, deploy, publish, visibility, any push` becomes `deploy, publish, visibility; merge and any
     push the founder's word or a goal's standing authorization does not cover`.
   - `SKILL.md` Resuming keeps `Pushes require explicit founder authorization` and adds `(a goal's close may have a standing one:
     close.md)`.
   - `goal.py`, `cmd_resume`: `Stop when goal.py done prints DONE.` becomes `When goal.py done prints DONE, close by references/close.md.`
     (code span kept). `docs/runbooks/codex.md` says the same.
2. **Next goal (AC2).** `SKILL.md` Resuming, after the sentence on `goal.py resume`: `After a goal's last milestone closes, resume the
   next goal holding an approval tag and an open milestone, lowest id first, on its own branch; with none, report and stop.`
3. **Small changes (AC3).** `references/planning.md`, a paragraph before `## Chief's planning rules`: `**Small changes.** A change only
   to README.md or Markdown under docs/, outside docs/goals/, is no goal: docs.py lint, docs.py links, the guard, and a PR on the founder's
   word. A goal of at most two tasks with touches: [none], no design.md and an approved commit adding only its own pages takes the
   two-line spec and no plan review.` (code spans as in the file's style).
4. **Stuck task (AC4).** `SKILL.md` loop step 5: after `(one builder dispatch or chief repair each)` add `, 8 active hours
   without it (waits excluded), checked mid-build too,`. Active means builder, gate and repair time. The step ends with: `A message ending a turn states
   each open task's rounds and active hours.` Active hours are the chief's own count from builder returns and `gate.py check`
   durations; no command records them, so the figure is an estimate. Time waiting for the founder, the heavy lock or another task
   does not count. A founder's word to continue a parked task is the founder decision the step asks for.
5. **One planning review (AC5).** `SKILL.md` Review: the `design` bullet goes; the `plan` bullet becomes `**plan**, with design.md when
   it exists (references/design.md), before the approval tag; resolve findings there; none for a small goal (references/planning.md)`.
   `planning.md` step 7: `The other vendor reviews the plan, with the design, once; resolve findings there.` `references/design.md`,
   Design review: the reviewer reads `design.md`, `spec.md` and `plan.md` at the plan stage, once, and answers the same questions. A
   small goal has no `design.md`, so the two rules never meet. The `design` stage of `goal.py review` stays in the script, unused.
6. **Reviewer scope (AC6).** `agents/reviewer.md` and `reviewer.toml`, in the MUST line that defines the classes, after the BLOCKING
   list: `Never BLOCKING: a defect only an operator forging, racing or corrupting test fixtures, evidence tooling or the chief's local
   records can trigger.` Both files' first paragraph says `a plan with its design` where it lists subjects.
7. **`needs:` (AC7).** `planning.md` MUST: `Give needs: only where a task reads or writes what an earlier task writes.` Step 5 drops
   `needs: and` from `each with needs: and a gate:`.
8. **Proofs (AC8).** `references/close.md`: `declared [proofs](test-migrations.md)` becomes `where the goal declares test migrations,
   their [proofs](test-migrations.md)`.

## Data touched

None. No file format, receipt, review file or tag changes.

## Smallest change

Wording in six shipped files, one sentence of one message, one decision and the pages that restate the rules. The authorization is one
line the founder writes in a repository, read by the chief; nothing checks it by program, as nothing checks the founder's spoken word
today. The merge is bound to the commit `done` passed by `gh`'s own option.

## Rejected options

- A `goal.py` check for the authorization line: mechanism for a rule the chief can read.
- A lane with no merge review for small code goals: merge review is the safeguard with a record of real catches.
- Letting the standing authorization cover documentation-only PRs: they have no DONE to bind it to.
- Batching small follow-ups into the next goal by rule: no boundary says what is small enough.
- Counting clock hours from a task's first dispatch, as first approved by mistake: a task started in the evening or queued behind
  another project's gate would park with little work done. The founder chose active hours; the measured ceiling was 6.2.
- Raising a word ceiling: instruction load is not what the measurements show as waste.
- Building the next goal during the previous full gate: it stacks goals, and stacked goals each paid a full close.
- Starting the next goal from the updated main: an approved goal lives on the branch its approval tag is on.
