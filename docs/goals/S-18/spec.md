# S-18 spec: less waiting, and process sized to the change

**Users and problem.** One founder runs several projects on one laptop. Measured 12–23 December: nothing ran in any repository for
44% of the hours; chiefs stopped 112 times to wait for the founder, 37 of them after a finished goal and 10 for a merge; six goals
that changed no code ran 15 hours of gates; one task ran 33 hours with nothing accepted; most review fixes concerned tests and local
records, not the product.

**What changes for the user.** A finished goal merges where the founder has said so once, and the chief carries on with the next
approved goal. Small changes pay a smaller process. A stuck task parks within a working day.

**Acceptance criteria.**

- AC1 WHEN `goal.py done` prints DONE in a repository whose root `AGENTS.md` holds the founder's standing authorization line THE
  SYSTEM SHALL direct the chief to push, open the PR, merge and push the goal's tags without asking; without the line, to ask as
  today. Deploy, publish and visibility SHALL always need the founder.
- AC2 WHEN a goal closes THE SYSTEM SHALL direct the chief to start the next goal holding an approval tag and an open milestone, and
  to stop when there is none. The chief SHALL never place an approval tag unasked.
- AC3 WHEN a change touches only `README.md` or Markdown under `docs/` outside `docs/goals/` THE SYSTEM SHALL need no goal. WHEN a
  goal has at most two tasks and `touches: [none]` THE SYSTEM SHALL need the two-line spec and no plan review; its merge review,
  full gate and `goal.py done` SHALL stay.
- AC4 WHEN a task has gone 8 hours from its first dispatch without its `[Tn]` commit THE SYSTEM SHALL direct the chief to park it,
  and every message ending a turn SHALL state each open task's rounds and hours.
- AC5 WHEN `design.md` exists THE SYSTEM SHALL review it with the plan, in one review.
- AC6 WHEN a defect needs the operator to forge, race or corrupt test fixtures, evidence tooling or the chief's local records THE
  reviewer SHALL report it as non-blocking.
- AC7 THE planning rules SHALL give `needs:` only where a task reads or writes what an earlier task writes.
- AC8 THE close SHALL call the migration proofs only when the plan declares test migrations.

**Non-goals.** No change to any script, the heavy lock, the gate order, the fix review rule, reviewer models or what `done` checks.
No authorization line added to any repository. No installation. Tasks dispatched before installation keep the old stop rule.

**Constraints.** Instructions only. Every word ceiling stays. Nothing here names a project.
