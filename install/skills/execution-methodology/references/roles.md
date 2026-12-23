# Roles

Use the named agent or pass its exact model and effort explicitly. If unavailable, report it and stop that dispatch. Never silently substitute a model. Use `goal.py review` for reviews.

| Role | Claude | Codex | Effort |
|---|---|---|---|
| Builder | `claude-opus-5-6` | `gpt-6.2-sol` | `medium` for Claude, `high` for Codex |
| Scout, read-only | `claude-haiku-5-5` | `gpt-6-luna` | `medium` for Claude, `high` for Codex |
| Reviewer, read-only | `claude-opus-5-6` when Codex is chief | `gpt-6.3-astra` when Claude is chief | `high` for Claude, `medium` for Codex |
| Chief, founder's session | `claude-opus-5-6` | `gpt-6.3-astra` | session setting |

Confirm the chief's selection before dispatch. Unset `CLAUDE_CODE_EFFORT_LEVEL` and `CLAUDE_CODE_SUBAGENT_MODEL_FORCE` to avoid overrides.

`goal.py cost` records usage. Limits are one builder per task at a time, one review per stage except `fix`, agent `maxTurns` and five planning questions.
