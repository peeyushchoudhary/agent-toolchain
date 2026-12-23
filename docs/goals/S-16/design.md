# S-16 design

## Structure

Two parts change; no component is added.

- **Close order.** `references/close.md` puts the merge review ahead of the proofs and receipts. `done` already accepts a review of an
  ancestor of HEAD.
- **Follow-up review.** `goal.py review` gains a stage, `fix`, and row 8 requires it for code committed after the merge review.

The close becomes: task gates → merge review → fixes → fix review → proofs, `full_gate`, `e2e` → DONE. A gate failure after that is
fixed, fix-reviewed, and only then gated again.

## Interfaces

- **Exempt commit.** A commit after `reviewed:` is exempt when it is plan-only by today's rule and changes no task field
  (`widenings` is empty): ticks, Decisions and Parked. Every other commit is a *code commit*, whatever its subject says.
- **Row 8.** Today's checks of `review.md` stay: pinned header, `reviewed:` an ancestor of HEAD, no open BLOCKING line, and each ticked
  BLOCKING finding closed by a commit that holds. The rule that each later commit be a named fix is replaced: when a code commit exists after
  `reviewed:`, the *deciding* fix review must say PASS and cover the newest code commit. Nothing reads `checks.jsonl`.
- **Valid fix review.** `.runs/<id>/fix-review-<first 12 of end>.md` with one pinned `reviewer:` header ending `, fix`, one
  `range: <base>..<end>` of full SHAs, `reviewed:` equal to `<end>`, and one verdict, which is BLOCK exactly when an open BLOCKING line
  exists. `<base>` is the current merge review's `reviewed:` commit; `<end>` is after it, and HEAD or its ancestor. A file that fails any of
  these is ignored by row 8 and named in its message.
- **Deciding review.** The valid one whose `<end>` is newest in HEAD's history. Every review reads the whole range from `<base>`, so a later PASS
  includes whatever was blocked before. It covers the commits up to its `<end>`.
- **`goal.py review --chief <c> --stage fix`** needs a clean tree, a merge `review.md` and a code commit after its `reviewed:`. It refuses
  when a valid fix review, PASS or BLOCK, already covers the newest code commit, so a verdict cannot be rerun for a better one. It writes
  the range's diff to `fix-review-<first 12>.diff` and names, by path, the diff, the merge review, earlier fix reviews of that base and,
  for `data`, `auth` or `external`, the security checklist. The diff is never put in the prompt, so its size cannot stop the call. A
  `fix-review-packet.md`, when present, is added as context and cannot change the range.
- **Writing the result.** The command writes `range:` itself and refuses the result when it is not valid or HEAD moved during the
  review. A valid result is written to a temporary file and renamed, so an interrupted write leaves nothing that counts. Raw output and log are
  `fix-review-<first 12>.raw.md` and `.log`; a retry replaces them. A valid review is never overwritten.
- **`goal.py packet`** adds each valid fix review of the base, verdict and findings, to the PR body.
- **Samples.** Step 8 starts no full-gate sample for a milestone's last task; its full gate follows the review.

## Data touched

`.runs/<id>/` gains up to four files per reviewed commit, all local. No existing file changes shape. A goal in flight when this is
installed keeps its merge review; if it has a code commit after it, fixes of findings included, it needs one fix review before DONE. Rollback is
reinstalling the previous source, whose `done` ignores the new files.

## What it costs

- Added: a fix review for nearly every milestone, since 11 of 14 recent merge reviews blocked. Three measured on 2026-12-23
  took 1.0 to 1.1 minutes, a merge review 2.1.
- Saved: one full gate each time the merge review blocks. This repository's takes 11 to 13 minutes; the measured project lost 10.5 h
  in ten days. No saving is claimed until the next goals are compared.
- Lost: the reviewer no longer sees a full-gate receipt. It has each task's gate and any sample, and the full gate still decides DONE.

## Accepted limits

The review files are local and the chief can write them, as with the merge review today. The rule stops an unread change from
being forgotten or relabelled; it does not stop forgery.

## Rejected options

- **Require the follow-up only after a recorded late failure.** S-14's rule. It had to decide from gate history what had failed, and three
  reviews each found a way for a retry, an upgrade or a failed write to hide a failure.
- **Exempt fixes of the merge review's own findings.** Fewer reviews, but the exemption rests on a label the chief writes. The founder
  chose every code change.
- **Review only the commits since the last fix review.** Shorter diffs, but coverage then depends on a chain of reviews staying intact.
- **Repeat the whole merge review.** It reads the full milestone again for a few changed lines.
- **Send the prompt on stdin.** S-14 needed it because the diff was in the prompt. Naming the diff's path avoids changing the other stages.
- **Number the attempts.** S-14's numbered files let a damaged one block a retry. One file per commit, renamed into place, needs no counter.
