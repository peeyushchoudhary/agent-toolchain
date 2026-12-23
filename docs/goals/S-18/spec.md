# S-18 spec: less waiting, and process sized to the change

**Users and problem.** One founder, several projects. Measured 12–23 December: nothing ran for 44% of the hours; chiefs
stopped 112 times to wait for the founder; six goals that changed no code ran 15 hours of gates; one task ran 33 hours with nothing
accepted.

**What changes for the user.** A finished goal merges where the founder said so once, and the chief carries on. Small changes
pay less process.

**Acceptance criteria.**

- AC1 WHEN `goal.py done` prints DONE in a repository whose root `AGENTS.md` holds the founder's standing authorization line THE
  SYSTEM SHALL direct the chief to push, open the PR, merge that exact commit and push the goal's tags unasked; without the line, to wait for the founder's word. Deploy and publish SHALL always need the founder.
- AC2 WHEN a goal's last milestone closes THE SYSTEM SHALL direct the chief to start the next goal holding an approval tag and an open milestone, or
  to stop when there is none, never placing an approval tag unasked.
- AC3 WHEN a change touches only `README.md` or Markdown under `docs/` outside `docs/goals/` THE SYSTEM SHALL need no goal. WHEN a
  goal has at most two tasks, `touches: [none]`, no `design.md` and an approved commit adding only its own pages THE SYSTEM SHALL need
  the two-line spec and no plan review; merge review, full gate and `goal.py done` stay.
- AC4 WHEN a task has had 8 active hours (builder, gate, repair time; never waits) without its `[Tn]` commit THE SYSTEM SHALL direct
  the chief to park it, mid-build too, and every message ending a turn SHALL state each open task's rounds and active hours.
- AC5 WHEN `design.md` exists THE SYSTEM SHALL review it with the plan, in one review.
- AC6 WHEN a defect needs the operator to forge, race or corrupt test fixtures, evidence tooling or the chief's local records THE
  reviewer SHALL report it as non-blocking.
- AC7 THE planning rules SHALL give `needs:` only where a task reads or writes what an earlier task writes.
- AC8 THE close SHALL call the migration proofs only when the goal declares test migrations.

**Non-goals.** No change to the lock, the gate order, the fix review rule or what `done` checks. No authorization line
added to any repository. No installation.

**Constraints.** Instructions only. Every word ceiling stays.
