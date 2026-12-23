# S-16 spec: review first, and review every later change

**Users and problem.** One founder runs several projects on one laptop. The full gate runs before the merge review, so
each blocking review throws away a passing gate: 10.5 h in ten days in one project. Fixes made after that review, for
its own findings or for a gate failure, merge without an independent reader. 11 of 14 recent merge reviews blocked.

**What changes for the user.** The review comes first and the full gate runs once, on reviewed code. Any code change after the
merge review gets a short independent follow-up review before the goal can be done.

**Acceptance criteria.**

- AC1 WHEN a milestone's tasks are committed THE SYSTEM SHALL direct the chief to the merge review, its fixes and their
  follow-up review first, then migration proofs, `full_gate` and `e2e`.
- AC2 WHEN the committed content differs from what the merge review read, in more than the plan's ticks, Decisions or Parked lines, THE SYSTEM
  SHALL refuse DONE until an independent follow-up review has passed exactly that content, whatever the commits are called and
  whatever any gate recorded.
- AC3 WHEN a follow-up review is interrupted, fails or leaves a damaged file THE SYSTEM SHALL allow another on the same content. WHEN a valid
  verdict exists for that content THE SYSTEM SHALL keep it and refuse a second.
- AC4 WHEN a follow-up review runs THE SYSTEM SHALL give the reviewer the whole difference from the merge-reviewed commit, at any size.
- AC5 WHEN two follow-up reviews of one merge review block THE SYSTEM SHALL direct the chief to park with one founder decision.

**Non-goals.** No rule that reads gate history. No change to the design and plan reviews, how merge findings are closed, receipts,
migration proofs, reviewer models or the founder's authority. No protection against a chief who forges local review files.
No change to product repositories. No installation.

**Constraints.** Python standard library. Existing word ceilings stay. Nothing here names a project.
