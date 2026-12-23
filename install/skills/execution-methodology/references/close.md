# Closing

## Findings

`goal.py review --chief <claude|codex> --stage <design|plan|merge|fix>` sends
[prompt](../agents/reviewer.md) and `.runs/<id>/<stage>-review-packet.md` to the other
vendor's CLI, creating `<stage>-review.md` (`review.md` for merge,
`fix-review-<key>.md` for fix) without overwriting. `done` requires one current merge header. Preserve old reviews.

```
reviewer: <cli> <model> at <effort> (read-only), <YYYY-MM-DD>, merge
reviewed: <full sha>
verdict: PASS | BLOCK
## Findings
- [ ] BLOCKING R1 <defect>
  paths: <glob>, <glob>
```

Never reclass blocking findings. Close with a `[Tn][Rn]` fix commit adding/changing its
test; tick it, adding above `paths:`, `- [x] R1 resolved-by <sha> closes <test
path>::<name> cause: <c>`; or remove the work: `- [x] R1 removed-by <sha> cause: <c>`. `<c>` is
`context` (missing from packet), `logic` (wrong build) or `spec` (wrong criteria).
Park non-blocking findings.

## Milestone close

Task gates, merge review, fixes, fix review; then, on a clean tree, declared [proofs](test-migrations.md)
(`goal.py migration-proofs --goal <id>`, preservation `--count none`); `gate.py receipt --goal <id> --name
full_gate --cmd "<full_gate>"` and `--name e2e --cmd "<e2e>"` unless it is the same command: one receipt serves
both; `goal.py done` prints DONE; `goal.py packet`, the PR body.

Any later change beyond ticks, Decisions and Parked needs a PASS from `--stage fix`: optional packet, one verdict per
content. On proof or gate failure: fix, fix review, then the gate again, with fresh receipts. After two BLOCK
verdicts on one merge review, park the task with one founder decision: split, re-scope or drop.

After DONE, the branch push, PR, merge, tag pushes, deploy and publish each need
explicit founder authorization. Then:

1. The PR/milestone head is the commit `done` passed.
2. `gh pr merge <n> --merge`, with `--delete-branch` only
   when the milestone is the goal's last.
3. `git tag goal/<id>/<milestone> <head>`, never the checkout `gh` switched,
   then `git push --atomic origin goal/<id>/approved goal/<id>/<milestone>`. If a re-approval moved
   a pushed approval tag, add
   `--force-with-lease=refs/tags/goal/<id>/approved:<sha>`, `<sha>` from `git ls-remote`;
   both tags go, or neither.
4. `goal.py cleanup --goal <id> --apply` removes only `own`-recorded worktrees and their
   branches, held by `origin/main`.

Archiving/untracking: [repository.md](repository.md#lifecycle).

Release preparation: [factory.md](factory.md); prepared never authorizes release.

Milestones share one branch.

With `full_gate: modules`, run `gate.py receipt --goal <id> --modules all`; `e2e` keeps its receipt. After
failure it keeps passed modules and retries a failed one once on the same tree; a
second failure needs a fix commit.

Record approval failures once with `gate.py baseline`; diagnose new failures; never
rerun until green beyond that retry. Named tests' infrastructure failure:
`receipt --rerun-failed` (D40).
