# S-16 design

## Structure

Two parts change; no component is added.

- **Close order.** `references/close.md` puts the merge review ahead of the proofs and receipts. `done` already accepts a review of an
  ancestor of HEAD.
- **Follow-up review.** `goal.py review` gains a stage, `fix`, and row 8 requires its PASS on the exact content being closed when that differs
  from what the merge review read.

The close becomes: task gates → merge review → fixes → fix review → proofs, `full_gate`, `e2e` → DONE. A gate failure after that is
fixed, fix-reviewed, and only then gated again.

## Interfaces

- **Content, not commits.** A commit's *content* is every path, mode and blob in its tree, with the goal's `plan.md` read without tick marks and without the
  bodies of Decisions and Parked. Every other byte counts, a duplicate field or a widened `writes` included. Merges, empty commits, reverts
  and commit names therefore cannot change the answer.
- **Key.** The first 16 hex digits of the SHA-256 of these bytes: the full `reviewed:` SHA of the merge review and a NUL, then the output of
  `git ls-tree -r -z --full-tree <commit>` unchanged, except that the blob ID in the record of the goal's `plan.md` is replaced by the SHA-256 hex of its normalised
  bytes. Normalised: in each `### [.] T<n>` heading the tick character becomes a space, and the lines after `## Decisions` and after `## Parked`, up to
  the next line starting `## ` or the end, are dropped. The headings stay.
- **Row 8.** Today's checks of `review.md` stay: pinned header, `reviewed:` an ancestor of HEAD, no open BLOCKING line, and each ticked BLOCKING
  finding closed by a commit that holds and whose subject names that finding. The rule that every later commit be a named fix or
  plan-only is replaced: HEAD's content equals the content at `reviewed:`, or a valid fix review of HEAD's content says PASS. Nothing reads `checks.jsonl`.
- **Fix review file.** `.runs/<id>/fix-review-<key>.md`. One key is one question, so there is at most one verdict per content and nothing to
  order: returning to content that was blocked is blocked, and to content that passed has passed. The body is the reviewer's text with the pinned
  `reviewer:` header ending `, fix`, `range: <merge-reviewed sha>..<HEAD sha>` and `reviewed:` equal to the range's end. The last line is
  `sha256: <hash of everything above it>`.
- **Valid** means: the hash matches, there is one header, range, `reviewed:` and verdict, the reviewer is pinned, the range starts at the merge review's
  commit, the content at the range's end gives the key in the file's own name, and the verdict is BLOCK exactly when an open BLOCKING line exists. Any truncation or edit breaks the hash, and a copy under
  another key does not match its name. Row 8 names an invalid file.
- **`goal.py review --chief <c> --stage fix`** needs a clean tree, a merge `review.md` and content that differs from it. It refuses when a valid
  file for the key exists, PASS or BLOCK, so a verdict cannot be rerun for a better one. It writes `git diff --binary --full-index <merge-reviewed> HEAD`
  to `fix-review-<key>.diff`, so a changed binary file's bytes are there too, and names, by path, that diff, the merge review, earlier fix reviews of the same merge review and, for `data`,
  `auth` or `external`, the security checklist, with the commit list. The diff is never put in the prompt, so its size cannot stop the
  call. A `fix-review-packet.md`, when present, is added as context and cannot change the range.
- **Writing the result.** The command writes header, range and hash itself, and refuses the result when it would not be valid or HEAD moved during the
  review. Publishing holds an exclusive lock on `.runs/<id>/fix-review.lock`: it looks again for a valid file,
  keeps it and reports it if there is one, and otherwise renames a finished temporary file into place, first moving a damaged one to `.damaged-<n>`. Every
  call publishes this way, so the first verdict stays. Raw output and log are named by key and process, so concurrent calls do not share them.
- **Two blocks.** After two BLOCK verdicts on one merge review the chief parks the task with one founder decision: split, re-scope or drop. This is an
  instruction, like S-15's stop rule; the command only prints how many blocks the merge review has.
- **`goal.py packet`** adds each valid fix review of the merge review, verdict and findings, to the PR body.
- **Samples.** Step 8 starts no full-gate sample, new or pending, once a milestone's last task is committed; its full gate follows the review.

## Data touched

`.runs/<id>/` gains the review, its diff, raw output and log per reviewed content, all local. No existing file changes shape. A goal in flight when this is
installed keeps its merge review and closures; if its content has changed since, fixes of findings included, it needs one fix review before DONE. Rollback is
reinstalling the previous source, whose `done` ignores the new files.

## Smallest change

The order is wording. The code adds one review stage, one content key, one validity check and one replaced condition in row 8. No gate, receipt or
migration code changes.

## What it costs

- Added: a fix review for nearly every milestone, since 11 of 14 recent merge reviews blocked. Three measured on 2026-12-23
  took 1.0 to 1.1 minutes, a merge review 2.1.
- Saved: one full gate each time the merge review blocks. This repository's takes 11 to 13 minutes; the measured project lost 10.5 h
  in ten days. No saving is claimed until the next goals are compared.
- Lost: the reviewer no longer sees a full-gate receipt. It has each task's gate and any sample, and the full gate still decides DONE.

## Accepted limits

The review files are local and the chief can write them, as with the merge review today. The rule stops an unread change from
being forgotten or relabelled; it does not stop forgery. A change made and fully undone after the merge review is not shown to
the reviewer, since it does not merge.

## Rejected options

- **Require the follow-up only after a recorded late failure.** S-14's rule. It had to decide from gate history what had failed, and three
  reviews each found a way for a retry, an upgrade or a failed write to hide a failure.
- **Exempt fixes of the merge review's own findings.** Fewer reviews, but the exemption rests on a label the chief writes. The founder
  chose every code change.
- **Judge each commit after the merge review.** This design's first draft. Its review found merges, empty commits and plan edits that slipped between
  commits; the content that merges is what matters.
- **Review only the commits since the last fix review.** Shorter diffs, but coverage then depends on a chain of reviews staying intact.
- **Repeat the whole merge review.** It reads the full milestone again for a few changed lines.
- **Send the prompt on stdin.** S-14 needed it because the diff was in the prompt. Naming the diff's path avoids changing the other stages.
- **Number the attempts.** S-14's numbered files let a damaged one block a retry. One hashed file per content needs no counter or order.
