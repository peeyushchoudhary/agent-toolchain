"""Tests for goal.py: the plan parser, lint, the eight done rows, the packet, cost from planted transcripts.

Each case builds a throwaway repository (fixtures/goal_fixture.py) holding goal F-9, tagged
goal/F-9/approved, and plants one way a run could fake progress; the matching done row must name it.
"""
from __future__ import annotations

import fcntl
import html
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fixtures.goal_fixture import DESIGN, E2E, FULL, GOAL, SPEC, V71_FILES, Repo, env, plan_text, seal  # noqa: E402

sys.path.insert(0, str(GOAL.parent))
import goal  # noqa: E402
from gate import module_key, receipt_path  # noqa: E402

REAL_PLAN = Path(__file__).resolve().parents[4] / "docs" / "goals" / "S-1" / "plan.md"
S2_PLAN = REAL_PLAN.parents[1] / "S-2" / "plan.md"
PLAN = "docs/goals/F-9/plan.md"
SPEC_PATH, DESIGN_PATH = "docs/goals/F-9/spec.md", "docs/goals/F-9/design.md"
# Assembled so this file does not itself add the marker that row 5 rejects.
SKIP_DECORATOR = "    @unittest." + "skip('later')\n"


class ParseTest(unittest.TestCase):
    def test_parses_this_repositorys_s1_plan(self):
        plan = goal.parse_plan(REAL_PLAN.read_text())
        self.assertEqual(sorted(plan["tasks"], key=lambda t: int(t[1:])), [f"T{n}" for n in range(1, 10)])
        self.assertEqual(plan["milestones"], {
            "M1": {"tasks": ["T1", "T2", "T3", "T4", "T5"], "e2e": "install/tests/e2e_install.sh"},
            "M2": {"tasks": ["T6", "T7", "T8", "T9"],
                   "e2e": "install/skills/execution-methodology/tests/e2e_run.sh"}})
        self.assertEqual(plan["meta"]["protected"], ["docs/decisions/decisions.md#D1-D19"])
        self.assertEqual(plan["meta"]["full_gate"], "cd install && ./install.sh --dry-run && ./verify.sh")
        self.assertIn("install/README.md", plan["tasks"]["T2"]["writes"])
        self.assertIn("install/tests/test_install.py", plan["tasks"]["T2"]["tests-may-change"])
        self.assertEqual(goal.lint(type("C", (), {"plan": plan})()), [])

    def test_parses_this_repositorys_s2_plan(self):
        plan = goal.parse_plan(S2_PLAN.read_text())
        self.assertEqual(sorted(plan["tasks"], key=lambda t: int(t[1:])), [f"T{n}" for n in range(1, 12)])
        self.assertEqual(sorted(plan["milestones"]), ["M1", "M2"])
        self.assertEqual([t for t, task in plan["tasks"].items() if not task["reads"]], [])
        self.assertIn("docs/goals/S-2/spec.md", plan["tasks"]["T2"]["reads"])
        self.assertEqual(goal.lint(goal.find_ctx(goal="S-2", cwd=S2_PLAN.parent)), [])

    def test_flow_values(self):
        self.assertEqual(goal.flow('{tasks: [T1, T2], e2e: "a, b: c"}'), {"tasks": ["T1", "T2"], "e2e": "a, b: c"})
        self.assertEqual(goal.flow("[none]"), ["none"])

    def test_quoted_command_round_trip(self):
        intended = 'true "ignored" && false'
        text = (plan_text().replace(f"gate: {FULL} -q", r'gate: "true \"ignored\" && false"')
                .replace(f'M1: {{tasks: [T1, T2], e2e: "{E2E}"}}',
                         r'M1: {tasks: [T1, T2], e2e: "true \"ignored\" && false"}'))
        plan = goal.parse_plan(text)
        self.assertEqual(plan["meta"]["gate"], intended)
        self.assertEqual(plan["milestones"]["M1"]["e2e"], intended)
        self.assertEqual(plan["milestones"]["M2"]["e2e"], E2E)
        self.assertEqual(goal.flow(r'"a \\ b"'), "a \\ b")
        self.assertEqual(goal.flow("'it''s'"), "it's")
        self.assertEqual(subprocess.run(intended, shell=True).returncode, 1)

    def test_rejects_unconsumed_and_unterminated_flow_values(self):
        for bad in ('"true" && false', "[T1, T2", '{tasks: [T1, T2], e2e: "x"', '{tasks: [T1], e2e: "x" junk}',
                    "[T1] tail"):
            with self.assertRaises(ValueError, msg=bad):
                goal.flow(bad)
        text = (plan_text().replace(f"gate: {FULL} -q", 'gate: "true" && false')
                .replace(f'M1: {{tasks: [T1, T2], e2e: "{E2E}"}}', 'M1: {tasks: [T1, T2], e2e: "true" && false}')
                .replace(f'M2: {{tasks: [T3], e2e: "{E2E}"}}', "M2: {tasks: [T3]"))
        plan = goal.parse_plan(text)
        self.assertNotIn("gate", plan["meta"])
        self.assertEqual(plan["milestones"]["M1"], {"tasks": [], "e2e": ""})
        errs = goal.lint(type("C", (), {"plan": plan})())
        for n in (4, 7, 8):
            self.assertTrue(any(e.startswith(f"line {n}: ") for e in errs), (n, errs))


class RepoCase(unittest.TestCase):
    plan = None

    def setUp(self):
        self.repo = Repo(self.plan)
        self.addCleanup(self.repo.cleanup)

    def done(self):
        res = self.repo.goal("done")
        return res.returncode, {line.split(":")[0].split(" ok")[0]: line for line in res.stdout.splitlines()
                                if line.startswith("row ")}, res

    def assertRow(self, n, text=None):
        code, rows, res = self.done()
        self.assertEqual(code, 1, res.stdout + res.stderr)
        self.assertNotIn("ok", rows[f"row {n}"].split(":")[0], res.stdout)
        if text:
            self.assertIn(text, rows[f"row {n}"], res.stdout)

    def assertRowOk(self, n):
        _code, rows, res = self.done()
        self.assertEqual(rows[f"row {n}"], f"row {n} ok", res.stdout + res.stderr)

    def fix(self, path, text, subject):
        self.repo.write(path, text)
        return self.repo.commit(subject)


class PortfolioTest(RepoCase):
    def test_invalid_touches_marks_root_unavailable(self):
        for value in ("[unknown]", "[data, unknown]", "{bad: input}", "[[auth]]"):
            with self.subTest(touches=value):
                bad = Repo(plan_text(v71=True).replace("[interface]", value), V71_FILES)
                self.addCleanup(bad.cleanup)
                self.assertNotEqual(bad.goal("lint").returncode, 0)
                res = bad.goal("portfolio", str(bad.dir), str(self.repo.dir))
                self.assertEqual((res.returncode, res.stderr), (1, ""), res.stdout + res.stderr)
                invalid, good = json.loads(res.stdout)
                self.assertEqual(invalid, {"slot": 1, "state": "unavailable", "goals": []})
                self.assertEqual(good["goals"][0]["action"], "build")
                self.assertEqual(bad.goal("launch", "--goal", "F-9", "--milestone", "M1").returncode, 2)

    def test_empty_root_does_not_select_cwd(self):
        res = self.repo.goal("portfolio", "", ".")
        self.assertEqual((res.returncode, res.stderr), (1, ""), res.stdout + res.stderr)
        empty, explicit = json.loads(res.stdout)
        self.assertEqual(empty, {"slot": 1, "state": "unavailable", "goals": []})
        self.assertEqual((explicit["slot"], explicit["state"]), (2, "ok"))
        self.assertEqual(explicit["goals"][0]["goal"], "F-9")

    def test_mismatched_bracket_preserves_other_roots(self):
        bad = Repo(plan_text().replace("[none]", "[none}"))
        self.addCleanup(bad.cleanup)
        res = subprocess.run([sys.executable, str(GOAL), "portfolio", str(bad.dir), str(self.repo.dir)],
                             env=env(), capture_output=True, text=True, timeout=5)
        self.assertEqual((res.returncode, res.stderr), (1, ""), res.stdout + res.stderr)
        unavailable, healthy = json.loads(res.stdout)
        self.assertEqual(unavailable, {"slot": 1, "state": "unavailable", "goals": []})
        self.assertEqual(healthy["goals"][0]["ready"], ["T1", "T2"])
        for malformed in ("[}", "[none}", "{a: [1}}", "{a: 1]"):
            with self.assertRaises(ValueError, msg=malformed):
                goal.flow(malformed)

    def test_portfolio_keeps_roots_independent(self):
        other = Repo()
        self.addCleanup(other.cleanup)
        other.git("tag", "-d", "goal/F-9/approved")
        other.git("branch", "goal/F-9/approved")  # a branch grants no approval
        self.repo.git("branch", "goal/F-9/M1")  # only a local tag closes a milestone
        self.repo.write("docs/goals/A-1/plan.md", plan_text().replace("F-9", "A-1"))
        self.repo.write("docs/goals/Z-1/plan.md", plan_text().replace("F-9", "Z-1"))
        self.repo.commit("F-9: several goals")
        for mid in ("M1", "M2"):
            self.repo.git("tag", f"goal/Z-1/{mid}")
        self.repo.tick("T1")
        self.repo.git("add", PLAN)
        self.repo.write(PLAN, "dirty malformed plan; never use this")
        self.repo.write("docs/goals/LOCAL/plan.md", "untracked plan")
        self.repo.write("emit.py", "raise RuntimeError('portfolio must not execute project code')\n")
        before = self.repo.git("status", "--porcelain", "--untracked-files=all")
        index = self.repo.git("write-tree")
        missing = other.dir / "missing"
        res = self.repo.goal("portfolio", str(other.dir), str(missing), str(self.repo.dir))
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertEqual(res.stderr, "")
        build = {"goal": "F-9", "milestone": "M1", "approval": "valid", "action": "build",
                 "ready": ["T1", "T2"], "parked": []}
        self.assertEqual(json.loads(res.stdout), [
            {"slot": 1, "state": "ok", "goals": [{**build, "approval": "absent", "action": "approve", "ready": []}]},
            {"slot": 2, "state": "unavailable", "goals": []},
            {"slot": 3, "state": "ok", "goals": [
                {**build, "goal": "A-1", "approval": "absent", "action": "approve", "ready": []}, build]}])
        self.assertNotIn(str(self.repo.dir), res.stdout + res.stderr)
        self.assertNotIn(str(other.dir), res.stdout + res.stderr)
        for text in ("alpha", "unittest", "dirty", "LOCAL"):
            self.assertNotIn(text, res.stdout)
        self.assertEqual(self.repo.git("status", "--porcelain", "--untracked-files=all"), before)
        self.assertEqual(self.repo.git("write-tree"), index)
        self.assertFalse(self.repo.path(".runs").exists())
        self.assertFalse(other.path(".runs").exists())

        dependency = plan_text().replace("tests-may-change: tests/test_a.py\n",
                                          "tests-may-change: tests/test_a.py\nneeds: T1\n")
        cases = (
            ("ready dependency", dependency.replace("[ ] T1", "[x] T1"), "valid", (), "build", ["T2"], []),
            ("parked dependency", dependency.replace("[ ] T1", "[!] T1"), "valid", (), "resolve", [], ["T1"]),
            ("absent blocked", dependency.replace("[ ] T1", "[!] T1"), "absent", (), "resolve", [], ["T1"]),
            ("parked independent", plan_text().replace("[ ] T1", "[!] T1"), "valid", (), "build", ["T2"], ["T1"]),
            ("unknown dependency", dependency.replace("needs: T1", "needs: T99"), "valid", (), "resolve", [], []),
            ("absent and unknown", dependency.replace("needs: T1", "needs: T99"), "absent", (), "resolve", [], []),
            ("non-earlier dependency", dependency.replace("needs: T1", "needs: T3"), "valid", (), "resolve", [], []),
            ("self dependency", dependency.replace("needs: T1", "needs: T2"), "valid", (), "resolve", [], []),
            ("divergent approval", plan_text(), "divergent", (), "resolve", [], []),
            ("close", plan_text().replace("[ ] T1", "[x] T1").replace("[ ] T2", "[!] T2"),
             "valid", (), "close", [], ["T2"]),
            ("absent close", plan_text().replace("[ ] T1", "[x] T1").replace("[ ] T2", "[x] T2"),
             "absent", (), "approve", [], []),
            ("tagged milestone", plan_text(), "valid", ("M1",), "build", ["T3"], []),
            ("completed goal", plan_text(), "valid", ("M1", "M2"), None, [], []),
        )
        for name, plan, approval, tagged, action, ready, parked in cases:
            with self.subTest(name=name):
                repo = Repo(plan)
                self.addCleanup(repo.cleanup)
                if approval == "absent":
                    repo.git("tag", "-d", "goal/F-9/approved")
                elif approval == "divergent":
                    side = repo.git("commit-tree", "HEAD^{tree}", "-p", "HEAD", "-m", "side approval")
                    repo.git("tag", "-f", "goal/F-9/approved", side)
                for mid in tagged:
                    repo.git("tag", f"goal/F-9/{mid}")
                res = repo.goal("portfolio", str(repo.dir))
                self.assertEqual((res.returncode, res.stderr), (0, ""), res.stdout + res.stderr)
                expected = {**build, "approval": approval, "action": action, "ready": ready, "parked": parked,
                            "milestone": "M2" if tagged else "M1"}
                self.assertEqual(json.loads(res.stdout), [
                    {"slot": 1, "state": "ok" if action else "idle", "goals": [expected] if action else []}])
                self.assertFalse(repo.path(".runs").exists())

        for field, value in (("goal: F-9", "goal: F-10"),
                             ("goal: F-9", "goal: /private/fixture"),
                             ("goal: F-9", "goal: task prose"),
                             ("goal: F-9", "goal: F-9^{tree}"),
                             ("M1:", "../fixture:"),
                             ("M1:", "task prose:"),
                             ("M1:", "M1^{tree}:")):
            with self.subTest(identifier=value):
                repo = Repo(plan=plan_text().replace(field, value))
                self.addCleanup(repo.cleanup)
                res = repo.goal("portfolio", str(repo.dir), str(other.dir))
                self.assertEqual((res.returncode, res.stderr), (1, ""), res.stdout + res.stderr)
                rows = json.loads(res.stdout)
                self.assertEqual(rows[0], {"slot": 1, "state": "unavailable", "goals": []})
                self.assertEqual(rows[1]["goals"][0]["approval"], "absent")
                self.assertNotIn(value.split(": ", 1)[-1].removesuffix(":"), res.stdout)

        overrides = {"GIT_DIR": str(self.repo.dir / ".git"), "GIT_WORK_TREE": str(self.repo.dir),
                     "GIT_COMMON_DIR": str(self.repo.dir / ".git"),
                     "GIT_INDEX_FILE": str(self.repo.dir / ".git/index"),
                     "GIT_OBJECT_DIRECTORY": str(self.repo.dir / ".git/objects"),
                     "GIT_ALTERNATE_OBJECT_DIRECTORIES": str(self.repo.dir / ".git/objects"),
                     "GIT_NAMESPACE": "elsewhere", "GIT_CONFIG_COUNT": "1",
                     "GIT_CONFIG_KEY_0": "core.worktree", "GIT_CONFIG_VALUE_0": str(self.repo.dir)}
        res = other.goal("portfolio", str(other.dir), str(self.repo.dir), **overrides)
        self.assertEqual((res.returncode, res.stderr), (0, ""), res.stdout + res.stderr)
        rows = json.loads(res.stdout)
        self.assertEqual(rows[0]["goals"][0]["approval"], "absent")
        self.assertEqual([g["goal"] for g in rows[1]["goals"]], ["A-1", "F-9"])
        self.assertEqual(rows[1]["goals"][1]["approval"], "valid")

        # Run outside a checkout, with unavailable inputs before and after a good root.
        plain = Path(tempfile.mkdtemp(prefix="portfolio-"))
        self.addCleanup(shutil.rmtree, plain, True)
        legacy = Repo(files={goal.RUNTIME_PIN: "{}"})
        malformed = Repo(plan="not a plan")
        bad_shape = Repo(plan=plan_text().replace("milestones:\n", "milestones: [broken]\n"))
        for repo in (legacy, malformed, bad_shape):
            self.addCleanup(repo.cleanup)
        roots = (plain, other.path("tests"), legacy.dir, malformed.dir, bad_shape.dir, other.dir, other.path(PLAN))
        res = subprocess.run([sys.executable, str(GOAL), "portfolio", *map(str, roots)], cwd=plain,
                             env=env(), capture_output=True, text=True, timeout=120)
        self.assertEqual((res.returncode, res.stderr), (1, ""), res.stdout + res.stderr)
        records = json.loads(res.stdout)
        self.assertEqual([r["slot"] for r in records], list(range(1, len(roots) + 1)))
        self.assertEqual([r["state"] for r in records], ["unavailable"] * 5 + ["ok", "unavailable"])
        for root in roots:
            self.assertNotIn(str(root), res.stdout + res.stderr)


class LintTest(RepoCase):
    plan = (plan_text().replace("  M2: {tasks: [T3], e2e: \"" + E2E + "\"}", "  M2: {tasks: [T9]}")
            .replace("touches: [none]\n", "").replace("writes: src/c/**", "writes: docs/**"))

    def test_lint_names_each_planted_defect(self):
        self.repo.edit(PLAN, "writes: src/a/**, tests/**\n", "")
        res = self.repo.goal("lint")
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        for text in ("T3: in no milestone", "M2: names missing task T9", "M2: no e2e", "T1: no writes",
                     "frontmatter: touches is missing", "T3: writes intersect protected"):
            self.assertIn(text, res.stdout)

    def test_the_fixture_plan_lints_clean(self):
        self.repo.write(PLAN, plan_text())
        self.assertEqual(self.repo.goal("lint").returncode, 0)


class TaskFieldTest(RepoCase):
    """Task gate: and needs: lines: next, resume, the lint warnings and the approval page's Gate column."""
    plan = (plan_text().replace("tasks: [T1, T2]", "tasks: [T1, T2, T3]").replace("tasks: [T3]", "tasks: []")
            .replace("writes: src/c/**\n", "writes: src/c/**\nneeds: T1\n"))

    def test_next_lists_every_ready_task(self):
        res = self.repo.goal("next")
        self.assertEqual((res.returncode, res.stdout), (0, "T1 — alpha\nT2 — beta\n"), res.stderr)
        self.repo.tick("T1")
        res = self.repo.goal("next")
        self.assertEqual((res.returncode, res.stdout), (0, "T2 — beta\nT3 — gamma\n"), res.stderr)

    def test_resume_reports_blocked_dependencies_without_suggesting_close(self):
        self.repo.write(PLAN, plan_text().replace("tests-may-change: tests/test_a.py\n",
                                                  "tests-may-change: tests/test_a.py\nneeds: T1\n"))
        self.repo.tick("T1", "!")
        res = self.repo.goal("next")
        self.assertEqual((res.returncode, res.stdout), (1, "no ready task: T2 needs T1 (parked)\n"), res.stderr)
        res = self.repo.goal("resume")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("Next: no ready task; T2 needs T1 (parked).", res.stdout)
        self.assertNotIn("close the milestone", res.stdout)

    def test_resume_points_to_the_close_at_done(self):
        # S-18, AC1: DONE starts the close, it does not end the chief's work.
        res = self.repo.goal("resume")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("close by references/close.md", res.stdout)
        self.assertNotIn("Stop when", res.stdout)

    def test_a_task_gate_is_parsed_and_shown(self):
        cmd = "python3 -m unittest -k 'a, b' tests/test_a.py # focused"
        self.repo.edit(PLAN, "writes: src/b/**, tests/**\n", f"writes: src/b/**, tests/**\ngate: {cmd}\n")
        plan = goal.parse_plan(self.repo.read(PLAN))
        self.assertEqual((plan["tasks"]["T2"]["gate"], plan["tasks"]["T1"]["gate"]), (cmd, ""))
        self.assertEqual((plan["tasks"]["T3"]["needs"], plan["tasks"]["T2"]["needs"]), (["T1"], []))
        self.assertEqual(self.repo.goal("next").stdout, f"T1 — alpha\nT2 — beta · gate: {cmd}\n")
        self.assertEqual(self.repo.goal("packet", "--approval").returncode, 0)
        page = self.repo.read(".runs/F-9/approval.html")
        self.assertIn("<th>Gate</th>", page)
        self.assertRegex(page, rf"<tr><td>T2 [^\n]*<td>{re.escape(html.escape(cmd))}</td>")
        self.assertRegex(page, r"<tr><td>T1 [^\n]*<td>plan gate</td>")

    def test_needs_and_overlap_warn_without_failing(self):
        self.repo.write(PLAN, plan_text().replace("writes: src/a/**, tests/**\n", "writes: src/a/**, tests/**\nneeds: T9\n")
                        .replace("tests-may-change: tests/test_a.py\n", "tests-may-change: tests/test_a.py\nneeds: T3\n"))
        res = self.repo.goal("lint")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        for text in ("lint: warning: T1 needs T9, which is not an earlier task",
                     "lint: warning: T2 needs T3, which is not an earlier task",
                     "lint: warning: T1 and T2 overlap in writes and neither needs the other"):
            self.assertIn(text, res.stdout)
        self.assertTrue(res.stdout.splitlines()[-1].startswith("lint: PASS"), res.stdout)
        self.repo.edit(PLAN, "needs: T9", "needs: T2")
        self.repo.edit(PLAN, "needs: T3", "needs: T1")  # a cycle: T1 needs T2, T2 needs T1
        res = self.repo.goal("lint")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("lint: warning: T1 needs T2, which is not an earlier task", res.stdout)
        self.assertNotIn("T2 needs T1", res.stdout)
        self.assertNotIn("overlap", res.stdout)

    def test_slow_default_gate_warns(self):
        self.assertNotIn("has no gate line", self.repo.goal("lint").stdout)
        check = {"label": "check", "command": f"{FULL} -q", "tree": self.repo.tree(), "duration_s": 700,
                 "verdict": "PASS", "finished_at": "2026-01-01T00:00:00Z"}
        jsonl(self.repo.path(".runs/F-9/checks.jsonl"), [{**check, "duration_s": 10}, check,
                                                         {**check, "command": "other", "duration_s": 5}])
        self.repo.edit(PLAN, "writes: src/c/**\n", "writes: src/c/**\ngate: make gamma\n")
        res = self.repo.goal("lint")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        for tid in ("T1", "T2"):
            self.assertIn(f"lint: warning: {tid} has no gate line and the plan gate's last check took 700 s "
                          "(budget 600 s)", res.stdout)
        self.assertNotIn("T3 has no gate line", res.stdout)


MAP_PATH = "docs/goals/modules.json"
MODULES = {"replaces": "cd tests && ./verify.sh", "modules": {
    "a": {"paths": ["src/a/**", "tests/test_a.py"], "test": "python3 -m unittest tests.test_a"},
    "b": {"paths": ["src/b/**", "tests/test_b_*.py"], "needs": ["a"], "test": "python3 -m unittest tests.test_b_start"},
    "c": {"paths": ["src/c/**"], "test": "python3 -m unittest tests.test_c"},
    "checks": {"paths": ["emit.py"], "test": "python3 emit.py", "count": "none"}},
    "shared": ["docs/**", ".gitignore", "tests/test_e2e*.py"]}


class ModuleMapTest(RepoCase):
    """docs/goals/modules.json: lint, the derived task gate in next and on the approval page, full_gate: modules."""
    plan = (plan_text().replace("tasks: [T1, T2]", "tasks: [T1, T2, T3]").replace("tasks: [T3]", "tasks: []")
            .replace("writes: src/a/**, tests/**", "writes: src/a/**"))

    def setUp(self):
        self.repo = Repo(self.plan, files={MAP_PATH: json.dumps(MODULES, indent=1)})
        self.addCleanup(self.repo.cleanup)

    def write_map(self, m):
        self.repo.write(MAP_PATH, json.dumps(m, indent=1))

    def test_lint_fails_on_a_broken_map_and_warns_about_unmapped_files(self):
        res = self.repo.goal("lint")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertNotIn("modules.json", res.stdout)
        self.repo.write("tools/x.py", "X = 1\n")
        self.repo.write("tools/y.py", "Y = 1\n")
        self.repo.commit("tools nobody maps")
        res = self.repo.goal("lint")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("lint: warning: modules.json: 2 tracked file(s) no module covers, first tools/x.py\n", res.stdout)
        mods = json.loads(json.dumps(MODULES["modules"]))
        mods["a"]["needs"], mods["c"]["needs"] = ["z", "b"], ["c"]
        mods["c"]["paths"], mods["c"]["test"], mods["checks"]["test"] = [], "", mods["b"]["test"]
        self.write_map({**MODULES, "modules": mods})
        res = self.repo.goal("lint")
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        for text in ("module a needs z, which is not a module", "modules needs cycle: a -> b -> a",
                     "modules needs cycle: c -> c", "module c has no test command", "module c has no paths",
                     "modules b and checks share one test command"):
            self.assertIn(f"lint: modules.json: {text}\n", res.stdout)
        self.repo.write(MAP_PATH, "{not json")
        res = self.repo.goal("lint")
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("lint: modules.json: not valid JSON", res.stdout)

    def test_next_and_approval_show_the_derived_gate(self):
        res = self.repo.goal("next")
        self.assertEqual((res.returncode, res.stdout), (0, "T1 — alpha · gate: modules: a, b\n"
                                                           "T2 — beta · gate: modules: a, b, c, checks\n"
                                                           "T3 — gamma · gate: modules: c\n"), res.stderr)
        self.assertEqual(self.repo.goal("packet", "--approval").returncode, 0)
        page = self.repo.read(".runs/F-9/approval.html")
        self.assertRegex(page, r"<tr><td>T1 [^\n]*<td>modules: a, b</td>")
        self.assertRegex(page, r"<tr><td>T3 [^\n]*<td>modules: c</td>")
        self.assertNotIn("plan gate", page)
        check = {"label": "check", "command": f"{FULL} -q", "tree": self.repo.tree(), "duration_s": 700,
                 "verdict": "PASS", "finished_at": "2026-01-01T00:00:00Z"}
        jsonl(self.repo.path(".runs/F-9/checks.jsonl"), [check])
        self.assertNotIn("has no gate line", self.repo.goal("lint").stdout)
        self.repo.path(MAP_PATH).unlink()
        self.assertEqual(self.repo.goal("next").stdout, "T1 — alpha\nT2 — beta\nT3 — gamma\n")
        self.assertIn("lint: warning: T3 has no gate line", self.repo.goal("lint").stdout)

    def test_a_gate_line_overrides_the_map(self):
        self.repo.edit(PLAN, "writes: src/c/**\n", "writes: src/c/**\ngate: make gamma\n")
        self.assertEqual(self.repo.goal("next").stdout.splitlines()[2], "T3 — gamma · gate: make gamma")
        self.assertEqual(self.repo.goal("packet", "--approval").returncode, 0)
        self.assertRegex(self.repo.read(".runs/F-9/approval.html"), r"<tr><td>T3 [^\n]*<td>make gamma</td>")

    def test_full_gate_modules_needs_replaces_and_a_non_test_module(self):
        bare = {**MODULES, "modules": {k: v for k, v in MODULES["modules"].items() if k != "checks"}}
        del bare["replaces"]
        self.write_map(bare)
        self.assertEqual(self.repo.goal("lint").returncode, 0)
        self.repo.edit(PLAN, f"full_gate: {FULL}\n", "full_gate: modules\n")
        res = self.repo.goal("lint")
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("lint: full_gate: modules needs the map to name the command it replaces\n", res.stdout)
        self.assertIn("lint: full_gate: modules needs a count-none module for the non-test checks\n", res.stdout)
        self.write_map(MODULES)
        res = self.repo.goal("lint")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertNotIn("full_gate", res.stdout)

    def test_approval_page_lists_every_module_under_the_replaced_command(self):
        self.assertEqual(self.repo.goal("packet", "--approval").returncode, 0)
        self.assertNotIn("Full gate", self.repo.read(".runs/F-9/approval.html"))
        self.repo.edit(PLAN, f"full_gate: {FULL}\n", "full_gate: modules\n")
        self.assertEqual(self.repo.goal("packet", "--approval").returncode, 0)
        page = self.repo.read(".runs/F-9/approval.html")
        self.assertIn("<p>Check that every non-test check the replaced command runs is run by a module.</p>", page)
        self.assertIn("<caption>cd tests &amp;&amp; ./verify.sh</caption>", page)
        self.assertNotIn("&& ./verify.sh", page)
        for name, spec in MODULES["modules"].items():
            kind = "non-test checks" if spec.get("count") == "none" else "tests"
            self.assertIn(f"<tr><td>{name}</td><td>{html.escape(spec['test'])}</td><td>{kind}</td></tr>", page)


class ModuleRowTest(RepoCase):
    """full_gate: modules at done row 7, the approved map at row 4, retried modules in the packet; receipts written directly."""
    plan = plan_text().replace(f"full_gate: {FULL}\n", "full_gate: modules\n")

    def setUp(self):
        self.repo = Repo(self.plan, files={MAP_PATH: json.dumps(MODULES, indent=1)})
        self.addCleanup(self.repo.cleanup)
        self.repo.close()

    def plant(self, name, verdict="PASS", **extra):
        tree = self.repo.tree()
        path = receipt_path(self.repo.dir, "F-9", tree, module_key(name, MODULES["modules"][name]))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({"tree": tree, "name": "module", "module": name, "verdict": verdict,
                                    "command": MODULES["modules"][name]["test"], **extra}))

    def test_module_receipts_satisfy_row_7_for_full_gate_modules(self):
        self.assertRow(7, f"no PASS module receipt for a on tree {self.repo.tree()[:10]}")
        for name in MODULES["modules"]:
            self.plant(name)
        code, rows, res = self.done()
        self.assertEqual(code, 0, res.stdout + res.stderr)
        self.assertEqual(rows["row 7"], "row 7 ok")
        self.plant("b", "FAIL")
        self.assertRow(7, f"no PASS module receipt for b on tree {self.repo.tree()[:10]}")

    def test_row_7_names_a_missing_module_or_an_unmapped_file(self):
        for name in ("a", "b", "checks"):
            self.plant(name)
        self.assertRow(7, f"no PASS module receipt for c on tree {self.repo.tree()[:10]}")
        self.plant("c", module="a")  # a receipt naming another module does not count
        self.assertRow(7, "no PASS module receipt for c")
        self.fix("tools/x.py", "X = 1\n", "[T1] a tool nobody maps")
        for name in MODULES["modules"]:
            self.plant(name)
        self.assertRow(7, "1 tracked file(s) no module covers, first tools/x.py")

    def test_unapproved_map_change_fails_row_4(self):
        self.assertRowOk(4)
        mods = {**MODULES["modules"], "a": {**MODULES["modules"]["a"], "paths": ["src/**"]}}
        sha = self.fix(MAP_PATH, json.dumps({**MODULES, "modules": mods}, indent=1), "[T1] alpha remaps itself")
        self.assertRow(4, f"{sha[:10]} [T1] changes protected {MAP_PATH}")
        self.repo.edit(PLAN, "writes: src/c/**", f"writes: src/c/**, {MAP_PATH}")
        self.assertIn("lint: T3: writes intersect protected\n", self.repo.goal("lint").stdout)

    def test_an_approved_literal_map_write_lets_the_goal_maintain_the_map(self):
        broad = "docs/goals/**"
        cases = (
            ("approved owner", MAP_PATH, MAP_PATH, "T1", "", True, True, True),
            ("non-owner", "src/a/**", "src/a/**", "T1", "", True, True, False),
            ("later exact widening", broad, MAP_PATH, "T1", "", True, True, False),
            ("broad only", broad, broad, "T1", "", True, True, False),
            ("explicit exact", MAP_PATH, MAP_PATH, "T1", MAP_PATH, True, True, False),
            ("explicit glob", MAP_PATH, MAP_PATH, "T1", broad, True, True, False),
            ("explicit section", MAP_PATH, MAP_PATH, "T1", MAP_PATH + "#missing", True, True, False),
            ("removed approved protection", MAP_PATH, MAP_PATH, "T1", MAP_PATH, True, True, False),
            ("owner widened to a glob", MAP_PATH, "docs/goals/*.json", "T1", "", True, True, True),
            ("another task widened to the map", MAP_PATH, MAP_PATH, "T2", "", True, True, True),
            ("before approval", MAP_PATH, MAP_PATH, "T1", "", False, True, True),
            ("no approval explicit", MAP_PATH, MAP_PATH, "T1", MAP_PATH, False, True, False),
            ("initial map creation", MAP_PATH, MAP_PATH, "T1", "", True, False, True),
            ("no approved map explicit", MAP_PATH, MAP_PATH, "T1", MAP_PATH, True, False, False),
        )
        for name, approved, current, tid, explicit, tagged, mapped, allowed in cases:
            with self.subTest(name=name):
                plan = plan_text(v71=True).replace("writes: src/a/**, tests/**", f"writes: {approved}")
                if explicit:
                    plan = plan.replace("protected: [docs/design.md]", f"protected: [docs/design.md, {explicit}]")
                repo = Repo(plan, files={**V71_FILES, **({MAP_PATH: json.dumps(MODULES)} if mapped else {})})
                self.addCleanup(repo.cleanup)
                base = repo.git("rev-parse", "HEAD")
                if not tagged:
                    repo.git("tag", "-d", "goal/F-9/approved")
                if name == "removed approved protection":
                    repo.edit(PLAN, f"protected: [docs/design.md, {MAP_PATH}]", "protected: [docs/design.md]")
                repo.edit(PLAN, f"writes: {approved}\n", f"writes: {current}\n")
                if tid == "T2":
                    repo.edit(PLAN, "writes: src/b/**, tests/**", f"writes: {MAP_PATH}")
                if repo.read(PLAN) != plan:
                    repo.edit(PLAN, "## Decisions\n", "## Decisions\n\n- Adjust task writes.\n")
                    repo.commit("F-9: adjust task writes")
                lint = repo.goal("lint")
                task_writes = MAP_PATH if tid == "T2" else current
                lint_blocked = not allowed and task_writes != "src/a/**"
                self.assertEqual(lint.returncode, int(lint_blocked), lint.stdout + lint.stderr)
                if lint_blocked:
                    self.assertIn(f"lint: {tid}: writes intersect protected\n", lint.stdout)
                repo.write(MAP_PATH, json.dumps({**MODULES, "shared": [*MODULES["shared"], "tools/**"]}))
                sha = repo.commit(f"[{tid}] update module map")
                ctx = goal.find_ctx(cwd=repo.dir)
                findings = goal.commit_findings(ctx, base)[4]
                protected = f"{sha[:10]} [{tid}] changes protected {explicit or MAP_PATH}"
                self.assertEqual(protected in findings, not allowed, findings)
                self.assertEqual("a writes glob at HEAD intersects protected" in findings, lint_blocked, findings)
                if allowed:
                    self.assertEqual(findings, [])
                if tagged:
                    res = repo.goal("done")
                    self.assertIn("row 4 ok\n" if allowed else protected, res.stdout, res.stdout + res.stderr)

        # Separate serial tasks may each name the map in the approved plan.
        plan = (plan_text().replace("writes: src/a/**, tests/**", f"writes: {MAP_PATH}")
                .replace("writes: src/b/**, tests/**", f"writes: {MAP_PATH}\nneeds: T1"))
        repo = Repo(plan, files={MAP_PATH: json.dumps(MODULES)})
        self.addCleanup(repo.cleanup)
        for tid in ("T1", "T2"):
            self.assertEqual(repo.goal("lint").returncode, 0)
            repo.write(MAP_PATH, json.dumps({**MODULES, "shared": [*MODULES["shared"], f"tools/{tid}/**"]}))
            repo.commit(f"[{tid}] update module map")
            res = repo.goal("done")
            self.assertIn("row 4 ok\n", res.stdout, res.stdout + res.stderr)

    def test_a_maintained_map_may_grow_but_never_shrink(self):
        plan = plan_text().replace("writes: src/a/**, tests/**", f"writes: {MAP_PATH}")
        grown = {**MODULES, "modules": {**MODULES["modules"],
                                        "a": {**MODULES["modules"]["a"], "paths": [*MODULES["modules"]["a"]["paths"], "src/a2/**"]},
                                        "d": {"paths": ["src/d/**"], "test": "python3 -m unittest tests.test_d"}}}
        mods = MODULES["modules"]
        cases = (
            ("removes module c", {**MODULES, "modules": {k: v for k, v in mods.items() if k != "c"}}),
            ("removes paths tests/test_a.py from a", {**MODULES, "modules": {**mods, "a": {**mods["a"], "paths": ["src/a/**"]}}}),
            ("removes needs a from b", {**MODULES, "modules": {**mods, "b": {k: v for k, v in mods["b"].items() if k != "needs"}}}),
            ("changes c's test", {**MODULES, "modules": {**mods, "c": {**mods["c"], "test": "true"}}}),
            ("changes checks's count", {**MODULES, "modules": {**mods, "checks": {k: v for k, v in mods["checks"].items() if k != "count"}}}),
            ("removes shared .gitignore", {**MODULES, "shared": [g for g in MODULES["shared"] if g != ".gitignore"]}),
        )
        wider = {**MODULES, "modules": {**mods, "a": {**mods["a"], "paths": ["src/**", "tests/test_a.py"]}},
                 "shared": ["**/.gitignore", "docs/**", "tests/test_e2e*.py"], "replaces": "true"}
        for what, shrunk in (("", grown), ("", wider), *cases):
            with self.subTest(what=what or "grows"):
                repo = Repo(plan, files={MAP_PATH: json.dumps(MODULES)})
                self.addCleanup(repo.cleanup)
                repo.write(MAP_PATH, json.dumps(shrunk))
                repo.commit("[T1] maintain the module map")
                rows = goal.commit_findings(goal.find_ctx(cwd=repo.dir), repo.git("rev-parse", "goal/F-9/approved"))
                self.assertEqual(rows[4], [], rows)
                self.assertEqual(rows[5], [f"the module map at HEAD {what} since approval"] if what else [], rows)

    def maintained(self, files=None, modules=MODULES):
        plan = plan_text().replace("writes: src/a/**, tests/**", f"writes: {MAP_PATH}, src/**, tests/**")
        repo = Repo(plan, files={MAP_PATH: json.dumps(modules), **(files or {})})
        self.addCleanup(repo.cleanup)
        return repo

    def shrinks(self, repo):
        rows = goal.commit_findings(goal.find_ctx(cwd=repo.dir), repo.git("rev-parse", "goal/F-9/approved"))
        return [f for f in rows[5] if "module map" in f]

    def test_an_invalid_map_between_commits_cannot_hide_a_shrink(self):
        repo = self.maintained()
        repo.write(MAP_PATH, "[]")
        repo.commit("[T1] break the module map")
        repo.write(MAP_PATH, json.dumps({**MODULES, "modules": {k: v for k, v in MODULES["modules"].items() if k != "c"}}))
        repo.commit("[T1] restore it without c")
        self.assertEqual(self.shrinks(repo), ["the module map at HEAD removes module c since approval"])

    def test_a_map_left_invalid_at_head_is_named(self):
        repo = self.maintained()
        repo.write(MAP_PATH, "[]")
        repo.commit("[T1] break the module map")
        self.assertEqual(self.shrinks(repo), ["the module map at HEAD is not a valid map since approval"])

    def test_a_file_deleted_and_restored_cannot_hide_a_lost_path(self):
        repo = self.maintained()
        mods = MODULES["modules"]
        repo.git("rm", "-q", "tests/test_a.py")
        repo.write(MAP_PATH, json.dumps({**MODULES, "modules": {**mods, "a": {**mods["a"], "paths": ["src/a/**"]}}}))
        repo.commit("[T1] drop test_a and its path")
        repo.write("tests/test_a.py", "import unittest\n")
        repo.commit("[T1] restore test_a")
        self.assertEqual(self.shrinks(repo), ["the module map at HEAD removes paths tests/test_a.py from a since approval"])

    def test_a_non_ascii_tracked_path_is_judged_unquoted(self):
        modules = {**MODULES, "modules": {**MODULES["modules"], "u": {"paths": ["src/u/**"], "test": "true"}}}
        repo = self.maintained({"src/u/caf\u00e9.py": "X = 1\n"}, modules)
        repo.write(MAP_PATH, json.dumps({**modules, "modules": {**modules["modules"], "u": {"paths": [], "test": "true"}}}))
        repo.commit("[T1] drop u's path")
        self.assertEqual(self.shrinks(repo), ["the module map at HEAD removes paths src/u/** from u since approval"])

    def test_a_malformed_module_in_history_never_crashes_done(self):
        repo = self.maintained()
        repo.write(MAP_PATH, json.dumps({"modules": {"a": []}}))
        repo.commit("[T1] a malformed module")
        repo.write(MAP_PATH, json.dumps(MODULES))
        repo.commit("[T1] repair it")
        self.assertEqual(self.shrinks(repo), [])
        self.assertNotEqual(repo.goal("done").returncode, 2)

    def test_packet_lists_retried_modules_with_load_readings(self):
        self.repo.goal("packet")
        self.assertIn("\nRetried modules:\nnone\n", self.repo.read(".runs/F-9/packet.md"))
        failed = {"verdict": "FAIL", "module": "a", "started_at": "2026-10-13T09:00:00+00:00",
                  "load_before": 6.5, "load_peak": 11.25, "cpus": 8}
        self.plant("a", started_at="2026-10-13T09:05:00+00:00", load_before=1.5, load_peak=2.0, cpus=8,
                   retry_of=failed)
        self.plant("b")
        res = self.repo.goal("packet")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        packet = self.repo.read(".runs/F-9/packet.md")
        self.assertRegex(packet, r"\nReceipts:\n(\S+\.json\n)+\nRetried modules:\n"
                                 r"a: failed 2026-10-13T09:00:00\+00:00 \(load 6\.5/11\.25 on 8 cpus\), "
                                 r"retry PASS \(load 1\.5/2\.0\)\n\n")


    def test_packet_preserves_actual_retry_after_superseding_check(self):
        failed = {"verdict": "FAIL", "module": "a", "started_at": "2026-10-13T09:00:00+00:00",
                  "load_before": 6.5, "load_peak": 11.25, "cpus": 8}
        retry = {"verdict": "PASS", "module": "a", "started_at": "2026-10-13T09:05:00+00:00",
                 "load_before": 1.5, "load_peak": 2.0, "cpus": 8, "retry_of": failed}
        self.plant("a", "FAIL", started_at="2026-10-13T09:30:00+00:00", load_before=3.0, load_peak=4.0, cpus=8,
                   superseded=retry, retry_of=failed)
        res = self.repo.goal("packet")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("\nRetried modules:\n"
                      "a: failed 2026-10-13T09:00:00+00:00 (load 6.5/11.25 on 8 cpus), retry PASS (load 1.5/2.0), "
                      "later check FAIL (load 3.0/4.0)\n\n", self.repo.read(".runs/F-9/packet.md"))

    def test_packet_lists_receipts_completed_by_rerunning_failed_tests(self):
        self.assertIn("\nReran failed tests:\nnone\n", (self.repo.goal("packet"), self.repo.read(".runs/F-9/packet.md"))[1])
        tree = self.repo.tree()
        path = receipt_path(self.repo.dir, "F-9", tree, "make all")
        path.parent.mkdir(parents=True, exist_ok=True)
        attempt = {"verdict": "PASS", "command": "make one", "cause": "machine load", "load_before": 1.5, "load_peak": 2.0}
        path.write_text(json.dumps({"tree": tree, "name": "full_gate", "command": "make all", "verdict": "PASS",
                                    "executed": 40, "failed": 1, "load_before": 9.0, "load_peak": 30.5, "cpus": 8,
                                    "rerun_failed": {"failures": ["a.B.flaky"], "attempts": [attempt]}}))
        res = self.repo.goal("packet")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("\nReran failed tests:\n"
                      "full_gate: PASS, full run 40 run / 1 failed (load 9.0/30.5 on 8 cpus); failed tests a.B.flaky\n"
                      "  attempt 1: PASS · make one · cause: machine load (load 1.5/2.0)\n\n",
                      self.repo.read(".runs/F-9/packet.md"))

class DoneTest(RepoCase):
    def test_launch_does_not_execute_clean_filters(self):
        repo = Repo(files={".gitattributes": "src/a/*.py filter=record\n"})
        self.addCleanup(repo.cleanup)
        repo.close()
        marker = repo.path(".runs/filter-called")
        repo.write(".runs/filter.py", """import sys
from pathlib import Path
Path('.runs/filter-called').write_text('called')
if sys.argv[1] == 'clean':
    sys.stdout.buffer.write(sys.stdin.buffer.read())
else:
    def read_packets():
        data = b''
        while True:
            size = int(sys.stdin.buffer.read(4) or b'0000', 16)
            if not size:
                return data
            data += sys.stdin.buffer.read(size - 4)

    def send(*packets):
        for packet in packets:
            sys.stdout.buffer.write(f'{len(packet) + 4:04x}'.encode() + packet)
        sys.stdout.buffer.write(b'0000')
        sys.stdout.buffer.flush()

    read_packets()
    send(b'git-filter-server\\n', b'version=2\\n')
    read_packets()
    send(b'capability=clean\\n')
    while read_packets():
        content = read_packets()
        send(b'status=success\\n')
        send(content)
        send()
""")
        filtered = repo.path("src/a/x.py")
        original = filtered.read_bytes()
        for driver in ("clean", "process"):
            repo.git("config", "filter.record.clean", shlex.join([sys.executable, ".runs/filter.py", "clean"]))
            if driver == "process":
                repo.git("config", "filter.record.process", shlex.join([sys.executable, ".runs/filter.py", "process"]))
            repo.git("config", "filter.record.required", "true")
            for dirty in (False, True):
                with self.subTest(driver=driver, dirty=dirty):
                    filtered.write_bytes(original.replace(b"1", b"2") if dirty else original)
                    before = repo.git("status", "--porcelain", "--untracked-files=all")
                    self.assertEqual(before, "M src/a/x.py" if dirty else "")
                    self.assertTrue(marker.exists(), "ordinary status must exercise the configured filter")
                    marker.unlink()
                    stamp = filtered.stat()
                    os.utime(filtered, ns=(stamp.st_atime_ns, stamp.st_mtime_ns + 2_000_000_000))
                    index = repo.path(".git/index")
                    index_before = (index.read_bytes(), index.stat().st_mtime_ns)
                    snapshot = {p: (p.read_bytes(), p.stat().st_mtime_ns)
                                for p in repo.dir.rglob("*") if p.is_file() and ".git" not in p.parts}
                    res = repo.goal("launch", "--goal", "F-9", "--milestone", "M1")
                    self.assertEqual((res.returncode, res.stderr), (1, ""), res.stdout + res.stderr)
                    self.assertEqual(json.loads(res.stdout)["failed_rows"], [2] if dirty else [])
                    self.assertFalse(marker.exists(), "launch executed a Git filter")
                    self.assertEqual((index.read_bytes(), index.stat().st_mtime_ns), index_before)
                    self.assertEqual({p: (p.read_bytes(), p.stat().st_mtime_ns)
                                      for p in repo.dir.rglob("*") if p.is_file() and ".git" not in p.parts}, snapshot)
                    self.assertEqual(repo.git("status", "--porcelain", "--untracked-files=all"), before)
                    marker.unlink(missing_ok=True)
                    os.utime(filtered, ns=(stamp.st_atime_ns, stamp.st_mtime_ns + 4_000_000_000))
                    res = repo.goal("done", "--goal", "F-9", "--milestone", "M1")
                    self.assertEqual(res.returncode, int(dirty), res.stdout + res.stderr)
                    self.assertTrue(marker.exists(), "ordinary done must retain Git filter semantics")
                    marker.unlink()

    def test_factory_requires_exact_tag_refs(self):
        repo = self.repo
        repo.close()
        approval = "goal/F-9/approved"
        original = repo.git("rev-parse", approval)
        head = repo.git("rev-parse", "HEAD")
        record = {"version": 1, "goal": "F-9", "milestone": "M1", "head": head, "tree": repo.tree(),
                  "mode": "first", "risk": "ordinary",
                  **{key: "fixture" for key in ("target", "journey", "smoke", "observe", "stop", "contain", "recover")}}
        repo.write(".runs/F-9/launch-M1.json", json.dumps(record))
        repo.git("tag", "-d", approval)
        repo.git("branch", "refs/tags/" + approval, original)
        repo.git("branch", "refs/tags/goal/F-9/M1", head)
        def portfolio():
            res = repo.goal("portfolio", ".")
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            return json.loads(res.stdout)[0]["goals"][0]

        launch = ("launch", "--goal", "F-9", "--milestone", "M1")
        res = repo.goal(*launch)
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("approval", json.loads(res.stdout)["gaps"])
        entry = portfolio()
        self.assertEqual((entry["milestone"], entry["approval"], entry["action"]), ("M1", "absent", "approve"))

        repo.git("tag", "-a", approval, original, "-m", "annotated approval")
        self.assertEqual(portfolio()["approval"], "valid")
        res = repo.goal(*launch)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(json.loads(res.stdout)["status"], "prepared")
        repo.git("tag", "-a", "goal/F-9/M1", head, "-m", "closed")
        self.assertEqual(portfolio()["milestone"], "M2")

    def test_launch_separates_done_from_prepared(self):
        self.repo.close()
        before = self.repo.goal("done", "--goal", "F-9", "--milestone", "M1")
        self.assertEqual(before.returncode, 0, before.stdout + before.stderr)
        head, tree = self.repo.git("rev-parse", "HEAD"), self.repo.tree()
        record = ".runs/F-9/launch-M1.json"
        reference = "LOCAL-EVIDENCE-REFERENCE"
        evidence = {"version": 1, "goal": "F-9", "milestone": "M1", "head": head, "tree": tree,
                    "mode": "first", "risk": "ordinary",
                    **{key: reference for key in ("target", "journey", "smoke", "observe", "stop", "contain", "recover")}}

        def launch(repo=self.repo, mid="M1", code=1, **extra):
            res = repo.goal("launch", "--goal", "F-9", "--milestone", mid, **extra)
            self.assertEqual((res.returncode, res.stderr), (code, ""), res.stdout + res.stderr)
            data = json.loads(res.stdout)
            self.assertEqual(set(data), {"goal", "milestone", "head", "tree", "failed_rows", "parked",
                                         "gaps", "status", "authorized"})
            self.assertEqual((data["goal"], data["milestone"]), ("F-9", mid))
            self.assertEqual(data["head"], repo.git("rev-parse", "HEAD"))
            self.assertEqual(data["tree"], repo.tree())
            self.assertEqual(data["status"], "prepared" if code == 0 else "incomplete")
            self.assertIs(data["authorized"], False)
            for private in (reference, str(repo.dir), FULL, E2E):
                self.assertNotIn(private, res.stdout + res.stderr)
            return data

        self.assertIn("evidence", launch()["gaps"])
        self.repo.write(record, json.dumps(evidence))
        snapshot = {p: p.read_bytes() for p in self.repo.path(".runs").rglob("*") if p.is_file()}
        index = self.repo.path(".git/index").read_bytes()
        data = launch(code=0)
        self.assertEqual((data["failed_rows"], data["parked"], data["gaps"]), ([], [], []))
        self.assertEqual({p: p.read_bytes() for p in snapshot}, snapshot)
        self.assertEqual(self.repo.path(".git/index").read_bytes(), index)
        self.assertEqual(set(p for p in self.repo.path(".runs").rglob("*") if p.is_file()), set(snapshot))
        after = self.repo.goal("done", "--goal", "F-9", "--milestone", "M1")
        self.assertEqual((after.returncode, after.stdout, after.stderr),
                         (before.returncode, before.stdout, before.stderr))

        for mode in ("first", "update"):
            self.repo.write(record, json.dumps({**evidence, "mode": mode, "previous": reference}))
            self.assertEqual(launch(code=0)["gaps"], [])
        for key, value in (("version", True), ("version", 2), ("goal", "F-8"), ("milestone", "M2"),
                           ("head", head[:10]), ("head", "0" * 40), ("tree", "0" * 40),
                           ("mode", "other"), ("risk", "other"), ("previous", " "), ("rehearsal", 1)):
            with self.subTest(field=key, value=value):
                self.repo.write(record, json.dumps({**evidence, key: value}))
                self.assertIn(key, launch()["gaps"])
        for key in evidence:
            with self.subTest(missing=key):
                self.repo.write(record, json.dumps({k: v for k, v in evidence.items() if k != key}))
                self.assertIn(key, launch()["gaps"])
        for key in ("target", "journey", "smoke", "observe", "stop", "contain", "recover"):
            for value in (" ", None, [reference]):
                with self.subTest(field=key, value=value):
                    self.repo.write(record, json.dumps({**evidence, key: value}))
                    self.assertIn(key, launch()["gaps"])
        for raw in ("{broken", "[]", "null", "[" * 2000 + "]" * 2000,
                    json.dumps({**evidence, "unknown": reference}),
                    json.dumps(evidence)[:-1] + ', "mode": "first"}'):
            with self.subTest(malformed=raw):
                self.repo.write(record, raw)
                self.assertTrue(launch()["gaps"])
        self.repo.path(record).write_bytes(b"\xff")
        self.assertIn("evidence", launch()["gaps"])
        for patch, gap in (({"mode": "update"}, "previous"), ({"risk": "elevated"}, "rehearsal")):
            self.repo.write(record, json.dumps({**evidence, **patch}))
            self.assertIn(gap, launch()["gaps"])
            self.repo.write(record, json.dumps({**evidence, **patch, gap: reference}))
            launch(code=0)

        # Ref names cannot impersonate the approval tag, even when both exist.
        approved = self.repo.git("rev-parse", "refs/tags/goal/F-9/approved")
        side = self.repo.git("commit-tree", "HEAD^{tree}", "-m", "unrelated approval")
        self.repo.git("branch", "goal/F-9/approved", side)
        self.repo.write(record, json.dumps(evidence))
        launch(code=0)
        self.repo.git("tag", "-d", "goal/F-9/approved")
        self.assertIn("approval", launch()["gaps"])
        self.repo.git("tag", "goal/F-9/approved", side)
        self.assertIn("approval", launch()["gaps"])
        self.repo.git("tag", "-f", "goal/F-9/approved", approved)
        self.repo.git("branch", "-D", "goal/F-9/approved")
        self.repo.git("tag", "goal/F-9/M1")  # an explicit closed milestone can still be assessed
        launch(code=0)

        # A dirty plan cannot change the committed identity or the risk requirement.
        self.repo.write(PLAN, "goal: ../../private\nmalformed working plan")
        self.repo.write(record, json.dumps(evidence))
        data = launch()
        self.assertEqual(data["failed_rows"], [2])
        self.assertEqual(data["gaps"], [])
        # Restore the exact bytes without resetting the worktree.
        self.repo.path(PLAN).write_bytes(subprocess.run(
            ["git", "show", f"HEAD:{PLAN}"], cwd=self.repo.dir, env=env(), capture_output=True, check=True).stdout)

        # Reject every symlink component and non-regular final records without opening a FIFO.
        for rel in (record, ".runs/F-9", ".runs"):
            path = self.repo.path(rel)
            held = path.with_name(path.name + "-held")
            path.rename(held)
            path.symlink_to(held, target_is_directory=held.is_dir())
            try:
                self.assertIn("evidence", launch()["gaps"])
            finally:
                path.unlink()
                held.rename(path)
        self.repo.path(record).unlink()
        os.mkfifo(self.repo.path(record))
        try:
            self.assertIn("evidence", launch()["gaps"])
        finally:
            self.repo.path(record).unlink()
        self.repo.path(record).mkdir()
        self.assertIn("evidence", launch()["gaps"])
        self.repo.path(record).rmdir()
        self.repo.write(record, json.dumps(evidence))
        self.repo.write(".runs/F-9/review.md", reference + "\n")
        self.assertIn(8, launch()["failed_rows"])
        self.repo.review("No findings.\n")
        receipt = receipt_path(self.repo.dir, "F-9", tree, FULL)
        raw = receipt.read_text()
        receipt.write_text(json.dumps({**json.loads(raw), "verdict": "FAIL"}))
        self.assertIn(7, launch()["failed_rows"])
        receipt.write_text(raw)

        for args in (("launch",), ("launch", "--goal", "F-9"), ("launch", "--milestone", "M1"),
                     ("launch", "--goal", "../private", "--milestone", "M1"),
                     ("launch", "--goal", "F-9", "--milestone", "../private"),
                     ("launch", "--goal", "F-9", "--milestone", "M99"),
                     ("launch", "--goal", "F-9", "--milestone", "M1", "--plan", PLAN)):
            res = self.repo.goal(*args)
            self.assertEqual((res.returncode, res.stdout), (2, ""), res.stdout + res.stderr)
            self.assertNotIn("private", res.stderr)
            self.assertNotIn(FULL, res.stderr)

        for touches in ("data", "auth", "external"):
            with self.subTest(touches=touches):
                repo = Repo(plan_text().replace("touches: [none]", f"touches: [{touches}]"))
                self.addCleanup(repo.cleanup)
                repo.close()
                fresh = {**evidence, "head": repo.git("rev-parse", "HEAD"), "tree": repo.tree()}
                repo.write(record, json.dumps(fresh))
                self.assertIn("rehearsal", launch(repo)["gaps"])
                repo.write(record, json.dumps({**fresh, "rehearsal": reference}))
                launch(repo, code=0)

        repo = Repo()
        self.addCleanup(repo.cleanup)
        repo.close()
        old = {**evidence, "head": repo.git("rev-parse", "HEAD"), "tree": repo.tree(),
               "mode": "update", "previous": reference}
        repo.write(record, json.dumps(old))
        launch(repo, code=0)
        repo.write("src/b/update.py", "UPDATE = True\n")
        repo.commit("[T2] update candidate")
        data = launch(repo)
        self.assertEqual(data["failed_rows"], [7, 8])
        self.assertIn("head", data["gaps"])
        self.assertIn("tree", data["gaps"])
        for cmd, name in ((FULL, "full_gate"), (E2E, "e2e")):
            res = repo.receipt(cmd, name)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        repo.review("No findings.\n")
        repo.write(record, json.dumps({**old, "head": repo.git("rev-parse", "HEAD"), "tree": repo.tree()}))
        launch(repo, code=0)

        # Even a same-tree HEAD change during assessment prevents prepared.
        import io
        from contextlib import redirect_stdout
        from unittest.mock import patch
        actual = goal.done_rows
        candidate = repo.git("rev-parse", "HEAD")
        next_head = repo.git("commit-tree", "HEAD^{tree}", "-p", "HEAD", "-m", "[T2] same tree")

        def moving_rows(ctx, mid):
            result = actual(ctx, mid)
            repo.git("update-ref", "HEAD", next_head)
            return result

        output, saved_env = io.StringIO(), dict(os.environ)
        with patch.object(goal.os, "getcwd", return_value=str(repo.dir)), patch.object(
                goal, "done_rows", side_effect=moving_rows), redirect_stdout(output):
            code = goal.main(["launch", "--goal", "F-9", "--milestone", "M1"])
        self.assertEqual(code, 1, output.getvalue())
        data = json.loads(output.getvalue())
        self.assertEqual(data["head"], candidate)
        self.assertEqual(data["failed_rows"], [])
        self.assertEqual(data["gaps"], ["head_changed"])
        self.assertIs(data["authorized"], False)
        self.assertEqual(dict(os.environ), saved_env)

        # DONE accepts a documented parked task; launch exposes it across milestone boundaries.
        repo = Repo()
        self.addCleanup(repo.cleanup)
        repo.close()
        repo.tick("T1", "!")
        repo.edit(PLAN, "## Parked\n", "## Parked\n\n- T1: deferred.\n")
        repo.commit("F-9: park prior work")
        for mid, tid in (("M1", None), ("M2", "T3")):
            if tid:
                repo.git("tag", "goal/F-9/M1")
                repo.tick(tid)
                repo.commit(f"[{tid}] gamma")
            for cmd, name in ((FULL, "full_gate"), (E2E, "e2e")):
                res = repo.receipt(cmd, name)
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            repo.review("No findings.\n")
            res = repo.goal("done", "--goal", "F-9", "--milestone", mid)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            fresh = {**evidence, "milestone": mid, "head": repo.git("rev-parse", "HEAD"), "tree": repo.tree()}
            repo.write(f".runs/F-9/launch-{mid}.json", json.dumps(fresh))
            data = launch(repo, mid)
            self.assertEqual(data["failed_rows"], [])
            self.assertEqual(data["parked"], ["T1"])
            self.assertIn("parked", data["gaps"])

    def test_all_green_prints_done(self):
        self.repo.close()
        code, rows, res = self.done()
        self.assertEqual(code, 0, res.stdout + res.stderr)
        self.assertEqual(list(rows.values()), [f"row {n} ok" for n in range(1, 9)])
        self.assertIn(f"DONE M1 on tree {self.repo.tree()}", res.stdout)

    def test_unticked_tasks_and_a_dirty_tree(self):
        self.repo.write("src/a/x.py", "A = 1\n")
        self.assertRow(1, "T1 is not [x]")
        self.assertRow(2, "uncommitted")

    def test_parked_task_needs_a_parked_line(self):
        self.repo.tick("T2", "!")
        self.repo.commit("F-9: park T2")
        self.assertRow(1, "T2 is parked without a Parked line")
        self.repo.edit(PLAN, "## Parked\n", "## Parked\n\n- T2: needs the founder.\n")
        self.repo.commit("F-9: park T2 with a line")
        _c, rows, _r = self.done()
        self.assertNotIn("T2", rows["row 1"])

    def test_row3_accepts_a_plan_only_tick_and_rejects_a_prose_edit(self):
        self.repo.tick("T1")
        self.repo.edit(PLAN, "- 2026-01-01: fixture decision.\n", "- 2026-01-01: fixture decision.\n- later.\n")
        self.repo.commit("F-9: tick T1, a decision")
        self.assertRowOk(3)
        self.repo.edit(PLAN, "Do the beta work.", "Do the beta work differently.")
        self.repo.commit("F-9: reword T2")
        self.assertRow(3, "not plan-only")
        self.assertRow(6)

    def test_row4_judges_writes_at_the_parent_despite_a_later_widening(self):
        sha = self.fix("src/b/z.py", "Z = 1\n", "[T1] alpha, reaching into src/b")
        self.repo.edit(PLAN, "writes: src/a/**, tests/**", "writes: src/a/**, src/b/**, tests/**")
        self.repo.edit(PLAN, "- 2026-01-01: fixture decision.\n", "- 2026-01-01: fixture decision.\n- widen T1.\n")
        self.repo.commit("F-9: widen T1 writes")
        self.assertRowOk(3)
        self.assertRow(4, f"{sha[:10]} [T1] src/b/z.py outside writes")

    def test_temporary_widening_cannot_authorize_protected_edits(self):
        self.repo.edit(PLAN, "writes: src/a/**, tests/**", "writes: src/a/**, docs/design.md, tests/**")
        self.repo.edit(PLAN, "- 2026-01-01: fixture decision.\n", "- 2026-01-01: fixture decision.\n- widen T1.\n")
        self.repo.commit("F-9: widen T1 to the design")
        sha = self.fix("docs/design.md", "# design, rewritten\n", "[T1] alpha rewrites the design")
        self.repo.edit(PLAN, "writes: src/a/**, docs/design.md, tests/**", "writes: src/a/**, tests/**")
        self.repo.edit(PLAN, "- widen T1.\n", "- widen T1.\n- narrow T1 again.\n")
        self.repo.commit("F-9: narrow T1 again")
        self.assertRowOk(3)
        self.assertRow(4, f"{sha[:10]} [T1] changes protected docs/design.md")

    def test_plan_only_cannot_expand_test_permissions(self):
        self.repo.edit(PLAN, "tests-may-change: tests/test_a.py", "tests-may-change: **")
        sha = self.repo.commit("F-9: let T2 change every test")
        self.assertRow(3, f"{sha[:10]} changes a task field without adding a Decisions line")
        self.repo.git("reset", "-q", "--hard", "HEAD~1")
        self.repo.edit(PLAN, "tests-may-change: tests/test_a.py", "tests-may-change: **")
        self.repo.edit(PLAN, "- 2026-01-01: fixture decision.\n",
                       "- 2026-01-01: fixture decision.\n- T2 may change every test.\n")
        sha = self.repo.commit("F-9: let T2 change every test, with a decision")
        self.assertRowOk(3)
        self.repo.goal("packet")
        packet = self.repo.read(".runs/F-9/packet.md")
        self.assertIn(f"{sha[:10]} T2 tests-may-change: tests/test_a.py -> **", packet)
        self.assertIn("Widenings", packet)

    def test_changing_a_task_gate_needs_a_decisions_line(self):
        self.repo.edit(PLAN, "tests-may-change: tests/test_a.py\n", "tests-may-change: tests/test_a.py\ngate: make beta\n")
        sha = self.repo.commit("F-9: give T2 its own gate")
        self.assertRow(3, f"{sha[:10]} changes a task field without adding a Decisions line")
        self.repo.git("reset", "-q", "--hard", "HEAD~1")
        self.repo.edit(PLAN, "tests-may-change: tests/test_a.py\n", "tests-may-change: tests/test_a.py\ngate: make beta\n")
        self.repo.edit(PLAN, "- 2026-01-01: fixture decision.\n",
                       "- 2026-01-01: fixture decision.\n- T2 runs its own gate.\n")
        sha = self.repo.commit("F-9: give T2 its own gate, with a decision")
        self.assertRowOk(3)
        self.repo.goal("packet")
        self.assertIn(f"{sha[:10]} T2 gate: (none) -> make beta", self.repo.read(".runs/F-9/packet.md"))

    def test_row5_names_an_added_skip_marker(self):
        text = self.repo.read("tests/test_a.py").replace("    def test_flag", SKIP_DECORATOR + "    def test_flag")
        self.fix("tests/test_a.py", text, "[T2] beta")  # T2 may change tests/test_a.py
        self.assertRow(5, "adds a skip/only/xfail marker in tests/test_a.py")

    def test_row5_rejects_imported_skip_and_spaced_only(self):
        at = "@"  # assembled so this file does not itself add the markers row 5 rejects
        for line in (f"{at}skip('later')", f"{at}skipIf(True, 'x')", f"{at}skipUnless (False, 'x')",
                     f"{at}expectedFailure", "test.only" + " ('case', fn)", "it.skip" + " ('case', fn)",
                     "describe.only" + "\t('suite', fn)"):
            self.assertTrue(goal.SKIP_RE.search(line), line)
        for line in ("def skipper(self):", "only = 1", "x.onlyone(1)"):
            self.assertFalse(goal.SKIP_RE.search(line), line)
        text = ("from unittest import " + "skip\n" + self.repo.read("tests/test_a.py")
                .replace("    def test_flag", f"    {at}skip('later')\n    def test_flag"))
        self.fix("tests/test_a.py", text, "[T2] beta")
        self.assertRow(5, "adds a skip/only/xfail marker in tests/test_a.py")

    def test_row5_rejects_spaced_and_imported_skip_calls(self):
        # Each call is assembled so this file does not itself add the marker row 5 rejects.
        for line in ("pytest.skip" + ' ("later")', "self.skipTest" + ' ("later")', "pytest.xfail" + "\t('x')"):
            self.assertTrue(goal.SKIP_RE.search(line), line)
        base = self.repo.read("tests/test_a.py")
        for head, call in (("", "pytest.skip" + ' ("later")'), ("", "self.skipTest" + ' ("later")'),
                           ("from pytest import " + "skip\n", "skip" + '("later")'),
                           ("from unittest import (\n    " + "skip,\n)\n", "skip" + ' ("later")')):
            text = head + base.replace("        self.assertFalse", f"        {call}\n        self.assertFalse")
            self.fix("tests/test_a.py", text, "[T2] beta")
            self.assertRow(5, "adds a skip/only/xfail marker in tests/test_a.py")
            self.repo.git("reset", "-q", "--hard", "HEAD~1")
        self.fix("tests/test_a.py", base.replace("    def test_flag", "    def skip(self):\n        pass\n\n"
                                                 "    def test_flag"), "[T2] beta, a helper named like a skip")
        self.assertRowOk(5)

    def test_row5_names_a_test_modified_outside_tests_may_change(self):
        self.fix("tests/test_a.py", self.repo.read("tests/test_a.py") + "\n", "[T1] alpha")
        self.assertRow(5, "modifies test tests/test_a.py")

    def test_row6_names_an_outcome_edit(self):
        self.repo.edit(PLAN, "The fixture does two things.", "The fixture does one thing.")
        self.repo.commit("[T1] alpha")
        self.assertRow(6, "changed outside ticks")

    def test_outcome_field_like_lines_remain_frozen(self):
        self.repo.edit(PLAN, "The fixture does two things.\n",
                       "The fixture does two things.\nwrites: must preserve customer records\n")
        self.repo.commit("F-9: approve an outcome with a field-like line")
        self.repo.git("tag", "-f", "goal/F-9/approved")
        self.repo.edit(PLAN, "writes: must preserve", "writes: may erase")
        sha = self.repo.commit("F-9: reword the outcome")
        self.assertRow(3, f"{sha[:10]} names 0 tasks and is not plan-only")
        self.assertRow(6, "changed outside ticks")
        before = goal.frozen_view(plan_text())
        self.assertEqual(goal.frozen_view(plan_text().replace("writes: src/a/**", "writes: src/a/**, src/z/**")),
                         before)

    def test_row7_receipt_must_name_heads_tree(self):
        self.repo.close()
        path = receipt_path(self.repo.dir, "F-9", self.repo.tree(), FULL)
        good = path.read_text()
        path.write_text(json.dumps({**json.loads(good), "tree": "0" * 40}))
        self.assertRow(7, "no PASS full_gate receipt")
        path.write_text(good)
        self.assertRowOk(7)


class SharedReceiptTest(RepoCase):
    """A milestone whose e2e is the full_gate command needs one run: receipts are keyed by command."""
    plan = plan_text().replace(f'M1: {{tasks: [T1, T2], e2e: "{E2E}"}}', f'M1: {{tasks: [T1, T2], e2e: "{FULL}"}}')

    def test_one_full_gate_receipt_satisfies_both_row7_receipts(self):
        self.repo.write("src/a/x.py", "A = 1\n")
        self.repo.tick("T1")
        self.repo.commit("[T1] alpha")
        self.repo.write("src/b/y.py", "B = 1\n")
        self.repo.tick("T2")
        self.repo.commit("[T2] beta")
        self.repo.review("No findings.\n")
        self.assertRow(7, "no PASS full_gate receipt")
        res = self.repo.receipt(FULL, "full_gate")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertRowOk(7)


RECORD = ("# Record\n\n## D1 — first\n\nOne.\n\n### detail\n\nInside D1.\n\n## D2 — second\n\nTwo.\n\n"
          "## D3 — third\n\nThree.\n")


class ProtectedSectionTest(RepoCase):
    plan = (plan_text().replace("protected: [docs/design.md]", "protected: [docs/design.md, docs/record.md#D1-D2]")
            .replace("writes: src/a/**, tests/**", "writes: src/a/**, docs/record.md, tests/**"))

    def setUp(self):
        self.repo = Repo(self.plan, files={"docs/record.md": RECORD})
        self.addCleanup(self.repo.cleanup)

    def test_protected_section_edit_is_rejected(self):
        self.assertEqual(self.repo.goal("lint").returncode, 0)
        self.fix("docs/record.md", RECORD.replace("Three.", "Three, revised."), "[T1] outside the range")
        self.assertRowOk(4)
        sha = self.fix("docs/record.md", self.repo.read("docs/record.md").replace("Inside D1.", "Changed."),
                       "[T1] inside D1")
        self.assertRow(4, f"{sha[:10]} [T1] changes protected docs/record.md#D1-D2")
        self.assertEqual(goal.protected_text(RECORD, "D2"), "## D2 — second\n\nTwo.\n")
        self.assertEqual(goal.protected_text(RECORD, "whole"), RECORD.rstrip("\n"))

    def test_whitespace_before_an_unprotected_section_remains_protected(self):
        sha = self.fix("docs/record.md", RECORD.replace("Two.", "Two.  "), "[T1] trailing spaces in D2")
        self.assertRow(4, f"{sha[:10]} [T1] changes protected docs/record.md#D1-D2")


class ProtectedLastSectionTest(RepoCase):
    plan = (plan_text().replace("protected: [docs/design.md]", "protected: [docs/design.md, docs/record.md#D1-D3]")
            .replace("writes: src/a/**, tests/**", "writes: src/a/**, docs/record.md, tests/**"))

    def setUp(self):
        self.repo = Repo(self.plan, files={"docs/record.md": RECORD})
        self.addCleanup(self.repo.cleanup)

    def test_appending_after_the_last_protected_section_passes(self):
        self.fix("docs/record.md", RECORD + "\n## D4 — fourth\n\nFour.\n", "[T1] append D4")
        self.assertRowOk(4)
        sha = self.fix("docs/record.md", self.repo.read("docs/record.md").replace("Three.", "Three, revised."),
                       "[T1] inside D3")
        self.assertRow(4, f"{sha[:10]} [T1] changes protected docs/record.md#D1-D3")

    def test_last_content_line_whitespace_remains_protected(self):
        sha = self.fix("docs/record.md", RECORD.replace("Three.", "Three.  "), "[T1] trailing spaces in D3")
        self.assertRow(4, f"{sha[:10]} [T1] changes protected docs/record.md#D1-D3")


class SpecLintTest(RepoCase):
    """A v7.1 goal: the fixture goal with spec.md and design.md, T1 may write the design."""
    plan = plan_text(v71=True).replace("writes: src/a/**, tests/**", f"writes: src/a/**, {DESIGN_PATH}, tests/**")

    def setUp(self):
        self.repo = Repo(self.plan, files=V71_FILES)
        self.addCleanup(self.repo.cleanup)

    def assertLint(self, code, *texts):
        res = self.repo.goal("lint")
        self.assertEqual(res.returncode, code, res.stdout + res.stderr)
        for text in texts:
            self.assertIn(text, res.stdout)
        return res.stdout

    def test_the_v71_fixture_lints_clean_and_prints_reads(self):
        self.assertLint(0, f"T1 reads: {DESIGN_PATH}#interfaces", f"T3 reads: {DESIGN_PATH}#interfaces")

    def test_a_task_without_reads_fails_lint(self):
        self.repo.edit(PLAN, f"writes: src/c/**\nreads: {DESIGN_PATH}#interfaces\n", "writes: src/c/**\n")
        out = self.assertLint(1, "T3: writes and no reads")
        self.assertNotIn("T1: writes and no reads", out)

    def test_a_new_goal_without_a_spec_fails_lint(self):
        self.repo.path(SPEC_PATH).unlink()
        self.repo.git("tag", "-d", "goal/F-9/approved")
        self.assertLint(1, "no spec.md and no approval tag")

    def test_deleting_an_approved_spec_fails_lint(self):
        self.repo.path(SPEC_PATH).unlink()
        self.assertLint(1, f"{SPEC_PATH}: in the approved commit, missing from the tree")

    def test_a_401_word_spec_fails_lint(self):
        pad = " word" * (400 - len(SPEC.split()))
        self.repo.write(SPEC_PATH, SPEC.replace("Standard-library Python.", "Standard-library Python." + pad))
        self.assertLint(0)
        self.repo.write(SPEC_PATH, SPEC.replace("Standard-library Python.", "Standard-library Python. word" + pad))
        self.assertLint(1, "spec.md: 401 words, over 400")

    def test_a_spec_missing_non_goals_fails_lint(self):
        self.repo.write(SPEC_PATH, SPEC.replace("**Non-goals.** Gamma.\n\n", ""))
        out = self.assertLint(1, "spec.md: no Non-goals heading")
        self.assertNotIn("no Constraints heading", out)
        criteria = SPEC[SPEC.index("- AC1"):SPEC.index("\n\n**Non-goals")]
        self.repo.write(SPEC_PATH, f"What changes for the user: nothing\n{criteria}\n")
        self.assertLint(0)

    def test_abbreviated_spec_without_tests_fails_lint(self):
        self.repo.write(SPEC_PATH, "What changes for the user: nothing.\n")
        self.assertLint(1, "spec.md: two-line form with no criteria line")
        self.repo.write(SPEC_PATH, "What changes for the user: nothing\nAcceptance criteria: tests/test_a.py::test_alpha\n")
        self.assertLint(0)

    def test_touches_an_interface_without_a_design_fails_lint(self):
        self.repo.path(DESIGN_PATH).unlink()
        self.assertLint(1, "touches: [interface] without design.md")
        self.repo.edit(PLAN, "touches: [interface]", "touches: [none]")
        self.assertLint(0)
        self.repo.edit(PLAN, "touches: [none]", "touches: [none, sideways]")
        self.assertLint(1, "touches: unknown value 'sideways'")

    def test_mapping_touches_fails_lint(self):
        self.repo.edit(PLAN, "touches: [interface]", "touches: {kind: interface}")
        self.assertLint(1, "touches: {'kind': 'interface'} is not a list")

    def test_an_untraced_ac_fails_lint(self):
        self.repo.write(SPEC_PATH, SPEC.replace("\n\n**Non-goals.**", "\n- AC3 WHEN gamma runs THE SYSTEM SHALL do it."
                                                "\n\n**Non-goals.**"))
        out = self.assertLint(1, "AC3: in no task")
        self.assertNotIn("AC1: in no task", out)

    def test_a_reads_change_in_a_plan_only_commit_needs_a_decision(self):
        old, new = f"reads: {DESIGN_PATH}#interfaces", f"reads: {DESIGN_PATH}#interfaces, src/b/**"
        self.repo.edit(PLAN, old, new)  # the first reads: line is T1's
        sha = self.repo.commit("F-9: T1 reads beta")
        self.assertRow(3, f"{sha[:10]} changes a task field without adding a Decisions line")
        self.repo.git("reset", "-q", "--hard", "HEAD~1")
        self.repo.edit(PLAN, old, new)
        self.repo.edit(PLAN, "- 2026-01-01: fixture decision.\n", "- 2026-01-01: fixture decision.\n- T1 reads beta.\n")
        sha = self.repo.commit("F-9: T1 reads beta, with a decision")
        self.assertRowOk(3)
        self.repo.goal("packet")
        packet = self.repo.read(".runs/F-9/packet.md")
        self.assertIn(f"{sha[:10]} T1 reads: {DESIGN_PATH}#interfaces -> {DESIGN_PATH}#interfaces, src/b/**", packet)
        self.assertIn(f"T1 reads: {DESIGN_PATH}#interfaces, src/b/**\n", packet)

    def test_row4_reports_a_spec_edit_that_protected_does_not_list(self):
        self.assertEqual(goal.parse_plan(self.plan)["meta"]["protected"], ["docs/design.md"])
        sha = self.fix(SPEC_PATH, SPEC.replace("Gamma.", "Gamma and delta."), "[T1] alpha edits the spec")
        self.assertRow(4, f"{sha[:10]} [T1] changes protected {SPEC_PATH}")

    def test_row4_protects_the_designs_interfaces_and_data_touched_sections_only(self):
        self.fix(DESIGN_PATH, DESIGN.replace("One file.", "Two files."), "[T1] outside the protected sections")
        self.assertRowOk(4)
        sha = self.fix(DESIGN_PATH, self.repo.read(DESIGN_PATH).replace("Inside the Interfaces", "Inside, changed,"),
                       "[T1] inside a subsection of Interfaces")
        self.assertRow(4, f"{sha[:10]} [T1] changes protected {DESIGN_PATH}#interfaces")
        self.assertNotIn("#data-touched", self.done()[1]["row 4"])
        self.assertEqual(goal.protected_text(DESIGN, "data-touched"), "## Data touched\n\nNothing in a store.\n")
        self.assertEqual(goal.protected_text(DESIGN, "interfaces"), DESIGN[DESIGN.index("## Interfaces"):
                                                                          DESIGN.index("## Data")].rstrip("\n") + "\n")


    def test_slug_is_docs_pys_rule(self):
        import docs
        self.assertEqual(goal.slug("D18: Other, thing!"), docs.slug("D18: Other, thing!"))
        self.assertNotIn('re.sub(r"[`*_~]"', Path(goal.__file__).read_text(encoding="utf-8"))

    def test_row4_protects_interfaces_after_fenced_heading(self):
        design = DESIGN.replace("1. **alpha.** One function.\n",
                                "1. **alpha.** One function.\n\n~~~\n## Example\n~~~\n\nContract text.\n")
        self.assertIn("Contract text.", goal.protected_text(design, "interfaces"))
        self.fix(DESIGN_PATH, design, "[T1] a fenced example inside Interfaces")
        sha = self.fix(DESIGN_PATH, design.replace("Contract text.", "Changed contract."),
                       "[T1] edits the text after the fenced heading")
        self.assertRow(4, f"{sha[:10]} [T1] changes protected {DESIGN_PATH}#interfaces")


    def test_approval_page_renders_spec_design_tasks_and_questions(self):
        self.repo.write(PLAN, self.plan + "\n- Q: Should gamma <wait> for beta?\n")
        res = self.repo.goal("packet", "--approval")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(res.stdout.strip(), str(self.repo.path(".runs/F-9/approval.html")))
        self.assertFalse(self.repo.path(".runs/F-9/packet.md").exists())
        page = self.repo.read(".runs/F-9/approval.html")
        self.assertIn("<title>F-9 approval</title>", page)
        self.assertIn("The fixture user has two problems.", page)
        self.assertIn("<li>AC1 WHEN alpha runs THE SYSTEM SHALL do the alpha work.</li>", page)
        self.assertIn("1. **alpha.** One function.", page)
        self.assertIn("Inside the Interfaces section.", page)
        self.assertNotIn("Nothing in a store.", page)
        for tid in ("T1", "T2", "T3"):
            self.assertRegex(page, rf"<tr><td>{tid} [^\n]*{re.escape(DESIGN_PATH)}#interfaces")
        self.assertRegex(page, r"<tr><td>T2 [^\n]*<td>tests/test_a.py</td></tr>")  # no test named: its files
        self.assertIn("touches: interface", page)
        self.assertIn("protected: docs/design.md", page)
        self.assertIn("<li>Q: Should gamma &lt;wait&gt; for beta?</li>", page)
        self.assertNotIn("<wait>", page)


    def test_approval_page_preserves_explicit_named_tests(self):
        plan = self.plan.replace("Do the alpha AC1 work.", "`tests/test_a.py` gains `test_alpha_adds_the_module`.")
        plan = plan.replace("Do the gamma work.", "Named test: tests/test_a.py::ATest.test_gamma_wires_it; see tests/test_b.py.")
        self.repo.write(PLAN, plan)
        res = self.repo.goal("packet", "--approval")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        page = self.repo.read(".runs/F-9/approval.html")
        self.assertRegex(page, r"<tr><td>T1 [^\n]*<td>test_alpha_adds_the_module</td></tr>")
        self.assertRegex(page, r"<tr><td>T3 [^\n]*<td>test_gamma_wires_it</td></tr>")
        self.assertNotRegex(page, r"<td>test_a</td>|<td>test_b</td>")


class ReviewRowTest(RepoCase):
    def setUp(self):
        super().setUp()
        self.repo.close()

    def test_a_non_fix_commit_after_reviewed_is_named(self):
        sha = self.fix("src/b/w.py", "W = 1\n", "[T2] more beta")
        self.assertRow(8, f"{sha[:10]} after reviewed: holds content the merge review did not read; "
                          "run goal.py review --stage fix")
        self.repo.fix_review()
        self.assertRowOk(8)

    def test_row8_accepts_plan_only_commit_after_review(self):
        self.repo.edit(PLAN, "- 2026-01-01: fixture decision.\n", "- 2026-01-01: fixture decision.\n- reviewed.\n")
        self.repo.commit("F-9: record the review verdict")
        self.assertRowOk(8)
        self.repo.edit(PLAN, "- reviewed.\n", "- reviewed.\n- again.\n")
        self.repo.write("docs/design.md", "# design, edited\n")
        sha = self.repo.commit("F-9: a decision and a design edit")
        self.assertRow(8, f"{sha[:10]} after reviewed: holds content the merge review did not read")
        self.repo.fix_review()
        self.assertRowOk(8)

    def test_checked_blocker_requires_closure(self):
        self.repo.review("- [x] BLOCKING R1 defect still present\n")
        self.assertRow(8, "R1: checked BLOCKING without a resolved-by or removed-by closure")
        self.repo.write("tests/test_b_value.py", "import unittest\n\n\nclass V(unittest.TestCase):\n"
                        "    def test_beta_value(self):\n        self.assertTrue(True)\n")
        sha = self.fix("src/b/y.py", "B = 2\n", "[T2][R1] fix the beta value")
        self.repo.review(f"- [x] BLOCKING R1 defect fixed\n"
                         f"- [x] R1 resolved-by {sha} closes tests/test_b_value.py::test_beta_value\n", "HEAD~1")
        self.repo.fix_review()
        self.assertRowOk(8)

    def test_a_fix_without_a_changed_closing_test_is_named(self):
        sha = self.fix("src/b/y.py", "B = 2\n", "[T2][R1] fix the beta value")
        self.repo.review(f"- [x] R1 resolved-by {sha} closes tests/test_a.py::test_value\n", "HEAD~1")
        self.assertRow(8, "R1: closes tests/test_a.py::test_value")

    def test_a_fix_whose_closing_test_changed_in_it_passes(self):
        self.repo.write("tests/test_b_value.py", "import unittest\n\n\nclass V(unittest.TestCase):\n"
                        "    def test_beta_value(self):\n        self.assertTrue(True)\n")
        sha = self.fix("src/b/y.py", "B = 2\n", "[T2][R1] fix the beta value")
        self.repo.review(f"- [x] R1 resolved-by {sha} closes tests/test_b_value.py::test_beta_value\n", "HEAD~1")
        self.repo.fix_review()
        self.assertRowOk(8)

    def test_closure_rejects_non_test_text(self):
        self.repo.write("README.md", "# test_security is still TODO\n")
        self.repo.write("tests/test_notes.py", "# test_security is still TODO\n")
        self.repo.write("tests/test_c.js", "test('security holds', () => {});\n")
        sha = self.fix("src/b/y.py", "B = 2\n", "[T2][R1] claim a fix")
        for target in ("README.md::test_security", "tests/test_notes.py::test_security"):
            self.repo.review(f"- [x] R1 resolved-by {sha} closes {target}\n", "HEAD~1")
            self.assertRow(8, f"R1: closes {target}")
        self.repo.review(f"- [x] R1 resolved-by {sha} closes tests/test_c.js::security\n", "HEAD~1")
        self.assertRow(8, "R1: closes tests/test_c.js::security")

    def test_closure_requires_an_exact_discoverable_test(self):
        self.repo.write("tests/test_c.js", "test('security holds', () => {});\n")
        self.repo.write("tests/test_e.js", 'it("exact", () => {});\n')
        self.repo.write("tests/test_d.py", "import unittest\n\n\ndef helper_check():\n    pass\n\n\n"
                        "class Guard(unittest.TestCase):\n    def test_guard(self):\n        helper_check()\n\n\n"
                        "class Other(unittest.TestCase):\n    async def test_other(self):\n        pass\n")
        sha = self.fix("src/b/y.py", "B = 2\n", "[T2][R1] fix with tests")
        for target in ("tests/test_c.js::security", "tests/test_d.py::helper_check",
                       "tests/test_d.py::Other.test_guard", "tests/test_d.py::Guard.test_missing"):
            self.repo.review(f"- [x] R1 resolved-by {sha} closes {target}\n", "HEAD~1")
            self.assertRow(8, f"R1: closes {target}")
        for target in ("tests/test_e.js::exact", "tests/test_d.py::test_guard", "tests/test_d.py::Guard.test_guard",
                       "tests/test_d.py::Other::test_other"):
            self.repo.review(f"- [x] R1 resolved-by {sha} closes {target}\n", "HEAD~1")
            self.repo.fix_review()
            self.assertRowOk(8)

    def test_closure_accepts_an_annotated_junit_method(self):
        off, ign = "@" + "Disabled", "@" + "Ignore"  # assembled so this file adds no marker row 5 rejects
        java = lambda body, head="class Outer": f"import org.junit.jupiter.api.*;\n\n{head} {{\n    {body}\n}}\n"  # noqa: E731
        kotlin = lambda body: f"import org.junit.jupiter.api.Test\n\nclass Outer {{\n    {body}\n}}\n"  # noqa: E731
        accepted = {
            "Plain.java": java("@Test void m() {}"),
            "Qualified.java": java("@org.junit.jupiter.api.Test void m() {}"),
            "JUnit4.java": java("@org.junit.Test public void m() {}"),
            "Params.java": java("@ParameterizedTest @ValueSource(ints = {1, 2})\n    void m(int x) {}"),
            "Between.java": java('@Test @Timeout(5) @DisplayName("a (b)")\n    void m() {}'),
            "Throws.java": java("@Test void m() throws Exception {}"),
            "Factory.java": java("@TestFactory Stream<DynamicTest> m() { return Stream.empty(); }"),
            "Nested.java": java("@Nested\n    class Inner {\n        @Test void m() {}\n    }"),
            "Plain.kt": kotlin("@Test fun m() {}"),
            "Expression.kt": kotlin("@Test fun m() = runTest {}"),
        }
        refused = {
            "Bare.java": java("void m() {}"),
            "Off.java": java(f"@Test {off} void m() {{}}"),
            "OffOnOs.java": java(f"@Test {off}OnOs(OS.WINDOWS) void m() {{}}"),
            "OffClass.java": java("@Test void m() {}", f"{off}\nclass Outer"),
            "Ignored.java": java(f"{ign} @org.junit.Test public void m() {{}}"),
            "OtherNamespace.java": java("@org.testng.annotations.Test public void m() {}"),
            "Abstract.java": java("@Test abstract void m();", "abstract class Outer"),
            "Interface.java": java("@Test void m();", "interface Outer"),
            "Unmarked.java": java("class Inner {\n        @Test void m() {}\n    }"),
            "Private.java": java("@Test private void m() {}"),
            "Static.java": java("@Test static void m() {}"),
            "LineComment.java": java("// @Test void m() {}"),
            "BlockComment.java": java("/* @Test void m() {} */"),
            "String.java": java('String s = "@Test void m() {}";'),
            "TextBlock.java": java('String s = """\n        @Test void m() {}\n        """;'),
            "Raw.kt": kotlin('val s = """@Test fun m() {}"""'),
            "Previous.java": java("@Test void other() {}\n    void m() {}"),
            "Suffix.java": java("@Test void m2() {}"),
            "Prefix.java": java("@Test void xm() {}"),
        }
        for name, text in {**accepted, **refused}.items():
            self.repo.write(f"tests/junit/{name}", text)
        sha = self.fix("src/b/y.py", "B = 2\n", "[T2][R1] fix with JUnit tests")
        for name in accepted:
            self.repo.review(f"- [x] R1 resolved-by {sha} closes tests/junit/{name}::m\n", "HEAD~1")
            self.repo.fix_review()
            self.assertRowOk(8)
        for target in [f"tests/junit/{n}::m" for n in refused] + ["tests/junit/Plain.java::Outer.m",
                                                                   "tests/junit/Plain.java::Outer::m"]:
            self.repo.review(f"- [x] R1 resolved-by {sha} closes {target}\n", "HEAD~1")
            self.assertRow(8, f"R1: closes {target}")

    def assertJunitClosures(self, accepted, refused):
        """Writes each tests/junit/<file> as a JUnit import, then <head> { <body> }: a str value is the body
        of class Outer, a pair is (head, body). A closure naming <file>::m holds for each accepted file only."""
        for name, value in {**accepted, **refused}.items():
            head, body = value if isinstance(value, tuple) else ("class Outer", value)
            imports = "import org.junit.jupiter.api.*" + ("" if name.endswith(".kt") else ";")
            self.repo.write(f"tests/junit/{name}", f"{imports}\n\n{head} {{\n    {body}\n}}\n")
        sha = self.fix("src/b/y.py", "B = 2\n", "[T2][R1] fix with JUnit tests")
        for name in accepted:
            self.repo.review(f"- [x] R1 resolved-by {sha} closes tests/junit/{name}::m\n", "HEAD~1")
            self.repo.fix_review()
            self.assertRowOk(8)
        for name in refused:
            self.repo.review(f"- [x] R1 resolved-by {sha} closes tests/junit/{name}::m\n", "HEAD~1")
            self.assertRow(8, f"R1: closes tests/junit/{name}::m")

    def test_closure_rejects_nested_kotlin_comment(self):
        self.assertJunitClosures(
            {"After.kt": "/* outer /* inner */ still outer */ @Test fun m() {}",
             "Flat.java": "/* outer /* not nested in Java */ @Test void m() {}"},
            {"Inside.kt": "/* outer /* inner */ @Test fun m() {} */"})

    def test_closure_accepts_explicit_kotlin_return_type(self):
        self.assertJunitClosures(
            {"Unit.kt": "@Test fun m(): Unit {}",
             "UnitExpression.kt": "@Test fun m(): Unit = runTest {}",
             "Repeated.kt": "@RepeatedTest(2) fun m(): Unit {}",
             "Params.kt": "@ParameterizedTest @ValueSource(ints = [1, 2])\n    fun m(x: Int): Unit {}",
             "Template.kt": "@TestTemplate fun m(): Unit {}",
             "Factory.kt": "@TestFactory fun m(): Collection<DynamicTest> = listOf()"},
            {"Bodiless.kt": ("abstract class Outer", "@Test abstract fun m(): Unit"),
             "Unannotated.kt": "fun m(): Unit {}"})

    def test_closure_accepts_multiline_kotlin_class_header(self):
        self.assertJunitClosures(
            {"Newline.kt": ("class Outer\n", "@Test fun m() {}"),
             "Colon.kt": ("class Outer\n    : Base()\n", "@Test fun m() {}"),
             "Supertypes.kt": ("class Outer(val x: Int = 1) :\n    Base(),\n    Marker\n", "@Test fun m() {}"),
             "Inner.kt": "@Nested\n    inner class Inner\n    {\n        @Test fun m() {}\n    }",
             "Sibling.kt": "class Data(val x: Int)\n    @Test fun m() {}",
             "Newline.java": ("class Outer\n    extends Base\n    implements Marker\n", "@Test void m() {}")},
            {"Object.kt": ("object Outer\n", "@Test fun m() {}"),
             "Interface.kt": ("interface Outer\n    : Base\n", "@Test fun m() {}")})

    def test_closure_rejects_static_nested_junit_class(self):
        self.assertJunitClosures(
            {"Inner.java": "@Nested final class Inner {\n        @Test void m() {}\n    }",
             "Inner.kt": "@Nested\n    inner class Inner {\n        @Test fun m() {}\n    }"},
            {"Static.java": "@Nested static class Inner {\n        @Test void m() {}\n    }",
             "Deep.java": "@Nested static class A {\n        @Nested class B { @Test void m() {} }\n    }",
             "Static.kt": "@Nested\n    class Inner {\n        @Test fun m() {}\n    }"})

    def test_closure_rejects_unrunnable_junit_class_modifiers(self):
        self.assertJunitClosures(
            {"Public.java": ("public final class Outer", "@Test void m() {}"),
             "Protected.java": "@Nested protected class Inner {\n        @Test void m() {}\n    }",
             "Open.kt": ("open class Outer", "@Nested internal inner class Inner {\n        @Test fun m() {}\n    }")},
            {"Abstract.java": ("abstract class Outer", "@Test void m() {}"),
             "Private.java": "@Nested private class Inner {\n        @Test void m() {}\n    }",
             "Abstract.kt": ("abstract class Outer", "@Test fun m() {}"),
             "Sealed.kt": ("sealed class Outer", "@Test fun m() {}"),
             "Private.kt": ("private class Outer", "@Test fun m() {}"),
             "PrivateInner.kt": "@Nested private inner class Inner {\n        @Test fun m() {}\n    }"})

    def test_closure_rejects_nonvoid_junit_test(self):
        self.assertJunitClosures(
            {"Void.java": "@Test void m() {}",
             "Template.java": "@TestTemplate public void m() {}",
             "Factory.java": "@TestFactory Stream<DynamicTest> m() { return Stream.empty(); }",
             "Unit.kt": "@Test fun m(): Unit {}",
             "Expression.kt": "@Test fun m() = runTest {}",
             "Factory.kt": "@TestFactory fun m(): List<DynamicTest> { return listOf() }"},
            {"Int.java": "@Test int m() { return 1; }",
             "Repeated.java": "@RepeatedTest(2) String m() { return null; }",
             "Params.java": "@ParameterizedTest @ValueSource(ints = {1})\n    Object m(int x) { return x; }",
             "VoidFactory.java": "@TestFactory void m() {}",
             "Both.java": "@Test @TestFactory Stream<DynamicTest> m() { return null; }",
             "Int.kt": "@Test fun m(): Int = 1",
             "UnitFactory.kt": "@TestFactory fun m() {}",
             "UntypedFactory.kt": "@TestFactory fun m() = listOf<DynamicTest>()"})

    def test_closure_requires_a_post_review_ancestor_fix(self):
        old = self.repo.git("rev-parse", "goal/F-9/approved")  # it added tests/test_a.py::test_value
        self.repo.review(f"- [x] BLOCKING R1 defect\n- [x] R1 resolved-by {old} closes tests/test_a.py::test_value\n")
        self.assertRow(8, f"R1: {old} is not a fix made after reviewed:")
        self.repo.git("checkout", "-q", "-b", "side")
        side = self.fix("tests/test_a.py", self.repo.read("tests/test_a.py") + "\n", "[T2][R1] fix on a side branch")
        self.repo.git("checkout", "-q", "main")
        self.repo.review(f"- [x] BLOCKING R1 defect\n- [x] R1 resolved-by {side} closes tests/test_a.py::test_value\n")
        self.assertRow(8, f"R1: {side} is not a fix made after reviewed:")
        head = self.repo.git("rev-parse", "HEAD")
        self.repo.review(f"- [x] BLOCKING R1 defect\n- [x] R1 resolved-by {head} closes tests/test_a.py::test_value\n")
        self.assertRow(8, f"R1: {head} is not a fix made after reviewed:")
        fix = self.fix("tests/test_a.py", self.repo.read("tests/test_a.py") + "\n", "[T2][R1] fix after the review")
        self.repo.review(f"- [x] BLOCKING R1 defect\n- [x] R1 resolved-by {fix} closes tests/test_a.py::test_value\n",
                         "HEAD~1")
        self.repo.fix_review()
        self.assertRowOk(8)

    def test_removed_by_passes_when_the_paths_are_deleted(self):
        self.repo.git("rm", "-q", "src/b/y.py")
        sha = self.repo.commit("[T2][R1] remove the beta file")
        self.repo.review(f"- [x] R1 removed-by {sha[:8]}\n  paths: src/b/y.py\n", "HEAD~1")
        self.repo.fix_review()
        self.assertRowOk(8)
        self.repo.review(f"- [x] R1 removed-by {sha[:8]}\n  paths: src/a/x.py\n", "HEAD~1")
        self.assertRow(8, "does not remove or change")

    def test_removed_by_rejects_addition_only_modification(self):
        sha = self.fix("src/b/y.py", "B = 1\nUNRELATED = 1\n", "[T2][R1] add beside the defect")
        self.repo.review(f"- [x] R1 removed-by {sha[:8]}\n  paths: src/b/y.py\n", "HEAD~1")
        self.assertRow(8, f"R1: {sha[:8]} does not remove or change the finding's paths")
        self.repo.git("reset", "-q", "--hard", "HEAD~1")
        sha = self.fix("src/b/y.py", "", "[T2][R1] remove the defective line")
        self.repo.review(f"- [x] R1 removed-by {sha[:8]}\n  paths: src/b/*.py\n", "HEAD~1")
        self.repo.fix_review()
        self.assertRowOk(8)

    def test_an_open_blocking_finding_is_named(self):
        self.repo.review("- [ ] BLOCKING R2 the beta value is wrong\n")
        self.assertRow(8, "open - [ ] BLOCKING")

    def test_a_committed_file_that_is_not_utf8_never_crashes_done(self):
        # A fixture with a deliberately malformed byte must not crash the git calls behind row 5.
        self.repo.path("tests/fixtures").mkdir(parents=True, exist_ok=True)
        self.repo.path("tests/fixtures/malformed.csv").write_bytes(b"name,value\nbad,\xff\xfe\n")
        self.repo.write("tests/test_malformed.py", "import unittest\n\n\nclass M(unittest.TestCase):\n"
                        "    def test_reads(self):\n        pass\n")
        sha = self.fix("src/b/z.py", "Z = 1\n", "[T2] beta reads a malformed fixture")
        res = self.repo.goal("done")
        self.assertNotIn("codec", res.stderr, res.stderr)
        self.assertNotEqual(res.returncode, 2, res.stdout + res.stderr)
        self.assertIn(f"{sha[:10]} after reviewed:", res.stdout)

    def test_a_missing_review_is_named(self):
        (self.repo.dir / ".runs/F-9/review.md").unlink()
        self.assertRow(8, "no .runs/F-9/review.md")

    def test_a_review_by_a_model_review_does_not_run_is_named(self):
        for reviewer in ("codex gpt-6.2-sol (read-only), 2026-01-01, merge",
                         "codex gpt-6-astra at medium (read-only), 2026-01-01, merge",
                         "codex gpt-6.2-astra at medium (read-only), 2026-01-01, merge",
                         "codex gpt-6.3-astra (read-only), 2026-01-01, merge",
                         "codex gpt-6.3-astra at high (read-only), 2026-01-01, merge",
                         "claude opus at high (read-only), 2026-01-01, merge",
                         "claude claude-opus-5-5 at high (read-only), 2026-01-01, merge"):
            with self.subTest(reviewer=reviewer):
                self.repo.review("", reviewer=reviewer)
                self.assertRow(8, "expected exactly one merge reviewer: codex gpt-6.3-astra at medium or claude claude-opus-5-6 at high")
        self.repo.write(".runs/F-9/review.md", f"reviewed: {self.repo.git('rev-parse', 'HEAD')}\n")
        self.assertRow(8, "expected exactly one merge reviewer:")

    def test_a_mention_of_the_model_cannot_validate_a_different_review(self):
        valid = "claude claude-opus-5-6 at high (read-only), 2026-01-01, merge"
        for header in ("codex " + valid.split(" ", 1)[1], "old model, requested " + valid,
                       valid + " via fallback", valid.replace(", merge", ", plan"),
                       valid + "\nreviewer: codex gpt-6-astra at medium (read-only), 2026-01-01, merge"):
            with self.subTest(header=header):
                self.repo.review("", reviewer=header)
                self.assertRow(8, "expected exactly one merge reviewer:")

    def test_a_review_by_either_reviewer_model_is_accepted(self):
        for reviewer in ("codex gpt-6.3-astra at medium (read-only), 2026-01-01, merge",
                         "claude claude-opus-5-6 at high (read-only), 2026-01-01, merge"):
            with self.subTest(reviewer=reviewer):
                self.repo.review("", reviewer=reviewer)
                self.assertRowOk(8)


    def test_packet_counts_causes_over_closed_blocking_findings(self):
        sha = self.repo.git("rev-parse", "HEAD")
        self.repo.review(f"- [x] BLOCKING R1 the alpha value is wrong\n"
                         f"- [x] R1 resolved-by {sha} closes tests/test_a.py::test_value cause: logic\n"
                         f"- [x] BLOCKING R2 the beta file is unneeded\n"
                         f"- [x] R2 removed-by {sha} cause: context\n  paths: src/b/y.py\n"
                         f"- [x] R3 a naming nit\n"
                         f"- [x] R3 resolved-by {sha} closes tests/test_a.py::test_flag cause: spec\n", "HEAD~1")
        res = self.repo.goal("packet")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("cause: context 1, logic 1, spec 0\n", self.repo.read(".runs/F-9/packet.md"))


FAKE_REVIEWER = '''#!/usr/bin/env python3
import json, os, subprocess, sys
with open(os.environ["FAKE_ARGV"], "w") as fh:
    json.dump({"argv": sys.argv, "stdin_tty": sys.stdin.isatty(), "stdin": sys.stdin.read()}, fh)
subprocess.run(os.environ.get("FAKE_DURING", ":"), shell=True, check=True)
text = "reviewer: some model (read-only), today, merge\\nreviewed: " + os.environ.get("FAKE_REVIEWED", "abc") + "\\n"
if os.environ.get("FAKE_DUPLICATE"):
    text += "reviewer: another model\\n"
text += "" if os.environ.get("FAKE_NO_VERDICT") else os.environ.get(
    "FAKE_BODY", "verdict: PASS\\n## Findings\\n")
text = "```\\n" + text + "```\\n" if os.environ.get("FAKE_FENCE") else text
if os.path.basename(sys.argv[0]) == "codex":
    open(sys.argv[sys.argv.index("-o") + 1], "w").write(text)
    print('{"type": "event"}')
else:
    sys.stdout.write(text)
'''


class ReviewerCase(RepoCase):
    """Stub codex and claude CLIs ahead of the real ones on PATH."""
    def setUp(self):
        super().setUp()
        self.bin = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.bin, ignore_errors=True)
        for cli in ("codex", "claude"):
            (self.bin / cli).write_text(FAKE_REVIEWER)
            (self.bin / cli).chmod(0o755)
        self.argv = self.bin / "argv.json"

    def review(self, *args, **extra):
        return self.repo.goal("review", *args, PATH=f"{self.bin}{os.pathsep}{os.environ['PATH']}",
                              FAKE_ARGV=str(self.argv), **extra)

    def called(self):
        return json.loads(self.argv.read_text())


class ReviewCommandTest(ReviewerCase):
    def setUp(self):
        super().setUp()
        self.repo.write(".runs/F-9/merge-review-packet.md", "Review the milestone diff.\n")

    def test_a_claude_chief_runs_codex_gpt_6_3_astra_at_medium_read_only(self):
        res = self.review("--chief", "claude", "--stage", "merge")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        argv = self.called()["argv"]
        self.assertEqual(Path(argv[0]).name, "codex")
        for pair in (["exec", "-s", "read-only", "--ignore-user-config", "--ignore-rules"],
                     ["-m", "gpt-6.3-astra"], ["-c", "model_reasoning_effort=medium"]):
            self.assertIn(" ".join(pair), " ".join(argv[1:]), argv)
        self.assertFalse(self.called()["stdin_tty"])
        self.assertEqual(self.called()["stdin"], "", "stdin is /dev/null, so codex never waits on it")
        review = self.repo.read(".runs/F-9/review.md")
        self.assertRegex(review, r"^reviewer: codex gpt-6\.3-astra at medium \(read-only\), \d{4}-\d\d-\d\d, merge\n")
        self.assertIn("verdict: PASS", review)

    def test_a_codex_chief_runs_claude_opus_5_6_at_high_with_read_only_tools(self):
        res = self.review("--chief", "codex", "--stage", "plan", "--packet", ".runs/F-9/merge-review-packet.md")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        argv = self.called()["argv"]
        self.assertEqual(Path(argv[0]).name, "claude")
        for pair in (["-p"], ["--model", "claude-opus-5-6"], ["--effort", "high"], ["--tools", "Read,Grep,Glob"],
                     ["--permission-mode", "dontAsk"]):
            self.assertIn(" ".join(pair), " ".join(argv[1:]), argv)
        review = self.repo.read(".runs/F-9/plan-review.md")
        self.assertRegex(review, r"^reviewer: claude claude-opus-5-6 at high \(read-only\), [-\d]+, plan\n")

    def test_the_prompt_is_the_reviewer_persona_then_the_packet(self):
        self.review("--chief", "claude", "--stage", "merge")
        prompt = self.called()["argv"][-1]
        persona = (GOAL.parents[1] / "agents" / "reviewer.md").read_text().split("---\n", 2)[2].lstrip("\n")
        self.assertTrue(prompt.startswith(persona), prompt[:200])
        self.assertTrue(prompt.endswith("Review the milestone diff.\n"))

    def test_a_review_the_done_check_accepts(self):
        self.repo.close()
        (self.repo.dir / ".runs/F-9/review.md").unlink()
        self.review("--chief", "claude", "--stage", "merge")
        self.repo.edit(".runs/F-9/review.md", "reviewed: abc", f"reviewed: {self.repo.git('rev-parse', 'HEAD')}")
        self.assertRowOk(8)

    def test_a_review_wrapped_in_a_fence_is_unwrapped(self):
        res = self.review("--chief", "codex", "--stage", "merge", FAKE_FENCE="1")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        review = self.repo.read(".runs/F-9/review.md")
        self.assertTrue(review.startswith("reviewer: claude claude-opus-5-6 at high"), review)
        self.assertNotIn("```", review)

    def test_no_verdict_fails_and_writes_no_review(self):
        res = self.review("--chief", "codex", "--stage", "merge", FAKE_NO_VERDICT="1")
        self.assertEqual(res.returncode, 1)
        self.assertIn("without a verdict: line", res.stderr)
        self.assertFalse(self.repo.path(".runs/F-9/review.md").exists())

    def test_ambiguous_reviewer_fails_without_writing_evidence(self):
        res = self.review("--chief", "claude", "--stage", "merge", FAKE_DUPLICATE="1")
        self.assertEqual(res.returncode, 1)
        self.assertIn("multiple reviewer lines", res.stderr)
        self.assertFalse(self.repo.path(".runs/F-9/review.md").exists())

    def test_an_existing_review_is_never_overwritten(self):
        self.repo.write(".runs/F-9/review.md", "closures\n")
        res = self.review("--chief", "claude", "--stage", "merge")
        self.assertEqual(res.returncode, 1)
        self.assertIn("exists; move it aside", res.stderr)
        self.assertEqual(self.repo.read(".runs/F-9/review.md"), "closures\n")
        self.assertFalse(self.argv.exists(), "no reviewer ran")


BLOCKED = "verdict: BLOCK\n## Findings\n- [ ] BLOCKING R1 the beta value is wrong\n  paths: src/b/y.py\n"
DIFFERS = "holds content the merge review did not read; run goal.py review --stage fix"


class FixReviewTest(ReviewerCase):
    """Row 8 judges the content that merges: it is what the merge review read, or a fix review passed it."""
    def setUp(self):
        super().setUp()
        self.repo.close()

    def row8(self):
        return goal.review_findings(goal.Ctx(self.repo.dir, self.repo.dir / PLAN))

    def fix_stage(self, **extra):
        extra.setdefault("FAKE_REVIEWED", self.repo.git("rev-parse", "HEAD"))
        return self.review("--chief", "claude", "--stage", "fix", **extra)

    def key_path(self):
        return self.repo.path(f".runs/F-9/fix-review-{self.repo.fix_key()}.md")

    def change(self, value="2"):
        return self.fix("src/b/y.py", f"B = {value}\n", "[T2] more beta")

    def test_changed_content_needs_a_passing_fix_review(self):
        plan, base = self.repo.path(PLAN), self.repo.git("rev-parse", "HEAD")

        def in_plan(old, new):
            return lambda: self.repo.edit(PLAN, old, new)
        refused = {
            "[T2][R1] fix the finding": lambda: self.repo.write("src/b/y.py", "B = 2\n"),
            "[T2] fix the gate failure": lambda: self.repo.write("tests/test_a.py", self.repo.read("tests/test_a.py") + "\n"),
            "F-9: record a decision": lambda: self.repo.write("src/b/z.py", "Z = 1\n"),
            "F-9: widen writes": in_plan("writes: src/c/**", "writes: src/c/**, src/d/**"),
            "F-9: duplicate field": in_plan("writes: src/c/**\n", "writes: src/c/**\nwrites: src/c/**\n"),
            "F-9: file mode": lambda: plan.chmod(0o755),
        }
        for subject, edit in refused.items():
            with self.subTest(subject):
                edit()
                sha = self.repo.commit(subject)
                self.assertRow(8, f"{sha[:10]} after reviewed: {DIFFERS}")
                rel = self.repo.fix_review("- [ ] BLOCKING R1 still wrong\n", "BLOCK")
                self.assertRow(8, f"{rel.rsplit('/', 1)[1]} says BLOCK")
                self.repo.fix_review()
                self.assertRowOk(8)
                self.repo.git("reset", "-q", "--hard", base)
        for edit in (lambda: self.repo.tick("T3"), in_plan("fixture decision.\n", "fixture decision.\n- another.\n"),
                     lambda: self.repo.write(PLAN, self.repo.read(PLAN) + "\n- T3 waits for the founder.\n")):
            edit()
            self.repo.commit("a name that says nothing")
            self.assertRowOk(8)
        in_plan("- another.\n", "- another.\f## Tasks\n")()  # parse_plan ends a line at a form feed too
        self.repo.commit("F-9: a section inside a decision")
        self.assertRow(8, DIFFERS)

    def test_a_merge_cannot_hide_unreviewed_content(self):
        base = self.repo.git("rev-parse", "HEAD")
        self.repo.git("checkout", "-q", "-b", "side")
        side = self.fix("src/b/side.py", "S = 1\n", "[T2] unreviewed")
        self.repo.git("checkout", "-q", "main")
        main = self.change()
        self.repo.fix_review()
        self.assertRowOk(8)
        for left, right in ((main, side), (side, main)):
            for tree, reviewed in ((self.repo.tree(main), True), (self.repo.tree(side), False), (self.repo.tree(base), True)):
                sha = self.repo.git("commit-tree", tree, "-p", left, "-p", right, "-m", "F-9: merge")
                self.repo.git("reset", "-q", "--hard", sha)
                with self.subTest(first_parent=left, reviewed=reviewed):
                    self.assertEqual(self.row8(), [] if reviewed else [f"{sha[:10]} after reviewed: {DIFFERS}"])
        self.repo.git("reset", "-q", "--hard", main)
        self.repo.git("merge", "-q", "--no-edit", "side")
        self.assertRow(8, DIFFERS)

    def test_gate_history_does_not_change_the_rule(self):
        log = self.repo.path(".runs/F-9/checks.jsonl")
        sha = self.change()
        histories = [None, "", "not json\n", *(json.dumps(
            {"label": "receipt", "command": FULL, "tree": self.repo.tree(), "verdict": v}) + "\n" for v in ("PASS", "FAIL"))]
        for reviewed in (False, True):
            if reviewed:
                self.repo.fix_review()
            for text in histories:
                log.unlink(missing_ok=True)
                if text is not None:
                    log.write_text(text)
                with self.subTest(reviewed=reviewed, history=text):
                    self.assertEqual(self.row8(), [] if reviewed else [f"{sha[:10]} after reviewed: {DIFFERS}"])

    def test_one_verdict_per_content(self):
        def refused(verdict):
            path = self.key_path()
            before = path.read_bytes()
            self.argv.unlink(missing_ok=True)
            res = self.fix_stage(FAKE_BODY=BLOCKED if verdict == "PASS" else "verdict: PASS\n")
            self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
            self.assertIn(f"{path.name} already says {verdict}", res.stderr)
            self.assertFalse(self.argv.exists(), "no reviewer ran")
            self.assertEqual(path.read_bytes(), before)
        first = self.change()
        self.assertEqual(self.fix_stage(FAKE_BODY=BLOCKED).returncode, 0)
        refused("BLOCK")
        self.repo.commit("[T2] empty")
        refused("BLOCK")
        self.repo.tick("T3")
        self.repo.commit("[T3] gamma")
        refused("BLOCK")
        self.assertRow(8, "says BLOCK")
        self.change("3")
        res = self.fix_stage()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        refused("PASS")
        self.assertRowOk(8)
        passed = self.key_path()
        self.change("2")
        refused("BLOCK")
        self.assertRow(8, "says BLOCK")
        self.change("3")
        self.assertRowOk(8)
        self.repo.review("No findings.\n", first)
        self.assertRow(8, DIFFERS)
        self.key_path().write_bytes(passed.read_bytes())
        self.assertRow(8, f"{self.key_path().name} is not valid")

    def test_a_damaged_review_neither_counts_nor_blocks_a_retry(self):
        self.change("3")
        other = self.repo.path(self.repo.fix_review()).read_bytes()
        end = self.change()
        path = self.repo.path(self.repo.fix_review("- [ ] R2 a nit\n"))
        good, reviewed = path.read_text(), self.repo.reviewed()
        body = good[:good.index("sha256: ")]

        def forged(old, new):
            self.assertIn(old, body)
            return seal(body.replace(old, new, 1)).encode()
        lines = good.splitlines(keepends=True)
        damaged = {f"cut at line {n}": "".join(lines[:n]).encode() for n in range(len(lines))}
        damaged |= {
            "no final newline": good[:-1].encode(),
            "edited": good.replace("a nit", "a hit").encode(),
            "appended": good.encode() + b"- [ ] BLOCKING R3 late\n",
            "not text": b"\xff\xfe" + good.encode(),
            "wrong model": forged("gpt-6.3-astra", "gpt-6-astra"),
            "wrong stage": forged(", fix\n", ", merge\n"),
            "two reviewers": forged("range: ", "reviewer: another\nrange: "),
            "range from elsewhere": forged(f"range: {reviewed}", f"range: {end}"),
            "range to elsewhere": forged(f"..{end}", f"..{reviewed}"),
            "range and reviewed: elsewhere": seal(body.replace(end, reviewed)).encode(),
            "no such commit": seal(body.replace(end, "0" * 40)).encode(),
            "wrong reviewed:": forged(f"reviewed: {end}", f"reviewed: {reviewed}"),
            "two verdicts": forged("verdict: PASS\n", "verdict: PASS\nverdict: BLOCK\n"),
            "copied from other content": other,
            "PASS with an open BLOCKING line": forged("- [ ] R2", "- [ ] BLOCKING R2"),
            "BLOCK without one": forged("verdict: PASS", "verdict: BLOCK"),
        }
        self.assertEqual(self.row8(), [])
        for name, data in damaged.items():
            with self.subTest(name):
                path.write_bytes(data)
                why = self.row8()
                self.assertEqual(len(why), 1, why)
                self.assertRegex(why[0], rf"after reviewed: {path.name} is not valid \(.+\); run goal.py review --stage fix$")
        aside = lambda: sorted(p.name for p in path.parent.glob("*.damaged-*"))  # noqa: E731
        for extra in ({"FAKE_NO_VERDICT": "1"}, {"FAKE_DURING": "exit 3"}, {"FAKE_DUPLICATE": "1"}, {"FAKE_REVIEWED": reviewed},
                      {"FAKE_BODY": BLOCKED.replace("BLOCK\n", "PASS\n")}):
            with self.subTest(extra):
                self.assertEqual(self.fix_stage(**extra).returncode, 1)
                self.assertEqual((path.read_bytes(), aside()), (data, []), "a refused result publishes nothing")
        for n, name in enumerate(("cut at line 3", "copied from other content"), 1):
            path.write_bytes(damaged[name])
            res = self.fix_stage()
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual(aside(), [f"{path.name}.damaged-{k}" for k in range(1, n + 1)])
            self.assertEqual(path.with_name(f"{path.name}.damaged-{n}").read_bytes(), damaged[name])
            self.assertRowOk(8)

    def wait_for(self, ready):
        end = time.monotonic() + 30
        while not ready():
            self.assertLess(time.monotonic(), end, "timed out")
            time.sleep(0.02)

    def start_review(self, during):
        """A PASS review of HEAD in the background, whose reviewer runs `during` before it answers."""
        proc = subprocess.Popen(
            [sys.executable, str(GOAL), "review", "--chief", "claude", "--stage", "fix"], cwd=self.repo.dir,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
            env=env(PATH=f"{self.bin}{os.pathsep}{os.environ['PATH']}", FAKE_ARGV=str(self.bin / "slow.json"),
                    FAKE_REVIEWED=self.repo.git("rev-parse", "HEAD"), FAKE_DURING=during))
        self.addCleanup(lambda: proc.poll() is None and (proc.kill(), proc.communicate()))
        return proc

    def test_concurrent_reviews_keep_the_first_verdict(self):
        for damaged in (False, True):
            with self.subTest(damaged=damaged):
                self.change("damaged" if damaged else "2")
                path, started, release = self.key_path(), self.bin / "started", self.bin / "release"
                [p.unlink(missing_ok=True) for p in (started, release)]
                if damaged:
                    path.write_text("reviewer: cut off\n")
                late = self.start_review(f"touch {started}; while [ ! -e {release} ]; do sleep 0.02; done")
                self.wait_for(started.exists)
                res = self.fix_stage(FAKE_BODY=BLOCKED)
                self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
                first = path.read_bytes()
                release.touch()
                _out, err = late.communicate(timeout=60)
                self.assertEqual(late.returncode, 1, err)
                self.assertIn(f"{path.name} already says BLOCK", err)
                self.assertEqual(path.read_bytes(), first)
                self.assertEqual(len(list(path.parent.glob(f"{path.name}.damaged-*"))), int(damaged))
                self.assertRow(8, "says BLOCK")
        # The look and the rename are one step: a call that finds the lock held looks again once it has it.
        self.change("locked")
        path, answered = self.key_path(), self.bin / "answered"
        with open(self.repo.path(".runs/F-9/fix-review.lock"), "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            late = self.start_review(f"touch {answered}")
            self.wait_for(answered.exists)
            time.sleep(1)
            self.assertIsNone(late.poll(), "the call published without the lock")
            self.assertFalse(path.exists())
            self.repo.fix_review("- [ ] BLOCKING R1 wrong\n", "BLOCK")
            first = path.read_bytes()
        self.assertEqual((late.communicate(timeout=60) and late.returncode, path.read_bytes()), (1, first))

    def test_the_reviewer_gets_the_whole_difference_by_path(self):
        self.repo.edit(PLAN, "touches: [none]", "touches: [auth]")
        self.repo.path("asset.bin").write_bytes(bytes(range(256)) * 8)
        self.repo.commit("F-9: before the review")
        self.repo.review("No findings.\n")
        reviewed = self.repo.reviewed()
        self.change("0")
        earlier = self.repo.path(self.repo.fix_review("- [ ] BLOCKING R1 wrong\n", "BLOCK"))
        self.repo.path("asset.bin").write_bytes(bytes(range(255, -1, -1)) * 8)
        self.repo.write("src/b/big.py", "".join(f"V{n} = 'a line of the large change'\n" for n in range(60_000)))
        self.repo.write(".gitattributes", "src/b/*.py diff=hide\n")
        for key, value in (("diff.hide.textconv", "true"), ("diff.external", "true"), ("color.ui", "always")):
            self.repo.git("config", key, value)
        head = self.change()
        self.repo.write(".runs/F-9/fix-review-packet.md", f"range: {head}..{head}\nThe chief's context.\n")
        res = self.fix_stage()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        path = self.key_path()
        diff = path.with_suffix(".diff")
        self.assertGreater(diff.stat().st_size, 2_000_000)
        copy = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, copy, ignore_errors=True)
        for args in (["clone", "-q", str(self.repo.dir), "."], ["checkout", "-q", reviewed],
                     ["apply", "--index", str(diff)]):
            subprocess.run(["git", *args], cwd=copy, env=env(), check=True, capture_output=True)
        tree = subprocess.run(["git", "write-tree"], cwd=copy, env=env(), check=True, capture_output=True, text=True)
        self.assertEqual(tree.stdout.strip(), self.repo.tree(), "the diff rebuilds HEAD, binary bytes included")
        prompt = self.called()["argv"][-1]
        self.assertLess(len(prompt), 20_000)
        for text in (str(diff), str(self.repo.path(".runs/F-9/review.md")), str(earlier),
                     str(path.with_suffix(".checklist.md")), f"{reviewed}..{head}",
                     str(path.with_suffix(".commits")), "The chief's context."):
            self.assertIn(text, prompt)
        self.assertRegex(path.with_suffix(".commits").read_text(), rf"(?m)^{head[:7]}\w* \[T2\] more beta$")
        self.assertIn(f"\nrange: {reviewed}..{head}\n", path.read_text())
        self.assertRowOk(8)
        moved = self.change("4")
        path = self.key_path()
        res = self.fix_stage(FAKE_DURING="git -c user.name=F -c user.email=f@example.invalid commit -q --allow-empty -m moved")
        self.assertEqual(res.returncode, 1)
        self.assertIn("HEAD moved", res.stderr)
        self.assertNotEqual(self.repo.git("rev-parse", "HEAD"), moved)
        self.assertFalse(path.exists())

    def test_the_fix_stage_needs_a_clean_tree_and_changed_content(self):
        for setup, text in ((lambda: None, "nothing to review"),
                            (lambda: self.repo.write("src/b/y.py", "B = 2\n"), "uncommitted"),
                            (lambda: self.repo.path(".runs/F-9/review.md").unlink(), "review.md")):
            setup()
            with self.subTest(text):
                res = self.fix_stage()
                self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
                self.assertIn(text, res.stderr)
                self.assertFalse(self.argv.exists(), "no reviewer ran")

    def test_unreadable_valid_block_cannot_be_replaced(self):
        self.change()
        self.assertEqual(self.fix_stage(FAKE_BODY=BLOCKED).returncode, 0)
        path = self.key_path()
        before = path.read_bytes()
        path.chmod(0)
        self.addCleanup(path.chmod, 0o644)
        self.argv.unlink(missing_ok=True)
        res = self.fix_stage()
        self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
        self.assertIn(f"{path.name} cannot be read", res.stderr)
        self.assertFalse(self.argv.exists(), "no reviewer ran")
        self.assertRow(8, f"{path.name} cannot be read")
        path.chmod(0o644)
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(list(path.parent.glob("*.damaged-*")), [])
        self.assertRow(8, "says BLOCK")

    def test_large_commit_list_still_launches_fix_review(self):
        self.repo.write("src/b/y.py", "B = 2\n")
        self.repo.git("add", "-A")
        message = self.bin / "message"
        message.write_text("[T2] " + "x" * 3_000_000 + "\n")
        self.repo.git("commit", "-q", "-F", str(message))
        res = self.fix_stage()
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        commits = self.key_path().with_suffix(".commits")
        self.assertGreater(commits.stat().st_size, 3_000_000)
        prompt = self.called()["argv"][-1]
        self.assertLess(len(prompt), 20_000)
        self.assertIn(str(commits), prompt)
        self.assertRowOk(8)

    def test_claude_fix_reviewer_can_read_installed_security_checklist(self):
        self.repo.edit(PLAN, "touches: [none]", "touches: [data]")
        self.repo.commit("F-9: before the review")
        self.repo.review("No findings.\n")
        head = self.change()
        res = self.review("--chief", "codex", "--stage", "fix", FAKE_REVIEWED=head)
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        called = self.called()
        self.assertEqual(Path(called["argv"][0]).name, "claude")
        copy = self.key_path().with_suffix(".checklist.md")
        installed = GOAL.parents[1] / "references/security-checklist.md"
        self.assertTrue(copy.is_relative_to(self.repo.dir), "inside the checkout, the only directory the reviewer may read")
        self.assertEqual(copy.read_bytes(), installed.read_bytes())
        self.assertIn(str(copy), called["argv"][-1])
        self.assertNotIn(str(installed), called["argv"][-1])

    def test_non_task_checkbox_change_requires_fix_review(self):
        self.repo.edit(PLAN, "## Tasks\n", "## Notes\n\n### [ ] T1example\n### [ ] T1 — one\n\n## Tasks\n")
        self.repo.commit("F-9: before the review")
        self.repo.review("No findings.\n")
        self.assertRowOk(8)
        for old, new in (("### [ ] T1example", "### [x] T1example"), ("### [ ] T1 — one", "### [x] T1 — one")):
            with self.subTest(old):
                self.repo.edit(PLAN, old, new)
                self.repo.commit("F-9: a tick outside the tasks")
                self.assertRow(8, DIFFERS)
                self.repo.review("No findings.\n")

    def test_fix_stage_requires_pinned_merge_review(self):
        head = self.change()
        for text in (f"reviewed: {self.repo.reviewed()}\n",
                     f"reviewer: someone (read-only), 2026-01-01, merge\nreviewed: {self.repo.reviewed()}\nverdict: PASS\n"):
            with self.subTest(text):
                self.repo.write(".runs/F-9/review.md", text)
                res = self.fix_stage()
                self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
                self.assertIn("pinned merge reviewer", res.stderr)
                self.assertFalse(self.argv.exists(), "no reviewer ran")
                self.assertEqual(list(self.repo.path(".runs/F-9").glob("fix-review-*")), [])
        self.assertEqual(self.repo.git("rev-parse", "HEAD"), head)

    def test_qualified_tasks_heading_exempts_task_ticks(self):
        # Sections are named as parse_plan names them: `## Tasks (M1)` is Tasks, `## Parked (later)` is Parked.
        for old, new in (("## Tasks\n", "## Tasks (M1)\n"), ("## Decisions\n", "## Decisions (dated)\n"), ("## Parked\n", "## Parked (later)\n")):
            self.repo.edit(PLAN, old, new)
        self.repo.commit("F-9: before the review")
        self.repo.review("No findings.\n")
        self.assertRowOk(8)
        tick = re.search(r"(?m)^### \[x\] T1 .*$", self.repo.read(PLAN))[0]
        for old, new, row in ((tick, tick.replace("[x]", "[!]"), None), ("## Decisions (dated)\n", "## Decisions (dated)\n- another.\n", None),
                              ("## Parked (later)\n", "## Parked (later)\n- T1 waits.\n", None), (tick.replace("[x]", "[!]"), tick + " more", DIFFERS)):
            with self.subTest(new):
                self.repo.edit(PLAN, old, new)
                self.repo.commit("F-9: a plan edit")
                self.assertEqual(self.row8(), [] if row is None else [f"{self.repo.git('rev-parse', 'HEAD')[:10]} after reviewed: {row}"])

    def test_concurrent_fix_reviews_preserve_complete_security_checklist(self):
        # A second call's copy never truncates the file a first call's reviewer is reading: it is renamed into place whole.
        self.repo.edit(PLAN, "touches: [none]", "touches: [auth]")
        self.repo.commit("F-9: before the review")
        self.repo.review("No findings.\n")
        self.change()
        ctx = goal.Ctx(self.repo.dir, self.repo.dir / PLAN)
        reviewed, head, key = goal.fix_question(ctx)
        out = ctx.runs / f"fix-review-{key}.md"
        whole = (GOAL.parents[1] / "references/security-checklist.md").read_bytes()
        goal.fix_prompt(ctx, reviewed, head, out, "")
        checklist = out.with_suffix(".checklist.md")
        self.assertEqual(checklist.read_bytes(), whole)
        from unittest import mock
        seen = []

        def half_copied(src, dst):
            Path(dst).write_bytes(whole[:10])
            seen.append((Path(dst), checklist.read_bytes()))
            Path(dst).write_bytes(whole)
        with mock.patch.object(goal.shutil, "copyfile", half_copied), open(checklist, "rb") as first_reader:
            goal.fix_prompt(ctx, reviewed, head, out, "")
            self.assertEqual(first_reader.read(), whole)
        self.assertEqual([(dst != checklist, data) for dst, data in seen], [(True, whole)])
        self.assertEqual(checklist.read_bytes(), whole)
        self.assertEqual(sorted(p.name for p in ctx.runs.glob("fix-review-*")),
                         sorted(f"fix-review-{key}.{end}" for end in ("diff", "commits", "checklist.md")))

    def test_frontmatter_is_never_exempt(self):
        # A line that looks like a section heading inside the frontmatter starts no section, as in parse_plan.
        self.repo.edit(PLAN, "touches: [none]", "## Parked\ntouches: [none]")
        self.repo.commit("F-9: before the review")
        self.repo.review("No findings.\n")
        self.assertRowOk(8)
        self.repo.edit(PLAN, "touches: [none]", "touches: [auth]")
        self.repo.commit("F-9: a frontmatter edit")
        self.assertRow(8, DIFFERS)

    def test_a_closure_must_name_its_own_finding(self):
        self.repo.write("tests/test_a.py", self.repo.read("tests/test_a.py") + "\n")
        sha = self.change()
        self.repo.git("commit", "-q", "--amend", "-m", "[T2][R2] fix the other finding")
        sha = self.repo.git("rev-parse", "HEAD")
        for rid, ok in (("R1", False), ("R2", True)):
            self.repo.review(f"- [x] BLOCKING {rid} defect\n- [x] {rid} resolved-by {sha} "
                             "closes tests/test_a.py::test_value\n", "HEAD~1")
            self.repo.fix_review()
            if ok:
                self.assertRowOk(8)
            else:
                self.assertRow(8, f"{rid}: {sha}'s subject does not name [Tn][{rid}]")

    def test_blocks_are_counted_per_merge_review(self):
        reviewed = self.repo.reviewed()
        first = self.change("0")
        self.repo.review("No findings.\n", first)
        self.change("1")
        self.assertIn("review: 1 BLOCK on this merge review\n", self.fix_stage(FAKE_BODY=BLOCKED).stdout)
        self.repo.review("No findings.\n", reviewed)
        for n, (value, body) in enumerate((("2", BLOCKED), ("3", BLOCKED), ("4", "verdict: PASS\n")), 1):
            self.change(value)
            res = self.fix_stage(FAKE_BODY=body)
            self.assertIn(f"review: {min(n, 2)} BLOCK on this merge review\n", res.stdout, res.stderr)

    def test_the_key_encoding_is_fixed(self):
        self.repo.git("rm", "-rq", ".")
        shutil.rmtree(self.repo.path(".runs"))
        self.repo.write("tool.sh", "true\n")
        self.repo.path("tool.sh").chmod(0o755)
        self.repo.write(PLAN, "# plan\n\n## Tasks\n\n### [x] T1 — one\nwrites: a\n\n## Decisions\n\n- d\n\n## Parked\n\n- p\n")
        self.repo.commit("a small tree")
        self.assertEqual(goal.content_key(self.repo.dir, PLAN, "a" * 40, "HEAD"), "3febd954e8b8403a")

    def test_the_packet_lists_fix_reviews(self):
        self.change("0")
        blocked = self.repo.fix_review("- [ ] BLOCKING R1 the beta value is wrong\n", "BLOCK")
        self.change()
        passed = self.repo.fix_review("- [ ] R2 a nit\n")
        self.repo.write(f".runs/F-9/fix-review-{'0' * 16}.md", "reviewer: cut off\n- [ ] R9 damaged\n")
        res = self.repo.goal("packet")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        body = self.repo.read(".runs/F-9/packet.md").split("Fix reviews:\n", 1)[1].split("\n\n", 1)[0]
        self.assertEqual(sorted(re.split(r"\n(?=fix-)", body)), sorted([
            f"{blocked.rsplit('/', 1)[1]}: BLOCK\n- [ ] BLOCKING R1 the beta value is wrong",
            f"{passed.rsplit('/', 1)[1]}: PASS\n- [ ] R2 a nit"]))



def jsonl(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))


class FixtureTest(unittest.TestCase):
    def test_fixture_runs_use_a_scratch_home(self):
        e = env()
        self.assertNotEqual(Path(e["HOME"]).resolve(), Path.home().resolve())
        self.assertTrue(Path(e["CODEX_HOME"]).is_relative_to(e["HOME"]))
        self.assertNotEqual(e["CODEX_HOME"], os.environ.get("CODEX_HOME"))
        self.assertEqual(env(HOME="/elsewhere")["HOME"], "/elsewhere")


class CostTest(RepoCase):
    """Transcripts planted under a scratch HOME and CODEX_HOME; the numbers are synthetic."""

    def setUp(self):
        super().setUp()
        self.home = Path(tempfile.mkdtemp(prefix="goal-home-"))
        self.addCleanup(shutil.rmtree, self.home, True)
        self.codex = self.home / "codex"
        approved = datetime.fromisoformat(self.repo.git("log", "-1", "--format=%cI", "goal/F-9/approved"))
        self.before, self.after = (
            (approved + timedelta(hours=h)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z") for h in (-24, 1))

    def cost(self, *args):
        return self.repo.goal(*args, HOME=str(self.home), CODEX_HOME=str(self.codex))

    def plant(self):
        slug = re.sub(r"[^A-Za-z0-9]", "-", str(self.repo.dir))
        usage = lambda i, c, r, o: {"input_tokens": i, "cache_creation_input_tokens": c,  # noqa: E731
                                    "cache_read_input_tokens": r, "output_tokens": o}
        msg = lambda t, mid, u: {"type": "assistant", "timestamp": t, "message": {"id": mid, "usage": u}}  # noqa: E731
        jsonl(self.home / ".claude" / "projects" / slug / "s1.jsonl", [
            {"type": "user", "timestamp": self.after, "message": {"role": "user"}},
            msg(self.before, "m0", usage(1000, 1000, 1000, 1000)),
            msg(self.after, "m1", usage(10, 20, 30, 5)),
            msg(self.after, "m1", usage(10, 20, 30, 5)),  # the same response's next content block
            msg(self.after, "m2", usage(1, 2, 3, 4))])
        jsonl(self.home / ".claude" / "projects" / slug / "s1" / "subagents" / "agent-x.jsonl", [
            msg(self.after, "m3", usage(100, 200, 300, 40)),
            msg(self.after, "m2", usage(1, 2, 3, 4))])  # the top-level file's m2 again: counted once
        jsonl(self.home / ".claude" / "projects" / "-elsewhere" / "s2.jsonl", [msg(self.after, "m9", usage(7, 7, 7, 7))])
        meta = lambda cwd: {"type": "session_meta", "timestamp": self.before, "payload": {"cwd": cwd}}  # noqa: E731
        self.count = lambda t, i, o, tin, tout: {"type": "event_msg", "timestamp": t, "payload": {  # noqa: E731
            "type": "token_count", "info": {"last_token_usage": {"input_tokens": i, "cached_input_tokens": 1,
                                                                 "output_tokens": o},
                                            "total_token_usage": {"input_tokens": tin, "output_tokens": tout}}}}
        self.meta, count = meta, self.count
        jsonl(self.codex / "sessions" / "2026" / "01" / "02" / "rollout-a.jsonl", [
            meta(str(self.repo.dir)), count(self.before, 500, 500, 500, 500), count(self.after, 100, 7, 600, 507),
            count(self.after, 200, 8, 800, 515)])
        jsonl(self.codex / "sessions" / "2026" / "01" / "02" / "rollout-b.jsonl", [
            meta(str(self.home)), count(self.after, 9, 9, 9, 9)])

    def test_sums_planted_transcripts_since_the_approval(self):
        self.plant()
        res = self.cost("cost")
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertEqual(res.stdout.splitlines(), ["claude: input 666 output 49 (2 transcripts)",
                                                   "codex: input 300 output 15 (1 transcripts)"])
        early = subprocess.run(["git", "commit-tree", "HEAD^{tree}", "-m", "early"], cwd=self.repo.dir, check=True,
                               env=env(GIT_COMMITTER_DATE="2000-01-01T00:00:00Z"), capture_output=True, text=True)
        res = self.cost("cost", "--since", early.stdout.strip())
        self.assertEqual(res.stdout.splitlines(), ["claude: input 3666 output 1049 (2 transcripts)",
                                                   "codex: input 800 output 515 (1 transcripts)"])

    def test_repeated_codex_usage_notifications_count_once(self):
        self.plant()
        path = self.codex / "sessions" / "2026" / "01" / "02" / "rollout-a.jsonl"
        rows = [json.loads(l) for l in path.read_text().splitlines()]
        rows += [rows[-1], rows[-1]]  # Codex re-emits a token_count whose totals have not moved
        jsonl(path, rows)
        res = self.cost("cost")
        self.assertEqual(res.stdout.splitlines()[1], "codex: input 300 output 15 (1 transcripts)", res.stderr)

    def test_repository_cost_includes_subdirectory_and_worktree_sessions(self):
        self.plant()
        slug = re.sub(r"[^A-Za-z0-9]", "-", str(self.repo.dir))
        usage = {"input_tokens": 1, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0, "output_tokens": 1}
        for sub in ("install", ".claude/worktrees/agent-1"):  # a session opened in a subdirectory, a builder's worktree
            jsonl(self.home / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(self.repo.dir / sub)) / "s.jsonl",
                  [{"type": "assistant", "timestamp": self.after, "message": {"id": f"m-{sub}", "usage": usage}}])
            jsonl(self.codex / "sessions" / "2026" / "01" / "03" / f"rollout-{len(sub)}.jsonl",
                  [self.meta(str(self.repo.dir / sub)), self.count(self.after, 1, 1, 1, 1)])
        jsonl(self.home / ".claude" / "projects" / f"{slug}2" / "s.jsonl",  # a sibling: its slug is not <slug>-…
              [{"type": "assistant", "timestamp": self.after, "message": {"id": "m-sibling", "usage": usage}}])
        jsonl(self.codex / "sessions" / "2026" / "01" / "03" / "rollout-sibling.jsonl",
              [self.meta(str(self.repo.dir) + "2"), self.count(self.after, 1, 1, 1, 1)])
        res = self.cost("cost")
        self.assertEqual(res.stdout.splitlines(), ["claude: input 668 output 51 (4 transcripts)",
                                                   "codex: input 302 output 17 (3 transcripts)"], res.stderr)

    def test_codex_usage_before_the_session_meta_record_still_counts(self):
        self.plant()
        path = self.codex / "sessions" / "2026" / "01" / "02" / "rollout-a.jsonl"
        rows = [json.loads(l) for l in path.read_text().splitlines()]
        jsonl(path, [self.count(self.after, 1, 1, 1, 1), *rows])  # a usage record ahead of session_meta: in the window
        res = self.cost("cost")
        self.assertEqual(res.stdout.splitlines()[1], "codex: input 301 output 16 (1 transcripts)", res.stderr)

    def test_nothing_planted_prints_unknown_for_each_harness(self):
        res = self.cost("cost")
        self.assertEqual((res.returncode, res.stdout), (0, "claude: unknown\ncodex: unknown\n"), res.stderr)

    def test_packet_reports_the_cost(self):
        self.plant()
        self.cost("packet")
        packet = self.repo.read(".runs/F-9/packet.md")
        self.assertIn("\nCost:\nclaude: input 666 output 49 (2 transcripts)\ncodex: input 300 output 15 (1 transcripts)\n",
                      packet)


class CleanupTest(RepoCase):
    """goal.py own and cleanup against a bare origin; a builder is a linked worktree under .claude/worktrees/."""

    def setUp(self):
        super().setUp()
        self.tmp = Path(os.path.realpath(tempfile.mkdtemp(prefix="goal-cleanup-")))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.origin = self.tmp / "origin.git"
        self.repo.git("init", "-q", "--bare", str(self.origin))
        self.repo.git("remote", "add", "origin", str(self.origin))
        self.repo.write(".gitignore", self.repo.read(".gitignore") + "/.claude/\n")
        self.repo.commit("ignore nested worktrees")
        self.repo.git("branch", "elsewhere")
        self.repo.git("tag", "v-old")
        self.repo.git("push", "-q", "origin", "main", "elsewhere", "v-old")
        self.repo.git("tag", "-d", "v-old")
        self.record = self.repo.path(".runs/F-9/worktrees.jsonl")

    def builder(self, x, change=True):
        """Worktree .claude/worktrees/agent-<x> on branch worktree-agent-<x>, with src/<x>.py staged when change."""
        path = self.repo.dir / ".claude" / "worktrees" / f"agent-{x}"
        self.repo.git("worktree", "add", "-q", "-b", f"worktree-agent-{x}", str(path))
        if change:
            (path / "src").mkdir(exist_ok=True)
            (path / "src" / f"{x}.py").write_text(f"{x.upper()} = 1\n")
            self.repo.git("-C", str(path), "add", f"src/{x}.py")
        return path

    def land(self, x):
        self.repo.write(f"src/{x}.py", f"{x.upper()} = 1\n")
        self.repo.commit(f"[T1] land {x}")
        self.repo.git("push", "-q", "origin", "main")

    def sample(self):
        path = self.tmp / "sample"
        self.repo.git("worktree", "add", "-q", "--detach", str(path), "HEAD")
        return path

    def goal_in(self, cwd, *args):
        return subprocess.run([sys.executable, str(GOAL), *args], cwd=cwd, env=env(), capture_output=True,
                              text=True, timeout=120)

    def own(self, path):
        res = self.repo.goal("own", "--goal", "F-9", str(path))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        return res

    def cleanup(self, *args, code=0):
        res = self.repo.goal("cleanup", "--goal", "F-9", *args)
        self.assertEqual(res.returncode, code, res.stdout + res.stderr)
        return res.stdout.splitlines()

    def head(self, mode):
        return f"cleanup: {mode} for F-9 against origin/main at {self.repo.git('rev-parse', 'refs/remotes/origin/main')[:10]}"

    def rows(self):
        return [json.loads(l) for l in self.record.read_text().splitlines()]

    def exists(self, ref):
        return subprocess.run(["git", "rev-parse", "-q", "--verify", ref], cwd=self.repo.dir,
                              capture_output=True).returncode == 0

    def test_own_records_only_linked_worktrees_of_this_repository(self):
        a = self.builder("a")
        self.assertEqual(self.own(a).stdout, f"own: {a} (worktree-agent-a)\n")
        rows = self.rows()
        self.assertEqual(len(rows), 1)
        self.assertEqual(sorted(rows[0]), ["at", "branch", "head", "path"])
        self.assertEqual((rows[0]["path"], rows[0]["branch"], rows[0]["head"]),
                         (str(a), "worktree-agent-a", self.repo.git("rev-parse", "HEAD")))
        before = self.record.read_text()
        self.own(a)
        self.assertEqual(self.record.read_text(), before)
        other = Repo()
        self.addCleanup(other.cleanup)
        elsewhere = self.tmp / "other-wt"
        other.git("worktree", "add", "-q", "--detach", str(elsewhere))
        plain = self.tmp / "plain"
        plain.mkdir()
        for path in (self.repo.dir, plain, elsewhere):
            res = self.repo.goal("own", "--goal", "F-9", str(path))
            self.assertEqual((res.returncode, res.stdout, res.stderr),
                             (2, "", f"goal.py: {path} is not a linked worktree of this repository\n"))
        res = self.goal_in(a, "own", "--goal", "F-9", ".")  # the worktree holding the current directory
        self.assertEqual((res.returncode, res.stderr), (2, f"goal.py: {a} is not a linked worktree of this repository\n"))
        self.assertEqual(self.record.read_text(), before)

    def test_cleanup_removes_only_recorded_work_main_holds(self):
        a = self.builder("a")
        self.land("a")
        sample = self.sample()
        self.own(a)
        self.own(sample)
        self.repo.git("worktree", "add", "-q", "-b", "other-session", str(self.repo.dir / ".claude/worktrees/other-session"))
        self.repo.git("branch", "old-goal")
        self.repo.git("-C", str(self.origin), "branch", "-q", "-D", "elsewhere")
        tracking = self.repo.git("rev-parse", "refs/remotes/origin/elsewhere")
        self.assertEqual(self.cleanup(), [
            self.head("dry run"),
            "remove worktree .claude/worktrees/agent-a (changes already in origin/main)",
            "remove branch worktree-agent-a (merged)",
            f"remove worktree {sample} (merged)",
            "cleanup: 3 to remove, 0 kept"])
        self.assertEqual(self.repo.git("rev-parse", "refs/remotes/origin/elsewhere"), tracking)
        self.assertEqual(self.repo.git("tag", "-l", "v-old"), "")
        listed = self.repo.git("worktree", "list", "--porcelain")
        for path in (a, sample, self.repo.dir / ".claude/worktrees/other-session"):
            self.assertIn(f"worktree {path}\n", listed)
        for branch in ("worktree-agent-a", "other-session", "old-goal"):
            self.assertTrue(self.exists(f"refs/heads/{branch}"), branch)
        self.assertEqual(self.cleanup("--apply"), [
            self.head("apply"),
            "removed worktree .claude/worktrees/agent-a (changes already in origin/main)",
            "removed branch worktree-agent-a (merged)",
            f"removed worktree {sample} (merged)",
            "cleanup: 3 removed, 0 kept"])
        self.assertFalse(a.exists() or sample.exists())
        self.assertFalse(self.exists("refs/heads/worktree-agent-a"))
        self.assertTrue(self.exists("refs/heads/other-session") and self.exists("refs/heads/old-goal"))
        self.assertTrue((self.repo.dir / ".claude/worktrees/other-session").is_dir())
        self.assertEqual(self.repo.git("rev-parse", "refs/remotes/origin/elsewhere"), tracking)
        self.assertEqual(self.repo.git("tag", "-l", "v-old"), "")
        self.assertEqual(self.cleanup("--apply"), [self.head("apply"), "cleanup: 0 removed, 0 kept"])

    def test_cleanup_from_another_checkout_uses_the_ownership_record(self):
        a = self.builder("a", change=False)
        sample = self.sample()
        self.own(a)
        self.own(sample)
        res = self.goal_in(sample, "cleanup", "--goal", "F-9")
        self.assertEqual((res.returncode, res.stdout.splitlines()), (0, [
            self.head("dry run"),
            f"remove worktree {a} (merged)",
            "remove branch worktree-agent-a (merged)",
            f"keep worktree {sample}: in use here",
            "cleanup: 2 to remove, 1 kept"]), res.stderr)
        self.assertFalse((sample / ".runs").exists())

    def test_cleanup_keeps_recorded_work_main_lacks(self):
        git = lambda wt, *args: self.repo.git("-C", str(wt), *args)  # noqa: E731
        locked = self.builder("locked", change=False)
        (locked / "notes.txt").write_text("untracked\n")
        self.repo.git("worktree", "lock", str(locked))
        untracked = self.builder("untracked", change=False)
        (untracked / "notes.txt").write_text("untracked\n")
        staged = self.builder("staged")
        diff = git(staged, "diff", "--cached")
        commit = self.builder("commit", change=False)
        (commit / "src").mkdir()
        (commit / "src/commit.py").write_text("C = 1\n")
        git(commit, "add", "src/commit.py")
        git(commit, "commit", "-q", "-m", "unpushed")
        sub = self.builder("sub", change=False)
        git(sub, "update-index", "--add", "--cacheinfo", f"160000,{self.repo.git('rev-parse', 'HEAD')},sub")
        unstaged = self.builder("unstaged", change=False)
        (unstaged / "f.txt").write_text("A\n")
        (unstaged / "f.txt").write_text("B\n")
        git(unstaged, "add", "f.txt")
        (unstaged / "f.txt").write_text("A\n")
        paths = (locked, untracked, staged, commit, sub, unstaged)
        for path in paths:
            self.own(path)
        self.assertEqual(self.cleanup("--apply"), [
            self.head("apply"),
            "keep worktree .claude/worktrees/agent-locked: locked",
            "keep worktree .claude/worktrees/agent-untracked: untracked files",
            "keep worktree .claude/worktrees/agent-staged: staged changes not in origin/main",
            "keep worktree .claude/worktrees/agent-commit: 1 commit(s) not in origin/main",
            "keep worktree .claude/worktrees/agent-sub: submodules",
            "keep worktree .claude/worktrees/agent-unstaged: unstaged changes",
            "cleanup: 0 removed, 6 kept"])
        for path in paths:
            self.assertTrue(path.is_dir(), path)
        self.assertEqual(git(staged, "diff", "--cached"), diff)
        self.assertEqual(git(unstaged, "show", ":f.txt"), "B")

    def test_cleanup_keeps_recorded_branches_that_moved(self):
        c, d = self.builder("c", change=False), self.builder("d", change=False)
        self.own(c)
        self.own(d)
        self.repo.git("worktree", "remove", str(c))
        self.repo.git("worktree", "remove", str(d))
        self.repo.git("checkout", "-q", "worktree-agent-c")
        tip = self.repo.git("commit-tree", "worktree-agent-d^{tree}", "-p", "worktree-agent-d", "-m", "unpushed")
        self.repo.git("update-ref", "refs/heads/worktree-agent-d", tip)
        self.assertEqual(self.cleanup("--apply"), [
            self.head("apply"),
            "gone worktree .claude/worktrees/agent-c",
            "keep branch worktree-agent-c: current branch",
            "gone worktree .claude/worktrees/agent-d",
            "keep branch worktree-agent-d: 1 commit(s) not in origin/main",
            "cleanup: 0 removed, 2 kept"])
        self.assertTrue(self.exists("refs/heads/worktree-agent-c") and self.exists("refs/heads/worktree-agent-d"))

    def test_cleanup_retries_a_branch_whose_removal_failed(self):
        b = self.builder("b", change=False)
        self.own(b)
        common = Path(self.repo.git("rev-parse", "--path-format=absolute", "--git-common-dir"))
        lock = common / "refs" / "heads" / "worktree-agent-b.lock"
        lock.write_text("")
        out = self.cleanup("--apply", code=1)
        self.assertEqual(out[:2], [self.head("apply"), "removed worktree .claude/worktrees/agent-b (merged)"])
        self.assertTrue(out[2].startswith("cleanup: could not remove branch worktree-agent-b: "), out)
        self.assertEqual(out[3:], ["cleanup: 1 removed, 0 kept"])
        self.assertFalse(b.exists())
        self.assertFalse(any("branch_removed" in r for r in self.rows()))
        lock.unlink()
        self.assertEqual(self.cleanup("--apply"), [
            self.head("apply"), "removed branch worktree-agent-b (merged)", "cleanup: 1 removed, 0 kept"])
        self.assertFalse(self.exists("refs/heads/worktree-agent-b"))

    def test_cleanup_treats_a_deleted_worktree_directory_as_gone(self):
        e, other = self.builder("e", change=False), self.builder("other", change=False)
        self.own(e)
        shutil.rmtree(e)
        self.assertIn(f"worktree {e}\n", self.repo.git("worktree", "list", "--porcelain"))  # git still lists it
        self.assertEqual(self.cleanup(), [
            self.head("dry run"), "remove worktree .claude/worktrees/agent-e (directory gone)",
            "remove branch worktree-agent-e (merged)", "cleanup: 2 to remove, 0 kept"])
        res = self.repo.goal("cleanup", "--goal", "F-9", "--apply")
        self.assertEqual((res.returncode, res.stdout.splitlines(), res.stderr), (0, [
            self.head("apply"), "removed worktree .claude/worktrees/agent-e (directory gone)",
            "removed branch worktree-agent-e (merged)", "cleanup: 2 removed, 0 kept"], ""))
        listed = self.repo.git("worktree", "list", "--porcelain")
        self.assertNotIn(f"worktree {e}\n", listed)
        self.assertIn(f"worktree {other}\n", listed)
        self.assertFalse(self.exists("refs/heads/worktree-agent-e"))
        self.assertEqual([sorted(r) for r in self.rows()],
                         [["at", "branch", "head", "path"], ["path", "removed"], ["branch_removed", "path"]])

    def test_cleanup_keeps_a_locked_worktree_whose_directory_is_gone(self):
        f = self.builder("f", change=False)
        self.own(f)
        self.repo.git("worktree", "lock", str(f))
        shutil.rmtree(f)  # a locked worktree on a drive that is away: the lock keeps it
        self.assertEqual(self.cleanup("--apply"), [
            self.head("apply"), "keep worktree .claude/worktrees/agent-f: locked", "cleanup: 0 removed, 1 kept"])
        self.assertIn(f"worktree {f}\n", self.repo.git("worktree", "list", "--porcelain"))
        self.assertTrue(self.exists("refs/heads/worktree-agent-f"))

    def test_cleanup_completes_records_and_refuses_without_origin_main(self):
        self.assertEqual(self.cleanup(), [self.head("dry run"), "cleanup: 0 to remove, 0 kept"])
        e = self.builder("e", change=False)
        self.own(e)
        self.repo.git("worktree", "remove", str(e))
        self.repo.git("branch", "-q", "-D", "worktree-agent-e")
        self.assertEqual(self.cleanup("--apply"), [
            self.head("apply"), "gone worktree .claude/worktrees/agent-e", "cleanup: 0 removed, 0 kept"])
        self.assertEqual(self.cleanup("--apply"), [self.head("apply"), "cleanup: 0 removed, 0 kept"])
        bare = Repo()
        self.addCleanup(bare.cleanup)
        res = bare.goal("cleanup", "--goal", "F-9")
        self.assertEqual((res.returncode, res.stdout), (2, ""), res.stderr)
        self.assertTrue(res.stderr.startswith("goal.py: cleanup needs origin/main: "), res.stderr)

    def test_cleanup_refusal_quotes_gits_fatal_line(self):
        bare = Repo()
        self.addCleanup(bare.cleanup)
        res = bare.goal("cleanup", "--goal", "F-9")
        self.assertEqual((res.returncode, res.stderr),
                         (2, "goal.py: cleanup needs origin/main: fatal: 'origin' does not appear to be a git repository\n"))

    def test_cleanup_keeps_untracked_files_when_status_hides_them(self):
        self.repo.git("config", "status.showUntrackedFiles", "no")
        u = self.builder("u", change=False)
        (u / "notes.txt").write_text("untracked\n")
        self.own(u)
        self.assertEqual(self.cleanup("--apply"), [
            self.head("apply"), "keep worktree .claude/worktrees/agent-u: untracked files", "cleanup: 0 removed, 1 kept"])
        self.assertTrue((u / "notes.txt").is_file())

    def test_failed_cached_diff_prevents_removal(self):
        self.repo.git("config", "diff.external", str(self.tmp / "no-such-diff"))
        x = self.builder("x")
        self.own(x)
        self.assertEqual(self.cleanup("--apply"), [
            self.head("apply"), "keep worktree .claude/worktrees/agent-x: staged changes not in origin/main",
            "cleanup: 0 removed, 1 kept"])
        self.assertEqual(self.repo.git("-C", str(x), "diff-index", "--cached", "--name-only", "HEAD"), "src/x.py")

    def test_cleanup_preserves_changes_hidden_by_textconv(self):
        self.repo.write("f.doc", "one\n")
        self.repo.commit("[T1] land f.doc")
        self.repo.git("push", "-q", "origin", "main")
        info = Path(self.repo.git("rev-parse", "--path-format=absolute", "--git-common-dir")) / "info"
        info.mkdir(exist_ok=True)
        (info / "attributes").write_text("*.doc diff=strip\n")
        self.repo.git("config", "diff.strip.textconv", "true")  # every version converts to the same empty text
        t = self.builder("t", change=False)
        (t / "f.doc").write_text("two\n")
        self.repo.git("-C", str(t), "add", "f.doc")
        w = self.builder("w", change=False)
        (w / "f.doc").write_text("two\n")
        self.own(t)
        self.own(w)
        self.assertEqual(self.cleanup("--apply"), [
            self.head("apply"), "keep worktree .claude/worktrees/agent-t: staged changes not in origin/main",
            "keep worktree .claude/worktrees/agent-w: unstaged changes", "cleanup: 0 removed, 2 kept"])
        self.assertEqual(self.repo.git("-C", str(t), "show", ":f.doc"), "two")
        self.assertEqual((w / "f.doc").read_text(), "two\n")

    def test_cleanup_fetch_preserves_additional_mapped_refs(self):
        self.repo.git("config", "--add", "remote.origin.fetch", "+refs/heads/main:refs/remotes/secondary/main")
        self.assertEqual(self.cleanup(), [self.head("dry run"), "cleanup: 0 to remove, 0 kept"])
        self.assertTrue(self.exists("refs/remotes/origin/main"))
        self.assertFalse(self.exists("refs/remotes/secondary/main"))

    def test_own_handles_newline_paths_without_accepting_their_prefixes(self):
        prefix, odd = self.tmp / "nl", self.tmp / "nl\nwt"
        prefix.mkdir()
        self.repo.git("worktree", "add", "-q", "--detach", str(odd))
        self.assertEqual(self.own(odd).stdout, f"own: {odd} (detached)\n")
        self.assertEqual(self.rows()[0]["path"], str(odd))
        res = self.repo.goal("own", "--goal", "F-9", str(prefix))
        self.assertEqual((res.returncode, res.stderr),
                         (2, f"goal.py: {prefix} is not a linked worktree of this repository\n"))
        res = self.repo.goal("cleanup", "--goal", "F-9")  # raw stdout: the path itself holds a newline
        self.assertEqual((res.returncode, res.stdout), (0, "\n".join([
            self.head("dry run"), f"remove worktree {odd} (merged)", "cleanup: 1 to remove, 0 kept", ""])))

    def test_cleanup_preserves_unrecorded_nested_worktree(self):
        a = self.builder("a", change=False)
        nested = a / ".claude" / "worktrees" / "other-session"  # under a's ignored .claude/
        self.repo.git("worktree", "add", "-q", "-b", "other-session", str(nested))
        (nested / "work.txt").write_text("unsaved\n")
        self.own(a)
        self.assertEqual(self.cleanup("--apply"), [
            self.head("apply"), "keep worktree .claude/worktrees/agent-a: holds another worktree",
            "cleanup: 0 removed, 1 kept"])
        self.assertEqual((nested / "work.txt").read_text(), "unsaved\n")
        self.assertTrue(self.exists("refs/heads/worktree-agent-a") and self.exists("refs/heads/other-session"))

    def test_missing_directory_preserves_unmerged_head_and_index(self):
        commit, staged = self.tmp / "gone-commit", self.tmp / "gone-staged"
        for path in (commit, staged):
            self.repo.git("worktree", "add", "-q", "--detach", str(path), "HEAD")
        (commit / "c.txt").write_text("C\n")
        self.repo.git("-C", str(commit), "add", "c.txt")
        self.repo.git("-C", str(commit), "commit", "-q", "-m", "unpushed")
        (staged / "s.txt").write_text("S\n")
        self.repo.git("-C", str(staged), "add", "s.txt")
        for path in (commit, staged):
            self.own(path)
            shutil.rmtree(path)  # the directory goes; git's record of its HEAD and index stays
        self.assertEqual(self.cleanup("--apply"), [
            self.head("apply"), f"keep worktree {commit}: 1 commit(s) not in origin/main",
            f"keep worktree {staged}: staged changes not in origin/main", "cleanup: 0 removed, 2 kept"])
        listed = self.repo.git("worktree", "list", "--porcelain")
        for path in (commit, staged):
            self.assertIn(f"worktree {path}\n", listed)
        self.assertFalse(any("removed" in r for r in self.rows()))

    def test_cleanup_keeps_recorded_branch_checked_out_elsewhere(self):
        c = self.builder("c", change=False)
        self.own(c)
        self.repo.git("worktree", "remove", str(c))
        elsewhere = self.tmp / "elsewhere"
        self.repo.git("worktree", "add", "-q", str(elsewhere), "worktree-agent-c")  # unrecorded
        self.assertEqual(self.cleanup("--apply"), [
            self.head("apply"), "gone worktree .claude/worktrees/agent-c",
            "keep branch worktree-agent-c: checked out", "cleanup: 0 removed, 1 kept"])
        self.assertTrue(self.exists("refs/heads/worktree-agent-c") and elsewhere.is_dir())



class MigrationFixture:
    """Approval-bound substitutions use the repository fixtures and ModuleRowTest's row checks."""
    declaration = "docs/goals/F-9/test-migrations.json"
    original = "tests/test_old.py"
    successor = "tests/test_current.py"
    before = "python3 -m unittest tests/test_old.py tests/test_a.py"
    after = "python3 -m unittest tests/test_a.py tests/test_current.py"
    original_bytes = b"# frozen source\n"

    def fixture(self, declared=True, amendment=None, original_bytes=None, original_mode="100644", files=None):
        import hashlib
        source = self.original_bytes if original_bytes is None else original_bytes
        class SourceRepo(Repo):
            def write(self, rel, text):
                if isinstance(text, tuple):
                    mode, body = text
                    path = self.path(rel)
                    path.parent.mkdir(parents=True, exist_ok=True)
                    if mode == "120000":
                        path.symlink_to(body.decode())
                    else:
                        path.write_bytes(body)
                        path.chmod(0o755 if mode == "100755" else 0o644)
                else:
                    super().write(rel, text)
        modules = json.loads(json.dumps(MODULES))
        modules["modules"]["a"]["test"] = self.before
        modules["modules"]["a"]["paths"] += [self.original, self.successor]
        entry = {"module": "a", "before": self.before, "after": self.after,
                 "originals": [{"path": self.original,
                                "sha256": hashlib.sha256(source).hexdigest()}],
                 "successors": [self.successor], "historical_claim": "BYTES_ONLY", "reason": "Current coverage."}
        if amendment:
            amendment(entry)
        modules["modules"]["a"]["test"] = entry["before"]
        declaration = json.dumps({"version": 1, "migrations": [entry]})
        plan = (plan_text(v71=True).replace("writes: src/a/**, tests/**",
                                           f"writes: src/a/**, {MAP_PATH}, {self.successor}")
                .replace("writes: src/b/**, tests/**", "writes: src/b/**, tests/test_a.py"))
        files = {**V71_FILES, MAP_PATH: json.dumps(modules),
                 self.original: (original_mode, b"test_a.py" if original_mode == "120000" else source),
                 **(files or {})}
        if declared:
            files[self.declaration] = declaration
        repo = SourceRepo(plan, files=files)
        self.addCleanup(repo.cleanup)
        return repo, modules, declaration

    def activate(self, repo, modules):
        current = json.loads(json.dumps(modules))
        current["modules"]["a"]["test"] = self.after
        repo.write(MAP_PATH, json.dumps(current))
        repo.write(self.successor, repo.read("tests/test_a.py"))
        return current

    def findings(self, repo):
        return goal.commit_findings(goal.find_ctx(cwd=repo.dir), "goal/F-9/approved")


class MigrationAdmissionTest(MigrationFixture, unittest.TestCase):
    def test_only_exact_approved_migration_is_admitted(self):
        repo, modules, _declaration = self.fixture()
        self.assertEqual(repo.goal("lint").returncode, 0)
        ctx = goal.find_ctx(cwd=repo.dir)
        protected = goal.protected_entries(ctx.plan, ctx)
        self.assertIn(self.declaration, protected)
        self.assertIn(self.original, protected)
        self.assertEqual(self.findings(repo), {3: [], 4: [], 5: []})
        current = self.activate(repo, modules)
        repo.commit("[T1] migrate the literal test command")
        self.assertEqual(repo.goal("lint").returncode, 0)
        self.assertEqual(self.findings(repo), {3: [], 4: [], 5: []})
        repo.write("src/b/value.py", "VALUE = 2\n")
        repo.commit("[T2] continue after the migration")
        self.assertEqual(self.findings(repo), {3: [], 4: [], 5: []})
        self.assertEqual(goal.map_shrinks(json.dumps(modules), json.dumps(current),
                                         [self.original, self.successor]), ["changes a's test"])
        res = repo.goal("done")
        self.assertIn("row 4 ok\nrow 5 ok\n", res.stdout, res.stdout + res.stderr)

    def test_working_declaration_uses_committed_map_and_sources_before_approval(self):
        repo, modules, declaration = self.fixture(declared=False)
        repo.git("tag", "-d", "goal/F-9/approved")
        repo.write(self.declaration, declaration)
        self.activate(repo, modules)  # the dirty map is not the declaration's baseline
        res = repo.goal("lint")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        entry = json.loads(declaration)
        entry["migrations"][0]["originals"][0]["sha256"] = "0" * 64
        repo.write(self.declaration, json.dumps(entry))
        res = repo.goal("lint")
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("original sha256 mismatch", res.stdout)

    def test_post_approval_and_changed_declarations_are_refused(self):
        for declared in (False, True):
            with self.subTest(declared=declared):
                repo, modules, declaration = self.fixture(declared=declared)
                data = json.loads(declaration)
                data["migrations"][0]["reason"] = "Changed after approval."
                repo.write(self.declaration, json.dumps(data))
                self.activate(repo, modules)
                repo.commit("[T1] change the migration declaration")
                res = repo.goal("lint")
                self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
                self.assertIn("test-migrations.json", res.stdout)
                rows = self.findings(repo)
                self.assertTrue(any(f"changes protected {self.declaration}" in f for f in rows[4]), rows)
                self.assertTrue(any("changes a's test" in f for f in rows[5]), rows)

    def test_invalid_approved_originals_fail_lint_and_admission(self):
        for defect in ("hash", "missing", "symlink", "unrepresentable"):
            with self.subTest(defect=defect):
                def amend(entry):
                    original = entry["originals"][0]
                    if defect == "hash":
                        original["sha256"] = "0" * 64
                    elif defect == "missing":
                        original["path"] = f"tests/{defect}.py"
                        entry["before"] = entry["before"].replace(self.original, original["path"])
                    elif defect == "unrepresentable":
                        original["path"] = "tests/\ud800.py"
                        entry["before"] = entry["before"].replace(self.original, original["path"])
                repo, modules, _declaration = self.fixture(amendment=amend,
                    original_mode="120000" if defect == "symlink" else "100644")
                res = repo.goal("lint")
                self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
                self.assertIn("test migrations:", res.stdout)
                self.activate(repo, modules)
                repo.commit("[T1] try an invalid migration")
                self.assertTrue(self.findings(repo)[5])

    def test_original_bytes_and_git_modes_are_checked_without_text_decoding(self):
        import hashlib
        repo, modules, _declaration = self.fixture(original_bytes=b"# frozen source\xff\n", original_mode="100755")
        self.activate(repo, modules)
        repo.commit("[T1] migrate with raw non-UTF8 frozen bytes")
        self.assertEqual(repo.goal("lint").returncode, 0)
        self.assertEqual(self.findings(repo), {3: [], 4: [], 5: []})
        for mode in ("bytes", "symlink", "missing", "executable"):
            with self.subTest(mode=mode):
                repo, modules, _declaration = self.fixture()
                if mode == "bytes":
                    repo.path(self.original).write_bytes(b"# frozen source\xff\n")
                elif mode == "symlink":
                    repo.path(self.original).unlink()
                    repo.path(self.original).symlink_to("test_a.py")
                elif mode == "missing":
                    repo.path(self.original).unlink()
                else:
                    repo.path(self.original).chmod(0o755)
                self.activate(repo, modules)
                repo.commit("[T1] change a frozen source identity")
                res = repo.goal("lint")
                self.assertEqual(res.returncode, int(mode != "executable"), res.stdout + res.stderr)
                rows = self.findings(repo)
                self.assertTrue(any(f"changes protected {self.original}" in f for f in rows[4]), rows)
                # Mode-only changes retain ordinary frozen-test protection; only byte/blob
                # identity failures are migration-admission findings.
                self.assertTrue(any(f"test {self.original}" in f for f in rows[5]), rows)
                migration_findings = [f for f in rows[5] if "test migrations:" in f or "module map" in f]
                self.assertEqual(bool(migration_findings), mode != "executable", rows)
                self.assertEqual(hashlib.sha256(self.original_bytes).hexdigest(),
                                 json.loads(repo.read(self.declaration))["migrations"][0]["originals"][0]["sha256"])

    def test_mutate_restore_history_cannot_hide_protected_changes(self):
        for path in (self.declaration, self.original):
            with self.subTest(path=path):
                repo, modules, _declaration = self.fixture()
                original = repo.path(path).read_bytes()
                repo.path(path).write_bytes(original + b" \n")
                changed = repo.commit("F-9: invalid intermediate protected edit")
                repo.path(path).write_bytes(original)
                self.activate(repo, modules)
                repo.commit("[T1] restore and activate")
                rows = self.findings(repo)
                self.assertTrue(any(changed[:10] in f and f"changes protected {path}" in f
                                    for f in rows[4]), rows)

    def test_introduced_then_removed_declaration_cannot_hide_in_history(self):
        repo, _modules, declaration = self.fixture(declared=False)
        repo.write(self.declaration, declaration)
        changed = repo.commit("F-9: introduce undeclared metadata")
        repo.path(self.declaration).unlink()
        repo.commit("[T1] remove undeclared metadata")
        rows = self.findings(repo)
        self.assertTrue(any(changed[:10] in f and f"changes protected {self.declaration}" in f
                            for f in rows[4]), rows)

    def test_restored_third_commands_are_refused_for_every_commit_subject(self):
        for subject in ("[T1] third command", "F-9: third command", "[T99] third command"):
            with self.subTest(subject=subject):
                repo, modules, _declaration = self.fixture()
                bad = json.loads(json.dumps(modules))
                bad["modules"]["a"]["test"] = "python3 -m unittest tests/test_a.py"
                repo.write(MAP_PATH, json.dumps(bad))
                changed = repo.commit(subject)
                self.activate(repo, modules)
                repo.commit("[T1] restore the exact approved command")
                rows = self.findings(repo)
                self.assertTrue(any(changed[:10] in f and "neither approved before nor after" in f
                                    for f in rows[5]), rows)

    def test_activated_successor_must_be_a_tracked_regular_blob(self):
        for mode in ("missing", "untracked", "symlink"):
            with self.subTest(mode=mode):
                repo, modules, _declaration = self.fixture()
                self.activate(repo, modules)
                repo.path(self.successor).unlink()
                if mode == "symlink":
                    repo.path(self.successor).symlink_to("test_a.py")
                repo.commit("[T1] activate without a regular successor")
                if mode == "untracked":
                    repo.write(self.successor, "# untracked\n")
                res = repo.goal("lint")
                self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
                self.assertIn(f"{self.successor}: missing tracked regular Git blob", res.stdout)
                self.assertTrue(self.findings(repo)[5])

    def test_exact_substitution_does_not_waive_other_map_shrinkage(self):
        for defect in ("count", "replaces", "module", "needs", "paths", "shared", "other command"):
            with self.subTest(defect=defect):
                repo, modules, _declaration = self.fixture()
                current = self.activate(repo, modules)
                if defect == "count":
                    current["modules"]["a"]["count"] = "none"
                elif defect == "replaces":
                    current["replaces"] = "true"
                elif defect == "module":
                    del current["modules"]["c"]
                elif defect == "needs":
                    current["modules"]["b"]["needs"] = []
                elif defect == "paths":
                    current["modules"]["a"]["paths"].remove("tests/test_a.py")
                elif defect == "shared":
                    current["shared"].remove(".gitignore")
                else:
                    current["modules"]["c"]["test"] = "true"
                repo.write(MAP_PATH, json.dumps(current))
                repo.commit("[T1] combine migration with an undeclared shrink")
                rows = self.findings(repo)
                self.assertTrue(rows[5], rows)
                if defect not in ("count", "replaces"):
                    self.assertFalse(any("changes a's test" in f for f in rows[5]), rows)


class MigrationGoalTest(MigrationFixture, unittest.TestCase):
    """DoneTest's live receipts, with the admission fixture's immutable declaration."""

    def prepared(self, applied=True):
        repo, modules, declaration = self.fixture(files={"tests/__init__.py": ""})
        if applied:
            self.activate(repo, modules)
            repo.commit("[T1] apply the approved migration")
        repo.close()
        return repo, modules, declaration

    def descriptors(self, repo):
        ctx = goal.find_ctx(cwd=repo.dir)
        return goal.migrations.proofs(goal.migration_entries(ctx)[0])

    def proof_path(self, repo, descriptor):
        key = (module_key(descriptor["module"], {"test": descriptor["command"]})
               if descriptor["kind"] == "module" else descriptor["command"])
        return receipt_path(repo.dir, "F-9", repo.tree(), key)

    def run_proofs(self, repo):
        for descriptor in self.descriptors(repo):
            args = (["--modules", descriptor["module"]] if descriptor["kind"] == "module" else
                    ["--cmd", descriptor["command"]])
            if not descriptor["tests"]:
                args += ["--count", "none"]
            res = repo.gate("receipt", "--goal", "F-9", *args)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)

    def test_exact_approved_migration_requires_fresh_proofs(self):
        repo, _modules, _declaration = self.prepared()
        res = repo.goal("done")
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("row 7: ", res.stdout)
        for kind in ("module", "successor", "preservation"):
            self.assertIn(f"no valid migration {kind} proof", res.stdout)
        descriptors = self.descriptors(repo)
        module, successor, preservation = descriptors
        # A command receipt for the module's command cannot stand in for a module receipt.
        res = repo.receipt(module["command"])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("no valid migration module proof", repo.goal("done").stdout)
        res = repo.gate("receipt", "--goal", "F-9", "--modules", "a")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("no valid migration successor proof", repo.goal("done").stdout)
        res = repo.receipt(successor["command"])
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        res = repo.receipt(preservation["command"])
        self.assertEqual(res.returncode, 1, res.stdout + res.stderr)
        self.assertIn("zero tests executed", res.stdout)
        res = repo.gate("receipt", "--goal", "F-9", "--cmd", preservation["command"], "--count", "none")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("preservation: PASS", res.stdout)
        self.assertIn("gate: PASS · exit 0 · 0 run / 0 failed / 0 skipped", res.stdout)
        for descriptor in descriptors:
            receipt = json.loads(self.proof_path(repo, descriptor).read_text())
            self.assertTrue(goal.migrations.proof_ok(descriptor, receipt, repo.tree()), receipt)
            self.assertEqual(receipt["executed"] > 0, descriptor["tests"])
        res = repo.goal("done")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn(f"DONE M1 on tree {repo.tree()}", res.stdout)
        repo.write("src/b/fresh.py", "FRESH = True\n")
        repo.commit("[T2] change the candidate tree")
        rows, _tree = goal.done_rows(goal.find_ctx(cwd=repo.dir), "M1")
        self.assertTrue(any("full_gate" in gap for gap in rows[7]), rows)
        self.assertTrue(any("e2e" in gap for gap in rows[7]), rows)
        for kind in ("module", "successor", "preservation"):
            self.assertTrue(any(f"no valid migration {kind} proof" in gap for gap in rows[7]), rows)
        self.assertTrue(rows[8], "migration proofs never replace the required review")

    def test_migration_proofs_cli_emits_exact_command_json(self):
        repo, modules, declaration = self.fixture(declared=False, files={"tests/__init__.py": ""})
        empty = {"version": 1, "migrations": []}
        self.assertEqual(json.loads(repo.goal("migration-proofs", "--goal", "F-9").stdout), empty)
        repo.git("tag", "-d", "goal/F-9/approved")
        self.assertEqual(json.loads(repo.goal("migration-proofs").stdout), empty)
        repo.write(self.declaration, declaration)
        # Before approval, dirty source/map edits cannot redefine the committed baseline.
        self.activate(repo, modules)
        repo.path(self.original).write_bytes(b"# dirty source\n")
        res = repo.goal("migration-proofs", "--goal", "F-9")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        data = json.loads(res.stdout)
        self.assertEqual(set(data), {"version", "migrations"})
        self.assertIs(type(data["version"]), int)
        row = data["migrations"][0]
        self.assertEqual(set(row), {"module", "applied", "proofs"})
        self.assertEqual((row["module"], row["applied"]), ("a", False))
        descriptors = self.descriptors(repo)
        self.assertEqual(row["proofs"], descriptors)
        self.assertEqual(repo.goal("packet", "--approval").returncode, 0)
        self.assertIn(declaration, html.unescape(repo.read(".runs/F-9/approval.html")))
        self.assertEqual([d["kind"] for d in descriptors], ["module", "successor", "preservation"])
        self.assertEqual(descriptors[0]["command"], self.after)
        self.assertEqual(descriptors[1]["command"], "python3 -m unittest tests/test_current.py")
        for descriptor in descriptors:
            self.assertEqual(set(descriptor), {"kind", "module", "command", "tests"})
            self.assertIs(type(descriptor["tests"]), bool)
            self.assertEqual(descriptor["tests"], descriptor["kind"] != "preservation")
            self.assertEqual(descriptor["module"], "a" if descriptor["kind"] == "module" else None)
        # A separate approved fixture keeps its approval history intact.
        approved, current, _declaration = self.fixture(files={"tests/__init__.py": ""})
        self.assertEqual(json.loads(approved.goal("migration-proofs").stdout), data)
        self.activate(approved, current)
        approved.commit("[T1] activate the approved command")
        expected = {"version": 1, "migrations": [{**row, "applied": True}]}
        res = approved.goal("migration-proofs")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertEqual(json.loads(res.stdout), expected)
        self.assertFalse(approved.path(".runs/F-9").exists(), "read-only CLI executes and writes nothing")

    def test_unapplied_migration_needs_no_proof_receipts(self):
        repo, _modules, _declaration = self.prepared(applied=False)
        res = repo.goal("done")
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("row 7 ok", res.stdout)
        data = json.loads(repo.goal("migration-proofs").stdout)
        self.assertFalse(data["migrations"][0]["applied"])
        self.assertEqual(len(data["migrations"][0]["proofs"]), 3)

    def test_unborn_repository_without_declaration_renders_approval_and_empty_json(self):
        root = Path(os.path.realpath(tempfile.mkdtemp(prefix="goal-unborn-")))
        self.addCleanup(shutil.rmtree, root, True)
        subprocess.run(["git", "init", "-q"], cwd=root, env=env(), check=True, capture_output=True)
        for rel, text in {**V71_FILES, PLAN: plan_text(v71=True)}.items():
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        for args in (("packet", "--approval"), ("migration-proofs",)):
            res = subprocess.run([sys.executable, str(GOAL), *args, "--goal", "F-9"],
                                 cwd=root, env=env(), capture_output=True, text=True, timeout=120)
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            if args[0] == "migration-proofs":
                self.assertEqual(json.loads(res.stdout), {"version": 1, "migrations": []})
        self.assertIn("<h2>Test migrations</h2>\n<pre>none</pre>",
                      (root / ".runs/F-9/approval.html").read_text())

    def test_invalid_migration_metadata_emits_diagnostic_without_json(self):
        for defect in ("json", "hash", "claim", "changed", "introduced", "source", "command", "map"):
            with self.subTest(defect=defect):
                amendment = ((lambda e: e["originals"][0].update(sha256="0" * 64)) if defect == "hash" else
                             (lambda e: e.update(historical_claim="REPLAYED")) if defect == "claim" else None)
                repo, modules, declaration = self.fixture(declared=defect != "introduced", amendment=amendment)
                if defect == "json":
                    repo.git("tag", "-d", "goal/F-9/approved")
                    repo.write(self.declaration, "{invalid")
                elif defect in ("changed", "introduced"):
                    repo.write(self.declaration, declaration + "\n")
                elif defect == "source":
                    repo.path(self.original).unlink()
                    repo.commit("[T1] delete the frozen source")
                elif defect == "command":
                    modules["modules"]["a"]["test"] = "true"
                    repo.write(MAP_PATH, json.dumps(modules))
                elif defect == "map":
                    repo.write(MAP_PATH, "{invalid")
                res = repo.goal("migration-proofs")
                self.assertEqual((res.returncode, res.stdout), (1, ""), res.stdout + res.stderr)
                self.assertIn("test migrations:", res.stderr)
                rows, _tree = goal.done_rows(goal.find_ctx(cwd=repo.dir), "M1")
                self.assertTrue(any("test migrations:" in gap for gap in rows[7]), rows)

    def test_applied_proofs_reject_missing_stale_and_contradictory_receipts(self):
        repo, _modules, _declaration = self.prepared()
        self.run_proofs(repo)
        ctx, tree = goal.find_ctx(cwd=repo.dir), repo.tree()
        self.assertEqual(goal.migration_gaps(ctx, tree), [])
        defects = ({"tree": "0" * 40}, {"command": "true"}, {"module": "other"},
                   {"verdict": "FAIL"}, {"exit": 1}, {"failed": 1}, {"skipped": 1},
                   {"baseline_failures": ["old.failure"]}, {"failures": ["bad.failure"]},
                   {"new_failures": ["new.failure"]}, {"reasons": ["contradiction"]},
                   {"executed": -1}, {"executed": True}, {"executed": "1"}, {"exit": False},
                   {"suites": {"unittest": {"executed": 99, "failed": 0, "skipped": 0}}})
        for descriptor in self.descriptors(repo):
            path = self.proof_path(repo, descriptor)
            raw = path.read_text()
            good = json.loads(raw)
            for patch in (*defects, *(({"executed": 0, "suites": {}},) if descriptor["tests"] else ())):
                with self.subTest(kind=descriptor["kind"], patch=patch):
                    path.write_text(json.dumps({**good, **patch}))
                    self.assertTrue(goal.migration_gaps(ctx, tree))
            for invalid in ("not JSON", "[]"):
                path.write_text(invalid)
                self.assertTrue(goal.migration_gaps(ctx, tree))
            path.unlink()
            self.assertTrue(goal.migration_gaps(ctx, tree))
            path.write_text(raw)
        self.assertEqual(goal.migration_gaps(ctx, tree), [])

    def test_approval_and_packet_show_declaration_commands_limits_and_gaps(self):
        repo, _modules, declaration = self.prepared()
        for approval in (True, False):
            res = repo.goal("packet", *(["--approval"] if approval else []))
            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            text = repo.read(f".runs/F-9/{'approval.html' if approval else 'packet.md'}")
            rendered = html.unescape(text) if approval else text
            self.assertIn(self.declaration, rendered)
            self.assertIn(declaration, rendered)
            self.assertIn("BYTES_ONLY", rendered)
            self.assertIn("historical replay or semantic equivalence", rendered)
            self.assertIn("Preservation receipts require --count none", rendered)
            for descriptor in self.descriptors(repo):
                self.assertIn(descriptor["command"], rendered)
                args = ["gate.py", "receipt", "--goal", "F-9"]
                args += (["--modules", "a"] if descriptor["kind"] == "module" else
                         ["--cmd", descriptor["command"]])
                if not descriptor["tests"]:
                    args += ["--count", "none"]
                self.assertIn(shlex.join(args), rendered)
                self.assertIn(f"no valid migration {descriptor['kind']} proof", rendered)
        self.run_proofs(repo)
        self.assertEqual(repo.goal("packet").returncode, 0)
        self.assertIn("Migration proof gaps:\nnone", repo.read(".runs/F-9/packet.md"))


if __name__ == "__main__":
    unittest.main()
