# S-15 spec: a waiting lock, no queue, one shared receipt and current models

**Users and problem.** One founder runs several projects on one laptop. Sessions poll a busy lock, and the
S-13 queue meant to help has run one 31 s job. Some milestones run the same end-to-end suite twice at close. One task took 25 h
with nothing accepted. The Claude builder and reviewer are pinned to a superseded model, and the scouts to no effort.

**What changes for the user.** A busy check waits its turn and then runs. A suite the full gate already covers
runs once. Work that is not converging stops and asks for one decision. Every role runs a current model at a stated effort.

**Acceptance criteria.**

- AC1 WHEN the heavy lock is busy THE SYSTEM SHALL wait, run the check once admitted and record the wait. A heavy
  check started inside another, with the environment it was given, SHALL be refused at once. The design names two limits.
- AC2 WHEN the goal is installed or upgraded THE SYSTEM SHALL leave no job queue or session tool. The weekly
  report still covers checks, waits, repeats and usage.
- AC3 WHEN the full gate already runs the milestone's e2e with the same assertions and build THE SYSTEM SHALL
  direct planning to give both the same command, so one receipt serves both.
- AC4 WHEN a task has three builder rounds without a commit, or its `writes` more than doubles after approval, or
  a goal waits only on something external THE SYSTEM SHALL direct the chief to park it with one founder decision.
- AC5 WHEN a chief dispatches a builder, reviewer or scout in either harness THE SYSTEM SHALL use the exact model and
  effort in the design's table, and tests SHALL fail when the guide, agent files, review command or runbook disagree.

**Non-goals.** The order of review and full gate, and any rule about fixes after a late gate failure: both are S-16.
No second heavy slot, queue order guarantee, change to product repositories, personal harness settings or worktree
retirement. No installation.

**Constraints.** Python standard library. Existing word ceilings stay. Local queue state is left on disk.
Nothing here names a project.
