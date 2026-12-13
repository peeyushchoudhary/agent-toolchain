# S-13 design — checks owned by the project session

## Structure

One chief and integration queue per repository. Heavy jobs opt into a finite local worker.
Each job competes through a short scheduling lock and the existing stable POSIX heavy.lock.
Only a selected worker tries the heavy lock. Never hold the scheduling lock while waiting or
testing. Pick the least recently admitted waiting repository within the highest waiting class,
breaking ties by enqueue order, FIFO inside a project and class. Release outranks normal, then
sample. No preemption or fairness guarantee against legacy callers or higher priorities.

Keep one worker lease per request until final state. A dead worker loses its lease. Report an
interruption, discard its eligibility and never replay it. Check for surviving children before
starting replacement work. Stopped live workers may need operator intervention.
The worker holds the heavy lock and invokes the existing gate in process. Require exclusive
use of the selected clean checkout during a job. At admission, capture its tree and tracked
file identities (lstat device, inode, size, mode and ctime_ns). Check them again inside
gate evaluation before recording success. Missing or changed files, dirtiness or tree drift
must fail that evaluation and report stale, including an edit followed by restoration.
This detects ordinary concurrent edits, without claiming isolation against hostile writers,
changes to ignored inputs or unobservable metadata changes.
An unexpected stop during a gate must prevent queued successors from starting until an operator
has checked descendants and explicitly acknowledged the interruption. Direct gate callers
still follow the current abnormal-exit runbook.

## Interfaces

- `jobs.py run --state DIR --goal ID --session ID --job ID --tree TREE --kind check|full_gate|e2e
  --cmd CMD [--priority normal|release|sample] [--work KEY]`. Clean trusted checkout, explicit
  trusted command, full Git tree ID. The private DIR is absolute and outside Git. The CLI
  blocks once. Check maps to gate check, the other kinds to named receipts. Keep existing direct
  commands for modules, baselines, focused edits, recovery and custom options. Use DIR/heavy.lock
  for compatibility. Validate bounded identifiers. Reject conflicting reuse of a job ID.
- `jobs.py status --state DIR --goal ID --session ID --job ID [--wait SECONDS]` scopes reads
  to this checkout. Wait 0–60 seconds, default 0. Emit compact JSON including job, tree, kind,
  state, current, wait_s and run_s. Times can be null. Missing is distinct from terminal.
  States queued, running, passed, failed, stale, interrupted. Inspect stale history separately
  from a current pass. Run exits 0 only for current success, 1 gate failure, 2 invalid or unsafe.
  Status exits 0 for known state and 2 for errors. Provide explicit local recovery for the
  interrupted running job after operator inspection. Use
  `jobs.py acknowledge --state DIR --goal ID --session ID --job ID` from any remaining
  checkout of the same repository. Resolve by common Git directory plus goal, session and
  job, requiring a unique interrupted running match. Never acknowledge active workers.
  A stopped waiter alone needs no acknowledgement.
- `session.py` takes the same binding as run, without the verb. MCP stdio JSON-RPC 2.0,
  protocol 2025-11-25, initialize, initialized, ping, tools/list and tools/call.
  `factory_submit` starts only that pinned invocation asynchronously. `factory_status` reads it.
  `factory_wait` takes integer seconds from 0 to 60. Return the compact result as text JSON,
  allowing retrieval after reconnect. No other tool inputs. Ignore notifications without replies.
  Process launch is explicit authority for this one command. Use a fresh job ID per intended
  attempt. No execution from ledger contents. No automatic wake of an arbitrary desktop chat.
- `goal.py cost --json [--since REF]` returns per-harness input, cached input, output, gross,
  uncached input plus output, transcript counts and identifiable automatic review usage.
  Null means unavailable. Keep existing human output and packet shape. Attribute repository
  usage across registered worktrees, windowed from the ref commit (default approval).
  Resolve Codex response IDs once across files. Reconcile positive cumulative growth with
  the response usage already seen in the corresponding interval. Count only residual growth
  for legacy turns before, between or after response records. Honor usage before the window
  as the initial counter baseline. Never add a duplicate response or its matching growth. Retain Claude message-ID deduplication.
  Export usage.summary(root, start) for a Path and timezone-aware datetime, returning the
  same two-harness dictionary as cost --json.
- `report.py --state DIR --goal ID [--days N] [--html]` returns project and goal scoped JSON
  or offline HTML, default seven days. Read job records for linked worktrees and local check
  history. Include repository-wide usage.summary over the same window, labelled separately
  from goal-scoped jobs. Separate queued wait, runtime, incomplete jobs, failures, unknowns, medians and p95.
  Flag repeated completed checks on the same tree by command digest or operator-supplied work
  key for shared nested tests. Show each source separately without summing duplicate evidence.
  A match suggests inspection only. Never suppress evidence or treat waiting as time saved.

- `workspaces.py audit ROOT [ROOT ...]` emits JSON in input order, with slot and counts
  of live linked, missing/prunable, recorded and unrecorded, dirty, ignored, locked and nested
  worktrees. Distinguish unavailable inputs and Git errors. No paths or branch names in JSON.
  This is an offline inventory, independent of origin and registration age.
- `workspaces.py retire --goal ID --head SHA [--apply --idle] PATH` previews one local
  builder or sample from the integrating checkout. SHA is the full expected worktree commit.
  Applying requires an explicit operator attestation that no session, job or child is using
  that checkout. Require one outstanding ownership record matching path, HEAD and branch.
  Verify ancestry against the integrating HEAD and repeat all checks on apply. Preserve
  main/current, locked, nested, dirty, untracked, ignored, submodule, replaced and unowned
  checkouts. For a staged-only builder allow removal only with proof that each changed index
  entry including deletions matches integrating HEAD exactly. Refuse hidden index flags,
  conflicts, symlinks at the target and ambiguous or failed checks. Allow a missing prunable
  registration only for a recorded, integrated HEAD with a proven unchanged administrative
  index. Use targeted Git removal, no blanket prune or branch deletion. Append removal only
  after success. Exit 0 on eligible preview or success, 1 for a retained target or unavailable
  audit input, 2 on invalid usage or execution failure. Retain existing post-merge cleanup.
  Assume trusted exclusive local operation for retirement. Never infer idleness from age.

## Data touched

Store private metadata outside checkouts in a user-owned mode 0700 state directory. Reject
unsafe paths, symlinks and malformed state. Use atomic updates. Partition identity by digest
of common Git directory, checkout, goal, session and job. Bind tree, invocation digest,
priority and optional work key. Record admission order and timestamps separately. No commands,
transcript bodies, secrets or personal paths in new records or output. Gate logs and receipts
remain in the existing private runs directory. Reads use validated identifiers. The session
label is a routing key inside the trusted local user boundary, never authentication. No migration.
Drain workers and retain records when reverting to direct gates. No change to either live home.

## Smallest change

Use the standard library, current worktrees and existing gate implementation. Keep one heavy
slot until resource measurements support changing it. Add an optional stdio adapter and local
reports. Preserve installation, explicit approval and external-action boundaries.

## Rejected options

Separate locks cannot coordinate resource pressure. A permanent supervisor adds an adoption
and shutdown dependency. Shell parsing cannot establish equivalent tests. Replaying a receipt
from another tree would invalidate verification. A chat restart loop would change authority.
