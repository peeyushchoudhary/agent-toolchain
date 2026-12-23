---
summary: Codex beside Claude Code: the repository layer both share, what the installer writes into `$CODEX_HOME`, how the founder's own Codex session runs as the chief (`goal.py resume`, the pre-push guard, `codex exec --worktree` for builders), and `goal.py review`, which runs the read-only cross-vendor review with the exact model and effort.
read-when: Running Codex as the chief or as the other vendor's reviewer
covers: []
last-verified: 2026-12-13
---

# Codex

Codex runs Agentic Factory through the `execution-methodology` skill. Shared installation,
per-project adoption, portfolio selection and launch preparation follow [factory.md](factory.md).
Push, merge, deploy and publish require explicit founder authorization.

Codex and Claude Code share the repository layer: `AGENTS.md` and `docs/` (`CLAUDE.md` is the one
line `@AGENTS.md`). Anything both must follow belongs there or in `install/`, never in one harness's
settings, where the other silently ignores it.

## Install

When `$CODEX_HOME` (default `~/.codex`) exists, `install/install.sh` writes `install/global.md` to
`$CODEX_HOME/AGENTS.md` (the same bytes as `~/.claude/CLAUDE.md`) and the skill to
`$CODEX_HOME/skills/execution-methodology/`. It does not touch `config.toml`, and it registers no
hook. This shared home serves all projects. Reconcile installed edits before replacement.
After verifying source, check parity with `cd install && ./verify.sh --installed-only` and verify each selected checkout
independently as [factory.md](factory.md#per-project-adoption) describes.

It also installs the three custom agents, `builder.toml`, `reviewer.toml` and `scout.toml`, into
`$CODEX_HOME/agents/` (the Claude side gets the `.md` files in `~/.claude/agents/`). Each carries the
same body as its `.md` file, the model and effort from `references/roles.md` and a sandbox mode, and
a marker line: uninstall removes a marked file only while it is unchanged, and a same-named file
without the marker is never touched. Your own Codex session loads `$CODEX_HOME/agents/` itself, so no
per-session flag is needed. Check the selected agent and model when dispatching. The review
call below passes the reviewer prompt itself and does not depend on the installed file.

A builder needs its own worktree. On the Claude side, a subagent with `isolation: worktree` branches
from the default branch unless `~/.claude/settings.json` sets `"worktree": {"baseRef": "head"}`;
set it so builders branch from the chief's HEAD (the installer only reminds you; it writes no
settings file). On the Codex side, use the named builder in its assigned worktree. For a
standalone managed worktree pass the builder instructions and packet, model, effort and sandbox
explicitly. Run from the goal branch with `builder_prompt` set to the installed builder body
followed by the task packet.

```bash
codex exec --worktree -m gpt-6.2-sol -c model_reasoning_effort=high -s workspace-write "${builder_prompt:?}"
```

If the worktree flag is unavailable, use `git worktree add` and keep the same model and effort.
If a model is unavailable, stop that dispatch and report it.

## Codex as chief

Your own open Codex session is the chief; nothing launches or restarts it, and no hook keeps it
going. Ask it to run the goal and it starts from `goal.py resume`, which prints the next task, the
milestone state and the tail of `.runs/<id>/progress.md`; when `goal.py done` prints DONE, it closes
by [close.md](../../install/skills/execution-methodology/references/close.md).
Pushes go through the guard's `pre-push` hook, which `git-hooks.sh` installs in each clone
([github.md](github.md#the-guard)). Each builder stages changes in its own worktree.

For an opt-in heavy check, give the installed `gate.py` the shared `--heavy-lock FILE`
([coordination under load](factory.md#coordination-under-load)). A busy slot waits, then runs;
where Codex limits command time, run it in the background.

## Codex as the other vendor's reviewer

When Claude is the chief, the plan (with its design), merge and fix reviews run through
`goal.py review --chief claude --stage <plan|merge|fix>`, never a hand-built call. It sends the
[reviewer prompt](../../install/skills/execution-methodology/agents/reviewer.md) and the stage's
packet to:

```bash
codex exec -s read-only --ignore-user-config --ignore-rules \
  -m gpt-6.3-astra -c model_reasoning_effort=medium --json -C <dir> -o <raw> "<prompt>" < /dev/null
```

`codex exec` reads no agent file, so without `-m` it falls back to Codex's default model; that is
why the call is built by `goal.py`, whose model table `roles.md` states. The `--ignore` flags keep
user servers and hooks out of the judge. Each call spends about 23K input tokens on the base prompt.
`goal.py review` writes the review, its reviewer line naming the model, to `.runs/<id>/review.md`
for merge, and `goal.py done` refuses one from any other model.

The `fix` stage reviews everything changed since the merge review, on a clean tree; `goal.py done`
needs its PASS on HEAD's content whenever that differs in more than ticks, Decisions or Parked. Run it
after the merge review's fixes and before migration proofs, `full_gate` and `e2e`. Its
packet, `fix-review-packet.md`, is optional context. It keeps one verdict per content in
`.runs/<id>/fix-review-<key>.md`, beside the difference it judged, and prints how many BLOCK verdicts
this merge review has. Never edit a fix review, whose last line seals it: fix the findings, commit
and review again. Exit 1 means a verdict already exists or the result was refused; exit 2 means
there is nothing to review or a precondition failed.

When Codex is the chief, the same
command with `--chief codex` runs `claude -p --model claude-opus-5-6 --effort high` with only
Read, Grep and Glob.
