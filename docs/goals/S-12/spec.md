---
summary: Define Agentic Factory as a lightweight way to coordinate development on one machine and prepare first releases.
read-when: Planning or checking the factory refactor.
covers: []
last-verified: 2026-12-12
---

# S-12 spec — Agentic Factory

**Users and problem.** A founder and several chief sessions share one computer.
Independent projects can progress together, yet simultaneous heavy checks compete.
A completed milestone alone cannot tell the founder whether a first launch is recoverable.

**What changes for the user.** Agentic Factory shows work across selected repositories,
lets expensive checks share one slot, and separates development completion from release
preparation. Existing worktrees and checks remain the everyday workflow.

**Acceptance criteria.**

- AC1 WHEN a founder supplies multiple local repositories THE SYSTEM SHALL report each
  current goal, approval and next action independently, with unavailable inputs visible,
  without scanning unrelated directories or running project commands.
- AC2 WHEN one participating heavy gate holds the shared slot THE SYSTEM SHALL defer a
  competing heavy invocation before executing or changing evidence, allow normal checks
  to proceed, and admit later work after release.
- AC3 WHEN preparing a candidate THE SYSTEM SHALL expose the exact revision, current
  completion checks, parked work and missing launch evidence separately. Missing,
  mismatched or incomplete evidence must never imply authorization or deployment.
- AC4 WHEN a first release has no prior production version THE SYSTEM SHALL require
  an explicit containment and recovery plan, a critical journey, a smoke check,
  an observation window and stop criteria in its release preparation workflow.
  Risky state or external changes need isolated rehearsal evidence.
- AC5 WHEN installed in disposable homes THE SYSTEM SHALL support these workflows
  from both harnesses while preserving existing commands, gate semantics and approval.
- AC6 WHEN consulting the product THE SYSTEM SHALL describe Agentic Factory consistently
  in the PRD, feature pages, architecture, runbooks, README and shipped instructions.
  The runbook must cover shared installation, adoption checks per project and a
  weekly comparison that leads to keeping, changing or reverting one practice.

**Non-goals.** Hosted CI, product deployments, a persistent scheduler, additional model calls
during routine development, mandatory build layers, new everyday sandboxes, changing
model pins, or changing guard policy.

**Constraints.** Keep Python standard library and Git, current instruction budgets,
private portfolio data off tracked paths, existing review and verification rules,
and explicit founder authority over every external action.
