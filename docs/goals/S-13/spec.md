# S-13 spec: independent project queues and session results

**Users and problem.** One founder runs several approved goals on a laptop. Long checks can
reacquire a shared lock while another project waits. Leads spend turns polling, repeat reviews
of similar commands and lose attribution across worktrees. Gate runtime alone hides waiting.

**What changes for the user.** A project session submits a heavy check once, continues working
and retrieves its durable result through a local tool. Focused checks stay independent. A private
report separates waiting, repeated work and usage, including cached input and approval responses.

**Acceptance criteria.**

- AC1 WHEN projects queue heavy checks THE SYSTEM SHALL serialize with the existing lock,
  rotate waiting projects fairly at job boundaries and prefer release work over samples.
  Ordinary checks and direct nonblocking lock behavior remain available.
- AC2 WHEN a session queues work THE SYSTEM SHALL bind the job to its repository, worktree,
  goal, session, tree and invocation. Suppress duplicate launches, preserve pending and
  terminal states, reject stale evidence and expose abnormal stops without automatic replay.
- AC3 WHEN a client connects over local stdio THE SYSTEM SHALL support submission of an
  explicitly bound job, status and bounded result waiting. A reconnect sees the same result.
  No client-supplied shell command or raw log crosses that interface.
- AC4 WHEN measuring a project THE SYSTEM SHALL attribute usage across its linked worktrees,
  distinguish cached input, output and automatic review, deduplicate responses, preserve
  legacy counters and report missing data honestly.
- AC5 WHEN comparing runs THE SYSTEM SHALL report measured waits separately from runtime,
  flag possible duplicate checks for inspection and retain every required receipt.
- AC6 WHEN installed in disposable harness homes THE SYSTEM SHALL exercise both copies with
  real local processes. Ship operating instructions, failure recovery and weekly comparison.

- AC7 WHEN reviewing checkout buildup THE SYSTEM SHALL inventory linked worktrees across
  selected projects and preview retiring a single recorded idle worktree after local integration.
  Only explicit application can retire it. Keep unrelated work, ignored files and branches.

**Non-goals.** No persistent service, account access, live client configuration, automatic
session restart, project migration, production action, additional resource slot or billing estimate.

**Constraints.** Existing local tools and Python standard library. Keep per-project decisions,
worktrees, approvals, review and exact-tree checks. Local private data stays outside Git.
