"""Behaviour-level facts about the skill's prose: the files exist, what they name exists, nothing
retired is named, the reviewer and the scout cannot edit, and each reference and agent body stays
within its word ceiling.

No prose is pinned here; the always-loaded ceiling is install/tests/test_size.py.
"""
from __future__ import annotations

import json
import re
import subprocess
import sys
import unittest
from pathlib import Path
from xml.etree import ElementTree

SKILL = Path(__file__).resolve().parents[1]
REPO = SKILL.parents[2]
ENTRY = SKILL / "SKILL.md"
BUILDER = SKILL / "agents" / "builder.md"
REVIEWER = SKILL / "agents" / "reviewer.md"
SCOUT = SKILL / "agents" / "scout.md"
DESIGN = SKILL / "references" / "design.md"
PLANNING = SKILL / "references" / "planning.md"
ROLES = SKILL / "references" / "roles.md"
SECURITY = SKILL / "references" / "security-checklist.md"
CLOSE = SKILL / "references" / "close.md"
MODULES = SKILL / "references" / "modules.md"
MIGRATIONS = SKILL / "references" / "test-migrations.md"
REPOSITORY = SKILL / "references" / "repository.md"
FACTORY = SKILL / "references" / "factory.md"
BUILDER_TOML = SKILL / "agents" / "builder.toml"
ALWAYS_LOADED = (REPO / "install" / "global.md", REPO / "AGENTS.md", ENTRY)
SKILL_FILES = (ENTRY, BUILDER, REVIEWER, SCOUT, DESIGN, PLANNING, ROLES, SECURITY, CLOSE, MODULES, REPOSITORY, MIGRATIONS, FACTORY)

# Word ceilings of the on-demand references (D30); words are whitespace-separated tokens.
REFERENCE_WORDS = {PLANNING: 400, ROLES: 150, SECURITY: 150, CLOSE: 400, MODULES: 200, REPOSITORY: 900, MIGRATIONS: 400, FACTORY: 400}
PLANNING_RULES_WORDS = 200
# Word ceilings of the agent files' bodies, the text after the closing frontmatter line (D30).
AGENT_BODY_WORDS = {BUILDER: 400, REVIEWER: 350, SCOUT: 200}

# Named by the rules, delivered by a later task of the same goal. Anything else must exist.
NOT_YET_BUILT = frozenset()

# Machinery the v7 shape removed (D29), and the launcher and Stop hook v7.1 removed (D30). The rules must not send a session to any of it.
RETIRED = ("execution-methodology/methodology.md", "references/run.md",
           "references/migrate.md", "agent-personas", "sync_personas", "review.py", "run_goal",
           "goal-session", "graphify", "graph-navigation", "progressive-disclosure",
           "validate_disclosure", "check_github", "install_hooks", "identifier_guard", "push_guard",
           "preflight", "goal.py guard", "goal.py attempt", "goal.py evidence", "goal.py start",
           "run.sh", "stop-hook")

LINK = re.compile(r"\]\(([^)\s]+)\)")
SKILL_PATH = re.compile(r"(?<![\w/.-])((?:scripts|references|agents)/[\w.-]+\.(?:py|md|sh))")


def named_paths(path: Path, text: str | None = None) -> list[tuple[str, Path]]:
    """(label, resolved path) for every relative link and skill-relative path a file names."""
    text = path.read_text(encoding="utf-8") if text is None else text
    out = []
    for target in LINK.findall(text):
        target = target.split("#", 1)[0]
        if target and not re.match(r"^[a-z]+:", target):
            resolved = (path.parent / target).resolve()
            label = resolved.relative_to(SKILL).as_posix() if SKILL in resolved.parents else target
            out.append((label, resolved))
    return out + [(m, SKILL / m) for m in SKILL_PATH.findall(text)]


def frontmatter(path: Path) -> dict[str, str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    end = lines.index("---", 1)
    return dict(l.split(":", 1) for l in lines[1:end] if ":" in l)


class FilesAndNames(unittest.TestCase):
    def test_the_always_loaded_files_and_the_skill_files_exist(self):
        for path in ALWAYS_LOADED + SKILL_FILES:
            self.assertTrue(path.is_file(), path)

    def test_every_path_the_skill_names_resolves(self):
        for path in SKILL_FILES:
            for label, resolved in named_paths(path):
                with self.subTest(file=path.name, named=label):
                    self.assertTrue(resolved.exists() or label in NOT_YET_BUILT,
                                    f"{path.name} names {label}, which does not exist")

    def test_the_entry_links_the_reviewer_and_the_design_page(self):
        linked = {resolved for _label, resolved in named_paths(ENTRY)}
        self.assertLessEqual({REVIEWER.resolve(), DESIGN.resolve()}, linked)

    def test_the_path_detector_sees_a_missing_path(self):
        # Guard the guard: a file naming a missing path must be reported, not skipped.
        text = "[x](does-not-exist.md), [ok](design.md) and `scripts/nope.py`\n"
        missing = [label for label, resolved in named_paths(DESIGN, text) if not resolved.exists()]
        self.assertEqual(sorted(missing), ["references/does-not-exist.md", "scripts/nope.py"])

    def test_current_instructions_use_existing_session_resume(self):
        # AC12: the founder's open session resumes a goal; nothing a session loads first, nor the Codex
        # runbook's summary, names a launcher or a Stop hook as current.
        self.assertIn("goal.py resume", ENTRY.read_text(encoding="utf-8"))
        runbook = REPO / "docs" / "runbooks" / "codex.md"
        texts = [(p, p.read_text(encoding="utf-8")) for p in ALWAYS_LOADED + SKILL_FILES]
        texts.append((runbook, runbook.read_text(encoding="utf-8").split("---", 2)[1]))
        for path, text in texts:
            for name in ("run.sh", "Stop hook", "stop-hook"):
                with self.subTest(file=path.name, named=name):
                    self.assertNotIn(name, text)

    def test_factory_instructions_preserve_authority(self):
        self.assertIn(FACTORY.resolve(), {resolved for _label, resolved in named_paths(ENTRY)})
        self.assertIn("docs/goals/<id>/plan.md", frontmatter(ENTRY)["description"])
        text = flat(FACTORY)
        for words in ("portfolio", "--heavy-lock", "gate: waiting for the heavy slot", "two minutes", "launch",
                      "authorized", "false", "founder", "full_gate", "e2e", "review", "DONE",
                      "Never clear `AGENTIC_FACTORY_HEAVY` inside a check", "Stop a gate together with its command"):
            with self.subTest(required=words):
                self.assertIn(words, text)
        runbook = REPO / "docs" / "runbooks" / "factory.md"
        self.assertTrue(runbook.is_file())
        text = runbook.read_text(encoding="utf-8")
        for heading in ("Shared installation", "Per-project adoption", "Prioritization and worktrees",
                        "Coordination under load", "First launch and updates", "Smoke checks and observation",
                        "Containment and recovery", "Weekly improvement"):
            with self.subTest(section=heading):
                self.assertIn(f"## {heading}", text.splitlines())
        record = json.loads(re.search(r"```json\n(.*?)\n```", text, re.S).group(1))
        self.assertEqual(set(record), {"version", "goal", "milestone", "head", "tree", "mode", "risk",
                                       "target", "journey", "smoke", "observe", "stop", "contain", "recover"})
        self.assertEqual(record["version"], 1)
        self.assertEqual(record["mode"], "first")
        for words in ("shared", "per checkout", "unknown", "duration_s", "partial adoption",
                      "keep", "adjust", "revert", "authorized", "false", "founder", "hypothetical",
                      "--guard", "Exit 1", "Exit 2", "waiting for the heavy slot", "seems stuck",
                      "Never clear `AGENTIC_FACTORY_HEAVY` inside a check", "Stop a gate together with its command"):
            with self.subTest(required=words):
                self.assertIn(words, " ".join(text.split()))
        for path in (ENTRY, CLOSE, PLANNING, REPO / "README.md", REPO / "AGENTS.md",
                     REPO / "docs" / "architecture" / "methodology.md", REPO / "docs" / "runbooks" / "codex.md"):
            with self.subTest(authority=path.name):
                self.assertIn("explicit founder authorization", flat(path))

    def test_surviving_children_are_checked_after_abnormal_exit(self):
        # S-15: every page on the heavy lock keeps the surviving-child check before heavy work reruns.
        for path in (FACTORY, REPO / "docs" / "runbooks" / "factory.md", REPO / "docs" / "architecture" / "methodology.md",
                     REPO / "docs" / "product" / "features" / "portfolio.md"):
            with self.subTest(file=path.relative_to(REPO).as_posix()):
                self.assertIn("Check a holder's surviving children after an abnormal exit before rerunning heavy work",
                              flat(path))

    def test_the_gate_help_excepts_wait_rows_from_load_readings(self):
        # S-15 R7: a wait row carries wait_s and no load readings.
        self.assertIn("Every receipt and every record line but a `wait` row carries load readings",
                      flat(REPO / "install" / "skills" / "execution-methodology" / "scripts" / "gate.py"))

    def test_the_shared_lock_is_one_stable_absolute_regular_file(self):
        # S-15: the installed reference keeps the lock file's identity rule.
        self.assertIn("`--heavy-lock FILE`, one stable absolute regular file outside checkouts and Git metadata",
                      flat(FACTORY))

    def test_factory_operating_contract(self):
        runbook = REPO / "docs" / "runbooks" / "factory.md"
        readme = REPO / "README.md"
        self.assertEqual(len(re.findall(r"^## ", readme.read_text(encoding="utf-8"), re.M)), 7)
        for path, required in (
            (readme, ("report.py", "workspaces.py")),
            (FACTORY, ("workspaces.py audit", "--apply --idle", "no session, job or child", "ignored", "branches", "report.py", "unknown")),
            (runbook, ("cost --json", "--days 7", "cached input", "tokens", "null",
                       "nested checks", "full_gate", "e2e", "migration proofs",
                       "workspaces.py", "retire --goal", "--apply --idle", "no session, job or child", "retire: retained")),
        ):
            text = flat(path)
            for words in required:
                with self.subTest(file=path, required=words):
                    self.assertIn(words, text)
        self.assertNotIn("session checks", flat(REPO / "docs" / "architecture" / "methodology.md"))
        # The job queue and session tool are gone (S-15); only install.sh's list names them, to remove them.
        removed = re.compile(r"(?<![\w-])(?:jobs|session)\.py\b")
        listed = 'RETIRED_SCRIPTS="scripts/jobs.py scripts/session.py"'
        files = subprocess.run(["git", "ls-files", "-z", "--", "install"], cwd=REPO, capture_output=True,
                               text=True, check=True).stdout.split("\0")
        shipped = [REPO / f for f in files if f and "tests" not in Path(f).parts and (REPO / f).is_file()]
        self.assertIn(REPO / "install" / "install.sh", shipped)
        for path in shipped:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
            with self.subTest(shipped=path.relative_to(REPO).as_posix()):
                self.assertEqual([l for l in lines if removed.search(l)],
                                 [listed] if path.name == "install.sh" else [])

    def test_edit_warnings_need_an_install_record(self):
        # S-15: without an install record the retired scripts go with no edit warning.
        rule = sentence(REPO / "install" / "README.md", "`RETIRED_SCRIPTS`")
        for words in ("with an install record it names a copy edited in place",
                      "without one it removes them with no edit warning"):
            self.assertIn(words, rule)

    def test_the_december_comparison_is_recorded(self):
        # S-15 (D45, D46): both decisions are indexed, D43 and D44 are marked, and the December figures and comparisons are recorded.
        rows = {l.split("]", 1)[0]: l for l in (REPO / "docs" / "decisions" / "decisions.md").read_text(
            encoding="utf-8").splitlines() if l.startswith("| [D4")}
        for decision in ("D45", "D46"):
            with self.subTest(indexed=decision):
                self.assertIn(f"(#{decision.lower()}--", rows[f"| [{decision}"])
                self.assertIn("standing", rows[f"| [{decision}"])
        self.assertIn("Claude pins amended by D46", rows["| [D43"])
        for words in ("standing for usage", "worktree", "queue and session tool superseded by D45"):
            self.assertIn(words, rows["| [D44"])
        self.assertIn("approved deleting the queue and adding the stop rule",
                      flat(REPO / "docs" / "decisions" / "decisions.md"))
        measured = (REPO / "docs" / "product" / "measurements.md").read_text(encoding="utf-8")
        for heading, figures in (
            ("December gate time", ("58.8 h", "18.4 h", "21.5 h", "10.5 h", "8.3 h", "31 s", "25 h",
                                    "have no December figure")),
            ("December roles", ("2026-12-01 to 2026-12-23", "27", "41.8 min", "55.0k", "6.39M", "84", "7.7 min",
                                "12.8k", "4.09M", "20", "0.6 min",
                                "| Claude reviewer | 1 |", "| Claude scout | none |", "cannot be compared for quality")),
        ):
            section = " ".join(measured.split(f"\n## 2026-12-23 — {heading}", 1)[1].split("\n## ", 1)[0].split())
            for figure in figures:
                with self.subTest(section=heading, figure=figure):
                    self.assertIn(figure, section)
        weekly = flat(REPO / "docs" / "runbooks" / "factory.md").split("## Weekly improvement", 1)[1]
        for words in ("next five closed goals", "`wait_s`", "repeated passing gates", "hours from the last tick to DONE",
                      "defects found after merge", "must not rise", "next ten Claude builds",
                      "minutes, output tokens and rounds per task"):
            with self.subTest(required=words):
                self.assertIn(words, weekly)

    def test_the_review_order_decision_is_recorded(self):
        # S-16 (D47): the decision is indexed, D29 is marked, and the measured minutes and the next comparison are recorded.
        rows = {l.split("]", 1)[0]: l for l in (REPO / "docs" / "decisions" / "decisions.md").read_text(
            encoding="utf-8").splitlines() if l.startswith("| [D")}
        self.assertIn("(#d47--", rows["| [D47"])
        self.assertIn("standing", rows["| [D47"])
        self.assertIn("amended by D47", rows["| [D29"])
        measured = (REPO / "docs" / "product" / "measurements.md").read_text(encoding="utf-8")
        section = " ".join(measured.split("\n## 2026-12-23 — Review and gate minutes", 1)[1].split("\n## ", 1)[0].split())
        for figure in ("11 of 14", "1.0 to 1.1 min", "2.1 min", "11 to 13 min", "10.5 h", "No improvement is claimed"):
            with self.subTest(figure=figure):
                self.assertIn(figure, section)
        weekly = flat(REPO / "docs" / "runbooks" / "factory.md").split("## Weekly improvement", 1)[1]
        for words in ("fix reviews per goal and their minutes", "passing full gates replaced after review, whose target is zero",
                      "names neither cause nor purpose, so each counts, a step 8 sample included",
                      "whose tree is none of the trees the goal's milestones closed on", "`goal/<id>/<milestone>` tags"):
            with self.subTest(required=words):
                self.assertIn(words, weekly)
        self.assertNotIn("the one DONE passed on", weekly)  # S-17: a goal closes on one tree per milestone

    def test_the_readme_states_the_small_change_boundary(self):
        # S-18 merge review R1: only the README and Markdown under docs/, outside docs/goals/, need no goal.
        self.assertIn("a change only to the README or Markdown under `docs/`, outside `docs/goals/`, needs no goal",
                      flat(REPO / "README.md"))

    def test_the_flow_decision_is_recorded(self):
        # S-18 (D48): the decision is indexed, D29, D42 and D47 are marked, and the idle baseline and the next comparison are recorded.
        rows = {l.split("]", 1)[0]: l for l in (REPO / "docs" / "decisions" / "decisions.md").read_text(
            encoding="utf-8").splitlines() if l.startswith("| [D")}
        self.assertIn("(#d48--", rows.get("| [D48", ""))
        self.assertIn("standing", rows["| [D48"])
        for decision in ("D29", "D42", "D47"):
            with self.subTest(amended=decision):
                self.assertIn("amended by D48", rows[f"| [{decision}"])
        measured = (REPO / "docs" / "product" / "measurements.md").read_text(encoding="utf-8")
        section = " ".join(measured.split("\n## 2026-12-23 — Idle time and waits (S-18)", 1)[1].split("\n## ", 1)[0].split())
        for figure in ("104 of 238 h", "| 112 |", "| 37 |", "| 10 |", "15.3 h", "33 h", "No improvement is claimed"):
            with self.subTest(figure=figure):
                self.assertIn(figure, section)
        chose = flat(REPO / "docs" / "decisions" / "decisions.md").split("## D48 —", 1)[1]
        self.assertIn("after 8 active hours", chose)  # builder, gate and repair time; a wait never counts
        self.assertNotIn("after its first dispatch", chose)
        weekly = flat(REPO / "docs" / "runbooks" / "factory.md").split("## Weekly improvement", 1)[1]
        for words in ("hours with nothing running", "chief stops by reason"):
            with self.subTest(required=words):
                self.assertIn(words, weekly)
        self.assertNotIn("Review design and plan before founder approval", flat(REPO / "docs" / "product" / "prd.md"))

    def test_the_design_review_judges_against_the_spec(self):
        review = DESIGN.read_text(encoding="utf-8").split("## Design review", 1)[1]
        self.assertIn("`spec.md`", review)

    def test_a_reviewer_does_not_block_on_a_dishonest_operator(self):
        # S-18, AC6: the exception is part of the class definition, in both harnesses' files.
        for path in (REVIEWER, REVIEWER.with_suffix(".toml")):
            with self.subTest(file=path.name):
                self.assertIn("Never BLOCKING: a defect only an operator forging, racing or corrupting", section(path, "MUST"))

    def test_the_builder_may_change_the_tests_the_plan_lists(self):
        text = BUILDER.read_text(encoding="utf-8")
        self.assertNotIn("leave every other test as it is", text)
        self.assertIn("change another test only where `tests-may-change` lists it", text)

    def test_no_always_loaded_or_skill_file_names_retired_machinery(self):
        for path in ALWAYS_LOADED + SKILL_FILES:
            text = path.read_text(encoding="utf-8")
            for name in RETIRED:
                with self.subTest(file=path.name, retired=name):
                    self.assertIsNone(re.search(r"(?<![\w-])" + re.escape(name), text),
                                      f"{path.name} names retired {name}")


class EntryPoint(unittest.TestCase):
    def test_direct_execution_includes_loop_tests(self):
        run = subprocess.run([sys.executable, __file__, "-v", "Loop"], capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("test_the_loop_runs_the_tasks_gate", run.stderr)


class Frontmatter(unittest.TestCase):
    def test_the_skill_is_model_invocable_in_both_harnesses(self):
        # D31 reversed the 2026-08-22 user-invoked gate: the approval tag is the human gate, so the
        # session loads the skill itself. Neither harness's opt-out may come back.
        meta = frontmatter(ENTRY)
        self.assertEqual(meta.get("name", "").strip(), "execution-methodology")
        self.assertTrue(meta.get("description", "").strip())
        self.assertNotIn("disable-model-invocation", meta)
        self.assertFalse((SKILL / "agents" / "openai.yaml").exists(), "Codex's allow_implicit_invocation sidecar")

    def test_roles_agent_files_and_goal_review_name_the_same_reviewer_models(self):
        import tomllib
        sys.path.insert(0, str(SKILL / "scripts"))
        import goal
        roles = ROLES.read_text(encoding="utf-8")
        row = next(l for l in roles.splitlines() if l.startswith("| Reviewer"))
        codex = tomllib.loads(REVIEWER.with_suffix(".toml").read_text(encoding="utf-8"))
        self.assertEqual(goal.REVIEWERS["claude"], ("codex", codex["model"], codex["model_reasoning_effort"]))
        self.assertEqual(goal.REVIEWERS["codex"], ("claude", frontmatter(REVIEWER)["model"].strip(),
                                                   frontmatter(REVIEWER)["effort"].strip()))
        for chief, (cli, model, effort) in goal.REVIEWERS.items():
            with self.subTest(chief=chief):
                self.assertIn(f"`{model}`", row)
                self.assertIn(f"when {chief.capitalize()} is chief", row.split(f"`{model}`", 1)[1].split("|")[0])
                self.assertIn(f"`{effort}`", row)

    def test_personas_pairs_each_reviewer_with_its_effort(self):
        sys.path.insert(0, str(SKILL / "scripts"))
        import goal
        guide = flat(REPO / "docs" / "architecture" / "personas.md")
        assignments = re.findall(r"`([\w.-]+)` at `(\w+)` when (\w+) is chief", guide)
        for chief, (_, model, effort) in goal.REVIEWERS.items():
            with self.subTest(chief=chief):
                self.assertIn((model, effort, chief.capitalize()), assignments)

    def test_the_reviewer_and_the_scout_are_read_only(self):
        for path in (REVIEWER, SCOUT):
            with self.subTest(file=path.name):
                tools = {t.strip() for t in frontmatter(path).get("tools", "").split(",") if t.strip()}
                self.assertTrue(tools)
                self.assertLessEqual(tools, {"Read", "Grep", "Glob"}, tools)


class Budgets(unittest.TestCase):
    def test_each_reference_is_within_its_word_ceiling(self):
        for path, ceiling in REFERENCE_WORDS.items():
            with self.subTest(file=path.name):
                self.assertLessEqual(len(path.read_text(encoding="utf-8").split()), ceiling)

    def test_each_agent_body_is_within_its_word_ceiling(self):
        for path, ceiling in AGENT_BODY_WORDS.items():
            with self.subTest(file=path.name):
                lines = path.read_text(encoding="utf-8").splitlines()
                body = lines[lines.index("---", 1) + 1:]
                self.assertLessEqual(len(" ".join(body).split()), ceiling)

    def test_the_chiefs_planning_rules_are_within_their_word_ceiling(self):
        text = PLANNING.read_text(encoding="utf-8")
        rules = re.search(r"^## Chief's planning rules\n(.*?)(?=^## )", text, re.M | re.S)
        self.assertIsNotNone(rules, "planning.md has no ## Chief's planning rules section")
        self.assertLessEqual(len(rules.group(1).split()), PLANNING_RULES_WORDS)



def loop_step(n: int) -> str:
    """The text of step n of the entry's per-task loop, continuation lines included."""
    loop = ENTRY.read_text(encoding="utf-8").split("## The loop, per task", 1)[1].split("\n## ", 1)[0]
    m = re.search(rf"^{n}\. (.*?)(?=^\d+\. |\Z)", loop, re.M | re.S)
    return " ".join(m.group(1).split()) if m else ""


class Loop(unittest.TestCase):
    """v7.2 (D32): each task's own gate, the full-gate cadence, dispatch by dependency."""

    def test_the_loop_runs_the_tasks_gate(self):
        self.assertIn("the task's gate", loop_step(5))

    def test_step_5_names_the_modules_next_derives(self):
        # v7.3 (D33): a task without a gate: line runs the modules goal.py next derives from the map.
        step = loop_step(5)
        for words in ("`gate:`", "the modules `goal.py next` names", "--modules", "the plan's"):
            self.assertIn(words, step)

    def test_the_full_gate_runs_every_third_task_and_a_due_sample_waits(self):
        step = loop_step(8)
        for words in ("every third task commit", "newest", "600 s", "only at close"):
            self.assertIn(words, step)

    def test_no_sample_new_or_pending_starts_after_the_last_task(self):
        # S-16, AC1: the milestone's full gate follows its merge review, so no sample may start before it.
        self.assertIn("none, new or pending, starts once a milestone's last task is committed", loop_step(8))

    def test_background_gate_worktree_is_removed_when_run_finishes(self):
        self.assertIn("remove that worktree when the run ends", loop_step(8))

    def test_the_stop_rule_parks_with_one_decision(self):
        # S-15, AC4: three rounds without a commit, doubled writes or an external wait park with one decision.
        step = loop_step(5)
        self.assertNotIn("stays red", step)
        for words in ("three rounds without its `[Tn]` commit", "one builder dispatch or chief repair",
                      "`writes` more than doubles after approval", "waits only on something external",
                      "one founder decision", "split, re-scope or drop"):
            self.assertIn(words, step)
        self.assertIn("widening `writes` outside `protected` to at most double", flat(ENTRY))
        self.assertIn("one builder per task at a time", flat(ROLES))

    def test_a_task_parks_after_eight_active_hours(self):
        # S-18, AC4: the third limit is active work, never waiting, read mid-build too, and every turn's last message shows it.
        step = loop_step(5)
        for words in ("8 active hours without it (waits excluded), checked mid-build too",
                      "states each open task's rounds and active hours"):
            self.assertIn(words, step)
        self.assertNotIn("first dispatch", step)  # clock time would park a task that only waited

    def test_at_most_four_builders_run_at_once(self):
        self.assertIn("four builders", loop_step(3))

    def test_dispatch_waits_for_committed_dependencies(self):
        step = loop_step(3)
        self.assertIn("needs", step)
        self.assertIn("committed", step)

    def test_the_chief_applies_only_to_a_clean_checkout(self):
        step = loop_step(4)
        self.assertIn("clean", step)
        self.assertIn("apply", step)

    def test_both_builder_files_check_their_worktree(self):
        for path in (BUILDER, BUILDER_TOML):
            with self.subTest(file=path.name):
                text = " ".join(path.read_text(encoding="utf-8").split())
                self.assertIn("merge-base --is-ancestor", text)
                self.assertIn("the chief's checkout", text)
        self.assertEqual(frontmatter(BUILDER).get("isolation", "").strip(), "worktree")


def flat(path: Path) -> str:
    return " ".join(path.read_text(encoding="utf-8").split())


def section(path: Path, heading: str) -> str:
    """The text under path's ## heading, its lines joined."""
    return " ".join(path.read_text(encoding="utf-8").split(f"\n## {heading}\n", 1)[1].split("\n## ", 1)[0].split())


class Close(unittest.TestCase):
    """v7.3 (D33): the composed full gate at close, and the one retry of a failed module."""

    def test_close_names_migration_proofs(self):
        text = flat(CLOSE)
        self.assertIn(MIGRATIONS.resolve(), {resolved for _label, resolved in named_paths(CLOSE)})
        for words in ("goal.py migration-proofs --goal <id>", "--count none", "full_gate", "e2e",
                      "merge review", "goal.py done"):
            self.assertIn(words, text)
        self.assertLess(text.index("goal.py migration-proofs"), text.index("goal.py done"))

    def assert_order(self, text, *words):
        at = 0
        for w in words:
            found = text.find(w, at)
            self.assertGreaterEqual(found, 0, f"{w} missing or out of order")
            at = found + len(w)

    def test_close_reviews_before_the_full_gate(self):
        # S-16, AC1: review, fixes and their review come before the proofs and receipts, on every page that gives the order.
        architecture = REPO / "docs" / "architecture" / "methodology.md"
        self.assert_order(flat(CLOSE).split("## Milestone close", 1)[1], "Task gates", "merge review", "fixes", "fix review",
                          "goal.py migration-proofs", "--name full_gate", "--name e2e", "`goal.py done`", "`goal.py packet`")
        self.assertIn("fix, fix review, then the gate again", flat(CLOSE))
        self.assert_order(flat(architecture).split("**The close**", 1)[1], "merge review", "fix review", "migration",
                          "`full_gate`", "`e2e`", "`goal.py done`")
        self.assert_order(flat(REPO / "docs" / "runbooks" / "factory.md").split("## First launch and updates", 1)[1],
                          "merge review", "fix review", "migration proofs", "full_gate", "e2e")
        self.assert_order(flat(REPO / "docs" / "runbooks" / "codex.md").split("The `fix` stage", 1)[1],
                          "merge review's fixes", "migration proofs", "`full_gate`", "`e2e`")
        self.assert_order(re.search(r"!\[([^]]*)\]\(\.github/images/milestone-flow\.svg\)", flat(REPO / "README.md")).group(1),
                          "merge review", "fix", "fix review", "full and end-to-end", "completion")
        svg = ElementTree.parse(REPO / ".github" / "images" / "milestone-flow.svg").getroot()
        name = "{http://www.w3.org/2000/svg}"
        for text in (svg.find(f"{name}desc").text, " ".join("".join(t.itertext()) for t in svg.iter(f"{name}text"))):
            self.assert_order(text.lower(), "merge review", "fix", "fix review", "full", "goal.py done")

    def test_the_fix_review_rule_is_stated_everywhere(self):
        # S-16, AC2: the pages describe the rule goal.py enforces, and both reviewer files take the fix stage.
        docs = REPO / "docs"
        row8 = re.search(r"^8\. (`\.runs.*?)(?=\n\n)", ENTRY.read_text(encoding="utf-8"), re.M | re.S).group(1)
        for words in ("HEAD's content", "ticks, Decisions", "Parked", "fix review", "PASS"):
            self.assertIn(words, " ".join(row8.split()))
        self.assertIn("- **fix**,", flat(ENTRY).split("## Review", 1)[1])
        for path in (CLOSE, docs / "architecture" / "methodology.md", docs / "runbooks" / "codex.md"):
            with self.subTest(file=path.name):
                for words in ("fix", "one verdict per content", "ticks, Decisions"):
                    self.assertIn(words, flat(path))
        self.assertIn("one review per stage except `fix`", flat(ROLES))
        for path in (REVIEWER, REVIEWER.with_suffix(".toml")):
            with self.subTest(file=path.name):
                for words in ("At stage `fix`", "each fix, its effect, any loosened test", "whether each earlier finding is closed",
                              "<design|plan|merge|fix>"):
                    self.assertIn(words, flat(path))
        for path in (REVIEWER, REVIEWER.with_suffix(".toml"), docs / "architecture" / "personas.md"):
            with self.subTest(evidence=path.name):
                self.assertIn("recorded task gates are the evidence, since no milestone receipt exists yet", flat(path))

    def test_fix_review_findings_preserve_sealed_verdict(self):
        # S-16 R5: ticking a finding in a fix review would break its hash and lose its verdict and its count.
        rule = sentence(CLOSE, "Never edit a fix review")
        for words in ("fix", "commit", "review again"):
            self.assertIn(words, rule)
        self.assertIn("Never edit a fix review", flat(REPO / "docs" / "runbooks" / "codex.md"))

    def test_a_changed_candidate_needs_a_fix_review_only_for_changed_content(self):
        # S-16 R9: the fix stage refuses a candidate changed only in ticks, Decisions or Parked.
        rule = sentence(REPO / "docs" / "runbooks" / "factory.md", "Every changed candidate")
        self.assertIn("a fix review when its content changed beyond ticks, Decisions and Parked", rule)

    def test_two_blocks_park_the_task(self):
        # S-16, AC5: like the three-round stop rule, two blocked fix reviews end in one founder decision.
        for path in (ENTRY, CLOSE, REPO / "docs" / "architecture" / "methodology.md"):
            with self.subTest(file=path.name):
                rule = sentence(path, "two BLOCK verdicts on one merge review")
                self.assertRegex(rule, r"\bparks? the task\b")
        self.assertIn("one founder decision: split, re-scope or drop", sentence(CLOSE, "two BLOCK verdicts"))

    def test_close_composes_the_full_gate_from_modules_and_states_the_retry(self):
        text = flat(CLOSE)
        for words in ("`full_gate: modules`", "receipt --goal <id> --modules all", "keeps passed modules",
                      "retries a failed one once", "second failure needs a fix commit"):
            self.assertIn(words, text)

    def test_close_merges_tags_the_head_then_cleans_up(self):
        # S-8 (D34), AC7: merge, tag the PR's head, push the tag, then remove what origin/main holds.
        text = flat(CLOSE)
        at = 0
        for words in ("goal.py done", "`gh pr merge <n> --merge --match-head-commit <the commit done passed>`", "`git tag goal/<id>/<milestone> <head>`",
                      "`git push --atomic origin goal/<id>/approved goal/<id>/<milestone>`",
                      "`goal.py cleanup --goal <id> --apply`"):
            found = text.find(words, at)
            self.assertGreaterEqual(found, 0, f"{words} missing or out of order")
            at = found + len(words)
        sentence = next((s for s in re.split(r"(?<=\.) ", text) if "`--delete-branch`" in s), "")
        self.assertIn("only when the milestone is the goal's last", sentence)

    def test_close_handles_reapproval_after_published_approval(self):
        # S-9 merge review R1: a re-approval that moved a pushed approval tag pushes it with a lease,
        # atomically with the milestone tag, so the remote is never left half closed.
        step = next(s for s in re.split(r"(?=\b\d\. )", flat(CLOSE)) if s.startswith("3. "))
        for words in ("--atomic", "re-approval moved", "--force-with-lease=refs/tags/goal/<id>/approved:<sha>",
                      "git ls-remote", "both tags go, or neither"):
            self.assertIn(words, step)

    def test_close_reuses_identical_full_gate_and_e2e_receipt(self):
        # S-15, AC3: a receipt is keyed by tree and command (test_goal.SharedReceiptTest),
        # so the e2e step runs only when its command differs from full_gate's.
        text = flat(CLOSE).split("## Milestone close", 1)[1]
        step = text[text.index("--name full_gate"):text.index("`goal.py done`")]
        self.assertIn('`--name e2e --cmd "<e2e>"` unless it is the same command: one receipt serves both', step)

    def test_the_loop_records_builder_and_sample_worktrees(self):
        # S-8 (D34), AC7: every worktree the chief makes is recorded, so cleanup may remove it.
        self.assertIn("goal.py own --goal <id> <path>", loop_step(3))
        self.assertIn("goal.py own", loop_step(8))

    def test_the_loop_removes_the_builders_worktree_and_branch(self):
        # S-9, AC4: the chief removes a builder's branch with its worktree.
        self.assertIn("remove its worktree and branch after the commit", loop_step(4))

    def test_a_standing_authorization_line_allows_the_merge(self):
        # S-18, AC1: the founder's line in the root AGENTS.md is the word a finished goal's merge waits for.
        text = flat(CLOSE)
        for words in ('"Standing authorization: after DONE the chief pushes the goal branch, opens the PR, merges it and'
                      ' pushes the goal\'s tags."', "wait for the founder's word",
                      "Only the founder adds it, and only to a private repository",
                      "deploy and publish need explicit founder authorization"):
            self.assertIn(words, text)
        self.assertIn("Pushes require explicit founder authorization", section(ENTRY, "Resuming"))

    def test_standing_authorization_is_limited_to_the_completed_goal(self):
        # S-18, AC1: the line covers the close of a goal that printed DONE; any other merge or push is parked.
        self.assertIn("It covers that close only", flat(CLOSE))
        for words in ("merge and any push the founder's word or a goal's standing authorization does not cover",
                      "never request a grant"):
            self.assertIn(words, section(ENTRY, "Authority"))

    def test_standing_merge_requires_the_done_head(self):
        # S-18, AC1: the merge is refused when the PR's head is not the commit done passed.
        step = next(s for s in re.split(r"(?=\b\d\. )", flat(CLOSE)) if s.startswith("2. "))
        self.assertIn("--match-head-commit", step)

    def test_the_chief_resumes_the_next_approved_goal(self):
        # S-18, AC2: a finished goal is followed by the next approved one, and no approval tag is placed unasked.
        text = section(ENTRY, "Resuming")
        for words in ("After a goal's last milestone closes",
                      "resume the next goal holding an approval tag and an open milestone", "on its own branch",
                      "with none, report and stop"):
            self.assertIn(words, text)
        self.assertIn("chief places it only when told", flat(ENTRY))

    def test_a_removed_finding_names_the_removal(self):
        # S-18 merge review R3: removed-by closes a finding only by removing the work.
        self.assertIn("or, work removed: `- [x] R1 removed-by <sha> cause: <c>`", flat(CLOSE))

    def test_proofs_are_called_only_when_declared(self):
        # S-18, AC8
        self.assertIn("where the goal declares test migrations", flat(CLOSE))

    def test_the_design_is_reviewed_with_the_plan(self):
        # S-18, AC5: one planning review, and none for a small goal.
        self.assertNotRegex(ENTRY.read_text(encoding="utf-8"), r"(?m)^- \*\*design\*\*")
        plan = section(ENTRY, "Review").split("- **plan**", 1)[1].split(" - **", 1)[0]
        for words in ("with `design.md` when it exists", "none for a small goal"):
            self.assertIn(words, plan)


class Planning(unittest.TestCase):
    """v7.3 (D33), AC8: the planner drafts the module map with the plan, by references/modules.md."""

    def test_planning_drafts_the_map_with_the_plan(self):
        self.assertIn(MODULES.resolve(), {resolved for _label, resolved in named_paths(PLANNING)})
        self.assertIn("committed with the plan", flat(PLANNING))
        text = flat(MODULES)
        for words in ("`docs/goals/modules.json`", "build files", "`replaces`", '`count: "none"`',
                      "tests switched off", "Commit it with the plan", "--modules all", "gate.py coverage",
                      "`full_gate: modules`", "Decisions line naming the module that runs each non-test check",
                      "Prefer derived gates"):
            self.assertIn(words, text)

    def test_shared_receipt_rule_excludes_module_full_gates(self):
        # S-15 R1: module receipts have their own keys, so `full_gate: modules` never serves e2e.
        self.assertIn("Except with `modules`", sentence(PLANNING, "one receipt"))
        self.assertIn("`e2e` keeps its receipt", sentence(CLOSE, "With `full_gate: modules`"))

    def test_planning_reuses_one_receipt_only_for_the_same_assertions_and_build(self):
        # S-15, AC3: e2e takes the full_gate command only when that run has the same assertions and build.
        rule = sentence(PLANNING, "one receipt")
        for words in ("`full_gate` already runs the milestone's e2e", "same assertions", "same build",
                      "give `e2e` the same command"):
            self.assertIn(words, rule)

    def test_small_changes_take_a_smaller_process(self):
        # S-18, AC3: documentation needs no goal, and a small goal no design page or plan review.
        text = flat(PLANNING)
        for words in ("is no goal", "outside `docs/goals/`", "a PR on the founder's word", "at most two tasks",
                      "no `design.md`", "an approved commit adding only its own pages",
                      "the two-line spec and no plan review"):
            with self.subTest(required=words):
                self.assertIn(words, text)

    def test_needs_marks_a_real_dependency(self):
        # S-18, AC7
        self.assertIn("only where a task reads or writes what an earlier task writes",
                      section(PLANNING, "Chief's planning rules"))
        self.assertNotIn("each with `needs:`", flat(PLANNING))

    def test_one_review_covers_design_and_plan(self):
        # S-18, AC5: the design is read at the plan stage, not in a review of its own.
        step = re.search(r"^7\. (.*?)(?=^\d+\. )", PLANNING.read_text(encoding="utf-8"), re.M | re.S).group(1)
        self.assertIn("reviews the plan, with the design, once", " ".join(step.split()))
        review = section(DESIGN, "Design review")
        self.assertIn("at the plan stage", review)
        self.assertNotIn("before the plan review", review)

    def test_frozen_test_migration_contract_is_explicit(self):
        for path in (ENTRY, PLANNING, MODULES, CLOSE):
            with self.subTest(file=path.name):
                self.assertIn(MIGRATIONS.resolve(), {resolved for _label, resolved in named_paths(path)})
        text = flat(MIGRATIONS)
        for words in ("test-migrations.json", "version", "originals", "sha256", "successors",
                      "historical_claim", "BYTES_ONLY", "reason", "python3", "./py",
                      "-m pytest -q", "-m unittest", "retained", "approval", "protected",
                      "third command", "count", "needs", "shared", "replaces",
                      "goal.py migration-proofs --goal <id>", "--modules <module>",
                      "--cmd <exact command>", "--count none", "receipt", "positive",
                      "zero failed/skipped", "baseline", "HEAD", "goal-scoped",
                      "re-approval", "replay", "semantic equivalence", "full/E2E", "review"):
            with self.subTest(required=words):
                self.assertIn(words, text)


def sentence(path: Path, words: str) -> str:
    """The first sentence of path, its lines joined, that holds words."""
    return next((s for s in re.split(r"(?<=\.) ", flat(path)) if words in s), "")


class Repository(unittest.TestCase):
    """S-10, AC5: the repository rules every repository follows ship as references/repository.md."""

    def test_the_reference_carries_the_readme_layout_and_lifecycle(self):
        text = REPOSITORY.read_text(encoding="utf-8")
        for heading in ("## The README", "## Layout", "## Agent files", "## Lifecycle"):
            self.assertIn(heading, text.splitlines())
        self.assertLessEqual(len(text.split()), 900)
        self.assertIn("`git grep`", text)

    def test_repository_rules_preserve_required_generated_pointers(self):
        self.assertIn("pointer files", sentence(REPOSITORY, "Generated files a gate checks"))

    def test_naming_rule_allows_required_interface_filenames(self):
        rule = sentence(REPOSITORY, "lowercase")
        for words in ("`AGENTS.md`", "`CLAUDE.md`", "`README.md`", "keep their spelling"):
            self.assertIn(words, rule)

    def test_module_rule_preserves_non_test_gate_modules(self):
        self.assertIn(MODULES.resolve(), {resolved for _label, resolved in named_paths(REPOSITORY)})
        self.assertNotIn("selector", REPOSITORY.read_text(encoding="utf-8"))

    def test_lessons_record_can_retain_retired_component_rationale(self):
        self.assertIn("may name removed components", sentence(REPOSITORY, "`docs/agents/lessons.md`"))


if __name__ == "__main__":
    unittest.main()
