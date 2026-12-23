# S-17 spec: two parked findings

**Users and problem.** Chiefs and the founder comparing goals after S-16. Two non-blocking review findings are still parked:

- The weekly comparison counts a passing `full_gate` as replaced when its tree is not the one DONE passed on. A goal with several
  milestones passes DONE on one tree per milestone, so each earlier milestone's accepted gate is counted as waste (S-16, second fix
  review, R1).
- The test of D35 checks its heading, its Reverses line and two table rows, but not what it chose: that a change to `install/` is a
  goal the founder approves like any other (S-9 merge review, R2).

**What changes for the user.** The count compares each gate with every tree a milestone of the goal closed on. A changed D35
choice fails a test.

**Acceptance criteria.**

- AC1 THE factory runbook SHALL count a passing `full_gate` at close as replaced only when its tree is none of the trees the goal's
  milestones closed on, and SHALL say where those trees are found.
- AC2 WHEN D35's Chose paragraph no longer says that a change to `install/` is a goal the founder approves like any other, THE
  records test SHALL fail.

**Non-goals.** No change to what `checks.jsonl` records, to any script, or to the decisions record. No recovery policy for a moved
approval tag: the close reference already gives one. No installation.

**Constraints.** Existing word ceilings stay. Nothing here names a project.
