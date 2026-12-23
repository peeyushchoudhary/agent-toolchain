# S-15 design

## Structure

Split from S-14, whose late-fix review rule stayed blocked. These parts passed that goal's reviews and are ported from its
branch without the `fix` stage or the new close order. No component is added.

- **Heavy lock.** `gate.py` waits on the existing POSIX lock instead of returning at once.
- **Queue removal.** `jobs.py`, `session.py` and their tests go. `report.py` keeps the few helpers it imports.
  `install.sh` removes the two installed scripts on upgrade.
- **Instructions.** One receipt for a shared command, and the stop rule.
- **Models.** Pins and efforts change in the agent files, `goal.py`'s `REVIEWERS` and the pages that repeat them.

## Interfaces

- **`--heavy-lock FILE`** keeps its path rules and exit 2 errors. When the lock is busy it prints
  `gate: waiting for the heavy slot` once on stderr, then waits. Exit 3 and `gate: DEFERRED` are removed. Nothing is
  written before admission. The tree and cleanliness are read after it, so evidence describes what ran.
  An interrupted wait leaves no evidence.
- **Nesting is refused.** The holder sets `AGENTIC_FACTORY_HEAVY=1` for its children. Any `--heavy-lock` call that sees it exits 2
  before touching a lock and says to drop the option inside a heavy check. This covers the same lock, another lock, parallel
  children and a descendant that outlives its holder.
- **Two limits, accepted.** A command that clears its environment (`env -i`) hides the marker, so a heavy check nested that way
  waits for its own parent until someone interrupts it. The slot belongs to the gate process: when that process alone is killed, the system
  frees the slot and a waiter starts, even if the killed gate's command still runs. Today's lock frees the slot the same way. Two
  heavy checks may then overlap, which costs time and can fail a check, but never records a result that did not happen. The runbook
  and the factory reference state both: never clear the marker, and stop a gate together with its command.
- **Wait record.** Once admitted, a `--heavy-lock` run of a goal appends one row to `checks.jsonl`: label `wait`, verdict
  `ADMITTED`, the command (null for a module run, which adds its selection), the tree and `wait_s` in seconds, 0 when the slot
  was free. Without the option there is no row.
- **`report.py --goal ID [--days N] [--html]`**: `--state` and the public `queued_jobs` field are removed. `checkout_checks.wait_s`
  reads the wait rows. Checks without one are not counted as zero. Everything else keeps its shape.
- **Upgrade.** `install.sh` names the two retired scripts in one list. A plain install removes them from both homes, with or without
  an install record, and warns by name when the record shows the copy was edited in place. Other files the package does not ship
  are kept and reported as today. A dry run lists the removal.
- **Roles.** The chief stays the founder's session setting; the guide names the current model.

| Role | Claude | Codex |
|---|---|---|
| Builder | `claude-opus-5-5` high → `claude-opus-5-6` medium | `gpt-6.2-sol` high, unchanged |
| Reviewer | `claude-opus-5-5` high → `claude-opus-5-6` high | `gpt-6.3-astra` medium, unchanged |
| Scout | `claude-haiku-5-5` unset → medium | `gpt-6-luna` unset → high |
| Chief | `claude-opus-5-5` → `claude-opus-5-6` | `gpt-6.3-astra`, unchanged |

## Why these models

- **Opus 5.6** replaces 5.5 at the same price. Its vendor says to start at `medium` and retest, because a level does not mean the
  same amount of thinking as on 5.5.
- **Claude builder at `medium`.** The gate and the merge review stand behind it. In December 27 Claude builds at `high` took a median
  42 minutes, against 8 for 84 Codex builds; the tasks differ, so this shows where time goes, not which is better.
- **Claude reviewer stays `high`.** Nothing checks the reviewer, and one recorded December run is no evidence for lowering it.
- **Codex builder and reviewer** are already current. The founder chose `medium` for the reviewer (D41), and it still finds real defects.
- **Scouts** relied on defaults. Explicit values survive a changed default or environment. Haiku's vendor warns that `low` skips
  searches; Luna's says to start at `high`. A Luna scout took a median 0.6 minutes, so the extra effort costs little.

The next ten Claude builds are compared with December on minutes, tokens and rounds per task. If more than two need a second
round because the work was wrong or incomplete, the builder returns to `high`.

## Data touched

`checks.jsonl` gains one row kind; old rows stay readable. An existing `jobs.json` and `heavy.lock` stay where they are; the lock
file is still used and never truncated or unlinked. The next install removes the two scripts from both harness copies.
Rollback is reinstalling the previous source, which restores the packaged scripts and not any local edit to an installed copy; the
installer's warning names an edited copy it removed. The older scripts ignore wait rows.

A goal in flight whose merge review names `claude-opus-5-5` needs a new review after the upgrade, as D43 already says. Codex
reviews are unaffected.

## Smallest change

The single-receipt behaviour exists (`SharedReceiptTest`) and needs one sentence in `planning.md`. The code makes one lock call
block and refuses nesting, writes and reports one new row kind, removes the queue's readers, gives the installer one list of
retired scripts to remove, and edits one constant.

## Rejected options

- **Let the command inherit the lock**, so it outlives a killed gate. Any helper the command leaves running, such as a build daemon or
  device server, would then hold the slot for good and every waiter would hang.
- **Find a nested holder by process ancestry.** More machinery for a rare call that a stated rule covers.
- **Repair the queue.** It needs a clean committed tree, while task gates run before the commit, and one tool process per command.
- **Make waiting a second option beside DEFERRED.** Two behaviours, and sessions would keep their polling loops.
- **Let a nested heavy check share the holder's slot.** Parallel, stale and mixed-lock cases can overlap or deadlock.
- **Guarantee order between waiters.** That needs the ledger this goal removes; the operating system picks the next waiter.
- **Drop any file the install record lists and the package lacks.** It fails when the record is missing, which the installer permits.
- **Enforce the stop rule in `done` or `lint`.** Rounds are not recorded, and the founder prefers instructions.
- **Sonnet 5.6 or Sol-class pricing for the Claude builder.** Half the price of Opus, but no recorded run here shows it holds quality.
- **Fable 5.2 for the reviewer.** Twice the price, with no recorded miss that a stronger reviewer would have caught.
- **Accept both Opus versions in `REVIEWERS`.** It keeps a superseded pin alive for reviews nobody recorded in December.
