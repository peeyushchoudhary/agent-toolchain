# S-18 design

## Structure

No component is added and no script changes. Eight instruction changes land in the files that already hold each rule, and D48
records them. `goal.py` already allows everything here: `lint` accepts the two-line spec, `done` reads no design or plan review file, and
`migration-proofs` prints an empty list without a declaration.

## Interfaces

Each is the wording to ship; a builder may tighten other sentences of the same file to stay inside its ceiling, keeping their meaning
and every phrase a test asserts.

1. **Standing authorization (AC1).** `references/close.md`, replacing the sentence that starts `After DONE, branch push`:
   `After DONE, deploy and publish need explicit founder authorization. So do branch push, PR, merge and tag pushes, unless the
   root AGENTS.md holds the founder's line "Standing authorization: after DONE the chief pushes the goal branch, opens the PR, merges it
   and pushes the goal's tags." Only the founder adds it, and only to a private repository:` The numbered steps follow unchanged.
   `SKILL.md` Authority, Park list: `merge, deploy, publish, visibility, any push` becomes `deploy, publish, visibility; merge and any
   push lacking the founder's word or standing authorization`. `SKILL.md` Resuming keeps `Pushes require explicit founder
   authorization` and adds `, which a standing authorization (close.md) gives,`.
2. **Next goal (AC2).** `SKILL.md` Resuming, after the sentence on `goal.py resume`: `After a close, start the next goal holding an
   approval tag and an open milestone, lowest id first, from the updated main; with none, report and stop.`
3. **Small changes (AC3).** `references/planning.md`, a paragraph before `## Chief's planning rules`: `**Small changes.** A change only
   to README.md or Markdown under docs/, outside docs/goals/, is no goal: docs.py lint, docs.py links, the guard, a PR. A goal of at
   most two tasks with touches: [none] takes the two-line spec and no plan review. A smaller follow-up joins the next goal.`
   (code spans as in the file's style).
4. **Stuck task (AC4).** `SKILL.md` loop step 5: after `(one builder dispatch or chief repair each)` add `, 8 hours after its
   first dispatch without it,`. The step ends with: `A message ending a turn states each open task's rounds and hours.`
5. **One planning review (AC5).** `SKILL.md` Review: the `design` bullet goes; the `plan` bullet becomes `**plan**, with design.md when
   it exists (references/design.md), before the approval tag; resolve findings there; none for a small goal`. `planning.md` step 7:
   `The other vendor reviews the plan, with the design, once; resolve findings there.` `references/design.md`, Design review: the
   reviewer reads `design.md`, `spec.md` and `plan.md` at the plan stage, once, and answers the same questions. The `design` stage of
   `goal.py review` stays in the script, unused by the rules.
6. **Reviewer scope (AC6).** `agents/reviewer.md` and `reviewer.toml`, AVOID: `Calling BLOCKING a defect that needs the operator to
   forge, race or corrupt test fixtures, evidence tooling or the chief's local records.` Both files' first paragraph says `a plan with
   its design` where it lists subjects.
7. **`needs:` (AC7).** `planning.md` MUST: `Give needs: only where a task reads or writes what an earlier task writes.`
8. **Proofs (AC8).** `references/close.md`: `declared [proofs](test-migrations.md)` becomes `where the plan declares test migrations,
   their [proofs](test-migrations.md)`.

## Data touched

None. No file format, receipt, review file or tag changes.

## Smallest change

Wording in six shipped files, one decision and the pages that restate the rules. The authorization is one line the founder writes in a
repository, read by the chief; nothing checks it by program, as nothing checks the founder's spoken word today.

## Rejected options

- A `goal.py` check for the authorization line: mechanism for a rule the chief can read.
- A lane with no merge review for small code goals: merge review is the safeguard with a record of real catches.
- Raising a word ceiling: instruction load is not what the measurements show as waste.
- Building the next goal during the previous full gate: it stacks goals, and stacked goals each paid a full close.
- A new reference page for these rules: a rule read only on demand is not followed at the moment it applies.
