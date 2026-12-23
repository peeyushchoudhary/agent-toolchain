# Closing

## Findings

`goal.py review` sends [prompt and format](../agents/reviewer.md) and `.runs/<id>/<stage>-review-packet.md` to
the other vendor's CLI, creating `<stage>-review.md` (merge: `review.md`; fix: `fix-review-<key>.md`)
without overwriting. `done` requires one current merge header.

Never reclass blockers. Close with a `[Tn][Rn]` fix commit adding/changing its test; tick it, adding above
`paths:`, `- [x] R1 resolved-by <sha> closes <test path>::<name> cause: <c>`; or, work removed:
`- [x] R1 removed-by <sha> cause: <c>`. `<c>`: `context` (packet gap), `logic` (wrong build), `spec` (wrong criteria). Park
non-blocking ones.

## Milestone close

Task gates, merge review, fixes, fix review; then, on a clean tree, where the goal declares test migrations, their
[proofs](test-migrations.md) (`goal.py migration-proofs --goal <id>`, preservation `--count none`);
`gate.py receipt --goal <id> --name full_gate --cmd "<full_gate>"` and `--name e2e --cmd "<e2e>"` unless it is the same
command: one receipt serves both; `goal.py done` prints DONE; `goal.py packet`, the PR body.

Later changes beyond ticks, Decisions and Parked need a PASS from `--stage fix`: optional packet, one verdict
per content. Never edit a fix review: fix, commit, review again. On proof/gate failure: fix, fix review, then
the gate again. After two BLOCK verdicts on one merge review, park the task with one founder decision: split,
re-scope or drop.

After DONE, deploy and publish need explicit founder authorization. So do branch push, PR, merge and tag
pushes: wait for the founder's word, unless the root `AGENTS.md` holds the founder's line "Standing
authorization: after DONE the chief pushes the goal branch, opens the PR, merges it and pushes the goal's
tags." It covers that close only. Only the founder adds it, and only to a private repository:

1. Open the PR.
2. `gh pr merge <n> --merge --match-head-commit <the commit done passed>`, with `--delete-branch` only
   when the milestone is the goal's last.
3. `git tag goal/<id>/<milestone> <head>`, not `gh`'s checkout;
   `git push --atomic origin goal/<id>/approved goal/<id>/<milestone>`. If a re-approval moved a pushed approval tag, add
   `--force-with-lease=refs/tags/goal/<id>/approved:<sha>`, `<sha>` from `git ls-remote`; both tags, or
   neither.
4. `goal.py cleanup --goal <id> --apply` removes only `own`-recorded worktrees and
   branches `origin/main` holds.

Archiving: [repository.md](repository.md#lifecycle).

Milestones share one branch.

With `full_gate: modules`, run `gate.py receipt --goal <id> --modules all`; `e2e` keeps its receipt. After
failure it keeps passed modules and retries a failed one once on that tree; a
second failure needs a fix commit.

Baseline approval failures once (`gate.py baseline`); diagnose new ones; never
rerun beyond that retry. Named tests' infrastructure failure:
`receipt --rerun-failed`.
