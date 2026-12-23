# Closing findings and the milestone

## Findings

`goal.py review --chief <claude|codex> --stage <design|plan|merge>` sends
[reviewer prompt](../agents/reviewer.md) and `.runs/<id>/<stage>-review-packet.md` to the other
vendor's CLI ([roles.md](roles.md)). It creates `<stage>-review.md` (`review.md` for merge)
without overwriting. `done` requires one current merge header. Preserve old reviews unchanged.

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
`context` (missing from the packet), `logic` (wrong build) or `spec` (wrong criteria).
Park non-blocking findings.

## Milestone close

On a clean tree, retrieve `goal.py migration-proofs --goal <id>`; run declared [proofs](test-migrations.md),
preservation with `--count none`.

Clean tree → `gate.py receipt --goal <id> --name full_gate --cmd "<full_gate>"` and `--name e2e
--cmd "<e2e>"` unless it is the same command: one receipt serves both → merge review (fix commits need fresh receipts) → `goal.py done` prints DONE →
`goal.py packet` writes the PR body. After review passes and DONE, explicit founder authorization permits the branch push and PR.
Merge, tag pushes, deploy and publish also need that authorization. Then:

1. The PR/milestone head is the commit `done` passed.
2. Once the founder says to merge, run `gh pr merge <n> --merge`, adding `--delete-branch` only
   when the milestone is the goal's last.
3. `git tag goal/<id>/<milestone> <head>` at that head commit, never the checkout `gh` switched,
   then `git push --atomic origin goal/<id>/approved goal/<id>/<milestone>`. If a re-approval moved
   an approval tag an earlier milestone pushed, add
   `--force-with-lease=refs/tags/goal/<id>/approved:<sha>`, `<sha>` being what `git ls-remote`
   shows for it; both tags go, or neither.
4. Run `goal.py cleanup --goal <id> --apply`. It removes only the worktrees recorded with `own`,
   and their branches, held by `origin/main`.

Archiving/untracking follows [repository.md](repository.md#lifecycle).

For release preparation use [factory.md](factory.md). Prepared never authorizes release.

Next milestone uses the same branch.

With `full_gate: modules`, the full gate is `gate.py receipt --goal <id> --modules all`. After a
failure, the same command keeps passed modules and retries a failed one once on the same tree; a
second failure needs a fix commit.

Record approval failures once with `gate.py baseline`; diagnose new failures; never
rerun until green beyond that retry. An infrastructure failure of named tests:
`receipt --rerun-failed` (D40).
