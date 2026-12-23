"""install.sh against a temporary HOME and CODEX_HOME.

Every test builds its own scratch home; nothing here reads or writes the real ~/.claude or ~/.codex.
The retired names are read from install.sh's own retire-v5 list (the lines between its markers are
evaluated by bash), so this file adds no second copy of the set verify.sh's dangling-name scan
looks for.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

INSTALL = Path(__file__).resolve().parents[1]
SCRIPT = INSTALL / "install.sh"
SKILLS = INSTALL / "skills"
SKILL = "execution-methodology"
GLOBAL = (INSTALL / "global.md").read_text(encoding="utf-8")
AGENTS = SKILLS / SKILL / "agents"
AGENT_NAMES = ("builder", "reviewer", "scout")
AGENT_MARK = "# installed by execution-methodology install.sh; uninstall removes an unchanged copy"


def marked(src: Path) -> str:
    """The shipped agent file as install.sh writes it: the mark second in a .md, first in a .toml."""
    text = src.read_text(encoding="utf-8")
    if src.suffix == ".md":
        first, rest = text.split("\n", 1)
        return f"{first}\n{AGENT_MARK}\n{rest}"
    return f"{AGENT_MARK}\n{text}"


def md_parts(name: str) -> tuple[str, str]:
    """(frontmatter, body) of agents/<name>.md; the body without the blank line after `---`."""
    _, front, body = (AGENTS / f"{name}.md").read_text(encoding="utf-8").split("---\n", 2)
    return front, body.removeprefix("\n")


def retire_list() -> dict[str, list[str] | str]:
    text = SCRIPT.read_text(encoding="utf-8")
    block = text.split("# BEGIN retire-v5 list", 1)[1].split("# END retire-v5 list", 1)[0]
    names = ("RETIRED_SKILLS", "RETIRED_PERSONAS", "RETIRED_HOOKS", "RETIRED_FILES", "GENERATED_MARK",
             "RETIRED_HOOK_NEEDLES", "RETIRED_SCRIPTS")
    out = subprocess.run(["bash", "-c", block + "".join(f'\nprintf "%s\\0" "${n}"' for n in names)],
                         capture_output=True, text=True, check=True).stdout.split("\0")
    lists = {n: v.split() for n, v in zip(names, out)}
    return {**lists, "GENERATED_MARK": out[4], "RETIRED_HOOK_NEEDLES": out[5]}


def snapshot(root: Path) -> dict[str, str]:
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file() and "__pycache__" not in p.parts}


def commands(file: Path, event: str = "Stop") -> list[str]:
    hooks = json.loads(file.read_text()).get("hooks", {})
    return [h["command"] for e in hooks.get(event, []) for h in e["hooks"]]


class InstallCase(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp(prefix="t7-home-")).resolve()
        self.addCleanup(shutil.rmtree, self.home, True)
        self.claude, self.codex = self.home / ".claude", self.home / ".codex"
        self.codex.mkdir()
        self.env = {**os.environ, "HOME": str(self.home), "CODEX_HOME": str(self.codex),
                    "PYTHONDONTWRITEBYTECODE": "1", "GIT_CONFIG_NOSYSTEM": "1",
                    "GIT_AUTHOR_NAME": "Fixture", "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
                    "GIT_COMMITTER_NAME": "Fixture", "GIT_COMMITTER_EMAIL": "fixture@example.invalid"}
        for var in ("CLAUDE_PROJECT_DIR", "GOAL_ROLE"):
            self.env.pop(var, None)

    def install(self, *args, ok=True):
        r = subprocess.run(["bash", str(SCRIPT), *args], env=self.env, capture_output=True, text=True,
                           cwd=self.home)
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def write(self, path: Path, text: str) -> Path:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path


class InstallTest(InstallCase):
    def test_installs_global_file_and_skill_and_registers_no_hook_in_either_harness(self):
        self.install()
        for root, name, hooks in ((self.claude, "CLAUDE.md", "settings.json"), (self.codex, "AGENTS.md", "hooks.json")):
            self.assertEqual((root / name).read_text(encoding="utf-8"), GLOBAL)
            self.assertEqual({p.name for p in (root / "skills").iterdir()}, {SKILL, f".{SKILL}.installed"})
            installed = root / "skills" / SKILL
            self.assertEqual({p.name for p in installed.iterdir()}, {"SKILL.md", "references", "agents", "scripts"})
            self.assertTrue(os.access(installed / "scripts" / "goal.py", os.X_OK), installed)
            # The founder's session is the chief (D30): nothing registers a hook.
            self.assertFalse((root / hooks).exists(), root / hooks)
        self.assertEqual({p.name for p in (self.claude / "agents").iterdir()}, {f"{n}.md" for n in AGENT_NAMES})
        self.assertEqual({p.name for p in (self.codex / "agents").iterdir()}, {f"{n}.toml" for n in AGENT_NAMES})

    def test_a_differing_global_file_is_backed_up_and_an_equal_one_is_left_alone(self):
        mine = self.write(self.claude / "CLAUDE.md", "my own rules\n")
        self.write(self.codex / "AGENTS.md", GLOBAL)
        out = self.install().stdout
        backups = list(self.claude.glob("CLAUDE.md.bak-*"))
        self.assertEqual(len(backups), 1, out)
        self.assertEqual(backups[0].read_text(), "my own rules\n")
        self.assertIn(f"backup: {backups[0]}", out)
        self.assertEqual(mine.read_text(encoding="utf-8"), GLOBAL)
        self.assertFalse(list(self.codex.glob("AGENTS.md.bak-*")))
        self.assertIn(f"unchanged {self.codex / 'AGENTS.md'}", out)

    def test_codex_is_skipped_when_its_home_is_absent(self):
        self.codex.rmdir()
        out = self.install().stdout
        self.assertIn(f"no {self.codex}: Codex is not installed here", out)
        self.assertFalse(self.codex.exists())
        self.assertTrue((self.claude / "skills" / SKILL / "SKILL.md").is_file())

    def test_python_3_9_is_refused_because_the_floor_is_3_10(self):
        stub = self.home / "stub-bin"
        self.write(stub / "python3", '#!/bin/sh\ncase "$2" in *"print("*) echo 3.9; exit 0;; esac\nexit 1\n')
        (stub / "python3").chmod(0o755)
        self.env["PATH"] = f"{stub}{os.pathsep}{self.env['PATH']}"
        r = self.install(ok=False)
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn("python3 3.9 found; 3.10 or newer is required", r.stderr)
        self.assertFalse(self.claude.exists(), "a refused install wrote files")

    def test_dry_run_writes_nothing_and_a_second_install_changes_nothing(self):
        self.write(self.claude / "CLAUDE.md", "mine\n")
        before = snapshot(self.home)
        out = self.install("--dry-run").stdout
        self.assertEqual(snapshot(self.home), before)
        self.assertIn(f"would: copy {SKILLS / SKILL} (without tests/) to {self.claude / 'skills' / SKILL}", out)
        self.assertNotIn("registered", out)
        self.install()
        first = snapshot(self.home)
        second = self.install().stdout
        self.assertEqual(snapshot(self.home), first)
        self.assertNotIn("would", second)
        self.assertEqual(second.count("unchanged "), 10, second)   # two global files, two skills, six agents

    def test_existing_settings_and_hook_files_are_left_byte_for_byte(self):
        self.write(self.claude / "settings.json", json.dumps(
            {"theme": "dark — mine", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "mine"}]}],
                                               "PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "x"}]}]}}))
        self.write(self.codex / "hooks.json", json.dumps(
            {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "user-stop"}]}]}}))
        before = {f: f.read_bytes() for f in (self.claude / "settings.json", self.codex / "hooks.json")}
        self.install()
        self.assertEqual({f: f.read_bytes() for f in before}, before)
        self.assertFalse(list(self.claude.glob("settings.json.bak-*")) + list(self.codex.glob("hooks.json.bak-*")))

    def test_malformed_or_misshapen_hook_files_are_refused_and_left_alone(self):
        for text, why in (("{not json", "is not valid JSON"), (json.dumps({"hooks": {"Stop": {"a": 1}}}), "hooks shape")):
            bad = self.write(self.claude / "settings.json", text)
            r = self.install(ok=False)  # a plain install reads the hook file to drop an old registration
            self.assertEqual(r.returncode, 1)
            self.assertIn(why, r.stdout + r.stderr)
            self.assertIn("hooks:", r.stderr)
            self.assertNotIn("Traceback", r.stdout + r.stderr)
            self.assertEqual(bad.read_text(), text)


class InPlaceEditTest(InstallCase):
    def test_an_installed_file_edited_in_place_is_named_before_it_is_replaced(self):
        self.install()
        for root in (self.claude, self.codex):
            self.assertTrue((root / "skills" / f".{SKILL}.installed").is_file(), root)
        edited = self.claude / "skills" / SKILL / "scripts" / "gate.py"
        edited.write_text(edited.read_text(encoding="utf-8") + "# patched in place\n", encoding="utf-8")
        out = self.install().stdout
        self.assertIn(f"warning: {edited} was edited in place since the last install", out)
        self.assertNotIn(f"warning: {self.codex}/skills/{SKILL}/scripts/gate.py", out)
        self.assertEqual(edited.read_bytes(), (SKILLS / SKILL / "scripts" / "gate.py").read_bytes())
        self.assertNotIn("edited in place", self.install().stdout)

    def test_carried_forward_files_and_dangling_links_never_hide_or_fake_an_edit(self):
        skill = self.claude / "skills" / SKILL
        self.write(skill / "notes" / "local.md", "mine\n")       # carried forward, not shipped
        (skill / "notes" / "gone").symlink_to(self.home / "nowhere")
        self.install()
        self.write(skill / "notes" / "local.md", "mine, edited\n")
        edited = skill / "scripts" / "goal.py"
        edited.write_text(edited.read_text(encoding="utf-8") + "# patched in place\n", encoding="utf-8")
        out = self.install().stdout
        self.assertIn(f"warning: {edited} was edited in place", out)
        self.assertNotIn("local.md was edited", out)
        self.assertNotIn("could not", out)
        self.assertEqual((skill / "notes" / "local.md").read_text(), "mine, edited\n")

    def test_uninstall_removes_the_install_record(self):
        self.install()
        self.install("--uninstall")
        self.assertFalse((self.claude / "skills" / f".{SKILL}.installed").exists())

    def test_upgrade_removes_jobs_and_session_from_both_harnesses(self):
        retired = retire_list()["RETIRED_SCRIPTS"]
        self.assertEqual(retired, ["scripts/jobs.py", "scripts/session.py"])
        previous = self.home / "previous"   # the previous package: this one plus the two scripts
        shutil.copytree(INSTALL, previous, ignore=shutil.ignore_patterns("tests", "__pycache__"))
        for rel in retired:
            self.write(previous / "skills" / SKILL / rel, f"# the previous package's {rel}\n")
        r = subprocess.run(["bash", str(previous / "install.sh")], env=self.env, capture_output=True, text=True,
                           cwd=self.home)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        mine = {}
        for root in (self.claude, self.codex):
            for rel in retired:
                self.assertTrue((root / "skills" / SKILL / rel).is_file(), root / rel)
            mine[root] = self.write(root / "skills" / SKILL / "scripts" / "my_local_tool.py", "mine\n")
        edited = self.claude / "skills" / SKILL / retired[0]
        edited.write_text(edited.read_text(encoding="utf-8") + "# patched in place\n", encoding="utf-8")
        out = self.install().stdout
        self.assertIn(f"warning: {edited} was edited in place since the last install; it is retired, "
                      "so this install removes it", out)
        self.assertEqual(out.count("edited in place"), 1, out)
        for root in (self.claude, self.codex):
            for rel in retired:
                gone = root / "skills" / SKILL / rel
                self.assertFalse(gone.exists(), gone)
                self.assertIn(f"removed {gone} (retired)", out)
            self.assertEqual(mine[root].read_text(encoding="utf-8"), "mine\n")
            self.assertIn(f"kept {mine[root]} (not in this package)", out)
        self.assertNotIn("(retired)", self.install().stdout)

    def test_upgrade_without_manifest_leaves_no_retired_tools(self):
        retired = retire_list()["RETIRED_SCRIPTS"]
        self.install()
        for root in (self.claude, self.codex):
            (root / "skills" / f".{SKILL}.installed").unlink()
            for rel in retired:
                self.write(root / "skills" / SKILL / rel, "# an earlier package's copy\n")
        before = snapshot(self.home)
        dry = self.install("--dry-run").stdout
        self.assertEqual(snapshot(self.home), before)
        self.assertEqual({l.strip() for l in dry.splitlines() if "(retired)" in l},
                         {f"would: remove {root / 'skills' / SKILL / rel} (retired)"
                          for root in (self.claude, self.codex) for rel in retired})
        out = self.install().stdout
        self.assertNotIn("edited in place", out)
        for root in (self.claude, self.codex):
            for rel in retired:
                self.assertFalse((root / "skills" / SKILL / rel).exists(), root / rel)
            self.assertTrue((root / "skills" / f".{SKILL}.installed").is_file(), root)
        first = snapshot(self.home)
        second = self.install().stdout
        self.assertEqual(snapshot(self.home), first)
        self.assertNotIn("(retired)", second)


class UninstallTest(InstallCase):
    def test_uninstall_removes_what_install_added_and_restores_the_backup(self):
        self.write(self.claude / "CLAUDE.md", "my own rules\n")
        self.write(self.claude / "settings.json", json.dumps(
            {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": "mine"}]}]}}))
        self.install()
        self.assertTrue(list(self.claude.glob("CLAUDE.md.bak-*")))

        before = snapshot(self.home)
        dry = self.install("--uninstall", "--dry-run").stdout
        self.assertEqual(snapshot(self.home), before)
        self.assertIn(f"would: rm -rf {self.claude / 'skills' / SKILL}", dry)

        out = self.install("--uninstall").stdout
        self.assertEqual((self.claude / "CLAUDE.md").read_text(), "my own rules\n")
        self.assertFalse(list(self.claude.glob("CLAUDE.md.bak-*")), "the restored backup is consumed")
        self.assertFalse((self.codex / "AGENTS.md").exists())
        for root in (self.claude, self.codex):
            self.assertFalse((root / "skills" / SKILL).exists(), root)
        self.assertEqual(commands(self.claude / "settings.json"), ["mine"])
        self.assertFalse((self.codex / "hooks.json").exists(), "a hook file holding only our entry was ours")
        self.assertIn(f"restored {self.claude / 'CLAUDE.md'}", out)

        after = snapshot(self.home)
        again = self.install("--uninstall").stdout
        self.assertEqual(snapshot(self.home), after, again)
        self.assertIn(f"left in place (differs from global.md): {self.claude / 'CLAUDE.md'}", again)

    def test_upgrade_does_not_leave_a_broken_stop_hook(self):
        old = f"python3 ~/.claude/skills/{SKILL}/scripts/{retire_list()['RETIRED_HOOK_NEEDLES']}"
        plant = lambda: (  # noqa: E731  what a v7.0 install left in both homes
            self.write(self.claude / "settings.json", json.dumps({"hooks": {"Stop": [
                {"hooks": [{"type": "command", "command": "mine"}, {"type": "command", "command": old}]}]}})),
            self.write(self.codex / "hooks.json", json.dumps({"hooks": {"Stop": [
                {"hooks": [{"type": "command", "command": old.replace("~/.claude", str(self.codex))}]}]}})))
        for mode in ((), ("--uninstall",)):
            plant()
            out = self.install(*mode).stdout
            self.assertIn(f"unregistered Stop: {old} in {self.claude / 'settings.json'}", out)
            self.assertEqual(commands(self.claude / "settings.json"), ["mine"], mode)
            self.assertFalse((self.codex / "hooks.json").exists(), "a hook file holding only the old entry was ours")
            self.assertNotIn("Traceback", out)


class AgentTest(InstallCase):
    def dests(self) -> dict[Path, Path]:
        """Each installed agent path and the shipped file it is a marked copy of."""
        return {**{self.claude / "agents" / f"{n}.md": AGENTS / f"{n}.md" for n in AGENT_NAMES},
                **{self.codex / "agents" / f"{n}.toml": AGENTS / f"{n}.toml" for n in AGENT_NAMES}}

    def test_agents_install_marked_into_both_homes_and_dry_run_lists_them(self):
        before = snapshot(self.home)
        dry = self.install("--dry-run").stdout
        self.assertEqual(snapshot(self.home), before)
        for dest in self.dests():
            self.assertIn(f"would: install {dest}", dry)

        out = self.install().stdout
        for dest, src in self.dests().items():
            self.assertIn(f"installed {dest}", out)
            self.assertEqual(dest.read_text(encoding="utf-8"), marked(src), dest)
            lines = dest.read_text(encoding="utf-8").splitlines()
            if dest.suffix == ".md":  # the mark is a YAML comment inside the frontmatter
                self.assertEqual(lines[:3], ["---", AGENT_MARK, f"name: {dest.stem}"])
            else:
                self.assertEqual(lines[0], AGENT_MARK)
        # The skill's own copy under skills/<skill>/agents/ stays unmarked.
        for root in (self.claude, self.codex):
            for src in self.dests().values():
                self.assertEqual((root / "skills" / SKILL / "agents" / src.name).read_bytes(), src.read_bytes())

    def test_an_unmarked_agent_file_is_kept_and_reported(self):
        mine = [self.write(self.claude / "agents" / "builder.md", "---\nname: builder\n---\nmine\n"),
                self.write(self.codex / "agents" / "reviewer.toml", 'name = "mine"\n')]
        out = self.install().stdout
        for path in mine:
            self.assertIn(f"kept {path} (not installed by this script)", out)
        for dest, src in self.dests().items():
            if dest not in mine:
                self.assertEqual(dest.read_text(encoding="utf-8"), marked(src), dest)

        self.install("--uninstall")
        self.assertEqual((self.claude / "agents" / "builder.md").read_text(), "---\nname: builder\n---\nmine\n")
        self.assertEqual((self.codex / "agents" / "reviewer.toml").read_text(), 'name = "mine"\n')
        self.assertEqual({p for p in self.dests() if p.exists()}, set(mine))

    def test_uninstall_preserves_edited_marked_agent(self):
        self.install()
        edited = [self.claude / "agents" / "reviewer.md", self.codex / "agents" / "scout.toml"]
        for path in edited:
            path.write_text(path.read_text(encoding="utf-8") + "my own line\n", encoding="utf-8")

        before = snapshot(self.home)
        dry = self.install("--uninstall", "--dry-run").stdout
        self.assertEqual(snapshot(self.home), before)
        for dest in self.dests():
            self.assertIn(f"left in place (edited): {dest}" if dest in edited else f"would: rm -f {dest}", dry)

        out = self.install("--uninstall").stdout
        for dest in self.dests():
            if dest in edited:
                self.assertTrue(dest.read_text(encoding="utf-8").endswith("my own line\n"), dest)
                self.assertIn(f"left in place (edited): {dest}", out)
            else:
                self.assertFalse(dest.exists(), dest)
                self.assertIn(f"removed {dest}", out)

    def test_retire_installs_replacement_agents_in_both_homes(self):
        render = f"---\n{retire_list()['GENERATED_MARK']} — edit the persona, not this.\n"
        for dest in self.dests():  # the v6 generator wrote files with these names
            self.write(dest, render + f"name: {dest.stem}\n")
        out = self.install("--retire-v5").stdout
        for dest, src in self.dests().items():
            self.assertIn(f"deleted {dest}", out)
            self.assertIn(f"installed {dest}", out)
            self.assertEqual(dest.read_text(encoding="utf-8"), marked(src), dest)

    def test_codex_agent_bodies_equal_the_claude_bodies(self):
        import tomllib  # Python 3.11+
        for name in AGENT_NAMES:
            _, body = md_parts(name)
            toml = tomllib.loads((AGENTS / f"{name}.toml").read_text(encoding="utf-8"))
            self.assertEqual(toml["developer_instructions"].encode(), body.encode(), name)

    def test_codex_agent_toml_parses_with_exactly_the_schema_keys(self):
        import tomllib  # Python 3.11+
        roles = {"builder": ("gpt-6.2-sol", "high", "workspace-write"),
                 "reviewer": ("gpt-6.3-astra", "medium", "read-only"), "scout": ("gpt-6-luna", "high", "read-only")}
        for name, (model, effort, sandbox) in roles.items():
            text = (AGENTS / f"{name}.toml").read_text(encoding="utf-8")
            self.assertEqual(text.splitlines()[0], f"# Codex custom agent; the same body as agents/{name}.md. "
                             "Schema checked against codex-cli 0.160.0 on 2026-10-09.")
            toml = tomllib.loads(text)
            front, _ = md_parts(name)
            description = next(l.split(": ", 1)[1] for l in front.splitlines() if l.startswith("description: "))
            want = {"name": name, "description": description, "model": model, "sandbox_mode": sandbox,
                    **({"model_reasoning_effort": effort} if effort else {})}
            self.assertEqual({k: v for k, v in toml.items() if k != "developer_instructions"}, want, name)
            self.assertIn("developer_instructions", toml)

    def test_all_role_pins_match_the_guide_and_codex_commands(self):
        import tomllib
        guide = (AGENTS.parent / "references" / "roles.md").read_text(encoding="utf-8")
        runbook = (INSTALL.parent / "docs" / "runbooks" / "codex.md").read_text(encoding="utf-8")
        for name in AGENT_NAMES:
            row = next(line.split("|") for line in guide.splitlines() if line.startswith("| " + name.capitalize()))
            claude = dict(l.split(": ", 1) for l in md_parts(name)[0].splitlines() if ": " in l)
            codex = tomllib.loads((AGENTS / f"{name}.toml").read_text(encoding="utf-8"))
            for cli, agent, cell in (("claude", claude, row[2]), ("codex", codex, row[3])):
                with self.subTest(name=name, cli=cli):
                    self.assertEqual(cell.split("`")[1::2], [agent["model"]])
            if name in ("builder", "reviewer"):
                self.assertIn(f"-m {codex['model']} -c model_reasoning_effort={codex['model_reasoning_effort']}", runbook)
            if name == "reviewer":
                self.assertIn(f"--model {claude['model']} --effort {claude['effort']}", runbook)

    def test_every_role_effort_matches_the_guide(self):
        import tomllib
        page = (AGENTS.parents[3] / "docs" / "architecture" / "methodology.md").read_text(encoding="utf-8")
        self.assertIn("exact model IDs and stated efforts", " ".join(page.split()))
        self.assertNotIn("builder uses high effort", " ".join(page.split()))
        guide = (AGENTS.parent / "references" / "roles.md").read_text(encoding="utf-8")
        for name in AGENT_NAMES:
            cell = next(line.split("|") for line in guide.splitlines() if line.startswith("| " + name.capitalize()))[4]
            levels = {part.split()[-1]: part.split("`")[1] for part in cell.split(",") if "`" in part}
            claude = dict(l.split(": ", 1) for l in md_parts(name)[0].splitlines() if ": " in l)
            codex = tomllib.loads((AGENTS / f"{name}.toml").read_text(encoding="utf-8"))
            with self.subTest(name=name):
                self.assertEqual(levels, {"Claude": claude.get("effort"), "Codex": codex.get("model_reasoning_effort")})

    def test_claude_agent_frontmatter_pins_exact_model_ids(self):
        roles = {"builder": ("claude-opus-5-6", "medium"), "reviewer": ("claude-opus-5-6", "high"),
                 "scout": ("claude-haiku-5-5", "medium")}
        for name, (model, effort) in roles.items():
            front, _ = md_parts(name)
            fields = dict(l.split(": ", 1) for l in front.splitlines() if ": " in l)
            self.assertEqual(fields.get("model"), model, name)
            self.assertEqual(fields.get("effort"), effort, name)

    def test_settings_reminder_prints_only_when_baseref_is_absent(self):
        reminder = 'reminder: set "worktree": {"baseRef": "head"} in ~/.claude/settings.json'
        settings = self.claude / "settings.json"
        self.assertIn(reminder, self.install().stdout)  # no settings file
        self.assertFalse(settings.exists(), "the reminder writes nothing")
        for text, shown in ((json.dumps({"theme": "dark"}), True), (json.dumps({"worktree": {}}), True),
                            (json.dumps({"worktree": {"baseRef": "head"}}), False)):
            self.write(settings, text)
            out = self.install().stdout
            self.assertEqual(reminder in out, shown, text)
            self.assertEqual(settings.read_text(), text)
        self.assertNotIn("reminder:", self.install("--uninstall").stdout)


class RetireTest(InstallCase):
    def plant(self) -> tuple[dict[str, Path], set[Path]]:
        """A machine as v5.1 and v6 left it, plus things this installer does not know.
        Returns (everything planted, the paths --retire-v5 must delete)."""
        r, planted, expected = retire_list(), {}, set()
        render = f"---\n{r['GENERATED_MARK']} — edit the persona, not this.\n"
        for root, ext in ((self.claude, "md"), (self.codex, "toml")):
            for s in r["RETIRED_SKILLS"]:
                planted[f"{root}/skill/{s}"] = self.write(root / "skills" / s / "SKILL.md", "old\n")
                expected.add(root / "skills" / s)
            for p in r["RETIRED_PERSONAS"]:
                planted[f"{root}/agent/{p}"] = self.write(root / "agents" / f"{p}.{ext}", render + f"name: {p}\n")
                expected.add(root / "agents" / f"{p}.{ext}")
            for h in r["RETIRED_HOOKS"]:
                planted[f"{root}/hook/{h}"] = self.write(root / "hooks" / h, "old\n")
                expected.add(root / "hooks" / h)
            for rel in r["RETIRED_FILES"]:
                leaf = root / "skills" / SKILL / rel
                planted[f"{root}/file/{rel}"] = self.write(leaf / "test_old.py" if rel.endswith("/") else leaf, "old\n")
                if rel.endswith("/"):
                    self.write(leaf / "fixtures" / "deep.py", "old\n")
                expected.add(leaf)
        planted["unknown-in-skill"] = self.write(self.claude / "skills" / SKILL / "scripts" / "my_local_tool.py", "mine\n")
        planted["unknown-skill"] = self.write(self.claude / "skills" / "someone-elses" / "SKILL.md", "x\n")
        planted["unknown-hook"] = self.write(self.claude / "hooks" / "my-hook.sh", "x\n")
        planted["unknown-agent"] = self.write(self.codex / "agents" / "my-own-worker.toml", render)
        planted["bundle"] = self.write(self.codex / "approved-runtimes" / "proj" / "recovery.json", "{}\n")
        self.write(self.claude / "settings.json", json.dumps({"hooks": {"SessionStart": [
            {"hooks": [{"type": "command", "command": f"bash ~/.claude/hooks/{r['RETIRED_HOOKS'][2]} || true"}]},
            {"hooks": [{"type": "command", "command": "mine"}]}]}}))
        self.write(self.codex / "hooks.json", json.dumps({"hooks": {"SessionStart": [
            {"hooks": [{"type": "command", "command": f"bash {self.codex}/hooks/{r['RETIRED_HOOKS'][0]}"}]}]}}))
        return planted, expected

    def test_a_plain_install_removes_nothing(self):
        planted, _ = self.plant()
        contents = {k: p.read_bytes() for k, p in planted.items()}
        out = self.install().stdout
        for key, path in planted.items():
            self.assertEqual(path.read_bytes(), contents[key], key)
        self.assertIn(f"kept {self.claude / 'skills' / SKILL / 'scripts' / 'my_local_tool.py'} (not in this package)", out)
        self.assertEqual((self.claude / "skills" / SKILL / "SKILL.md").read_bytes(), (SKILLS / SKILL / "SKILL.md").read_bytes())

    def test_retire_v5_deletes_exactly_the_named_set_and_reports_the_rest(self):
        planted, expected = self.plant()
        hand = self.write(self.claude / "agents" / f"{retire_list()['RETIRED_PERSONAS'][0]}.md", "---\nname: hand\n---\n")
        expected.discard(hand)

        dry = self.install("--retire-v5", "--dry-run").stdout
        self.assertEqual({Path(l.split("would delete ", 1)[1]) for l in dry.splitlines() if "would delete " in l}, expected)
        self.assertTrue(all(p.exists() for p in planted.values()))

        out = self.install("--retire-v5").stdout
        self.assertEqual({Path(l.split("deleted ", 1)[1]) for l in out.splitlines() if l.strip().startswith("deleted ")},
                         expected)
        for path in expected:
            if path.parent.name == "agents" and path.stem in AGENT_NAMES:  # retired, then installed afresh
                self.assertEqual(path.read_text(encoding="utf-8"), marked(AGENTS / path.name), path)
            else:
                self.assertFalse(path.exists(), path)
        for key in ("unknown-in-skill", "unknown-skill", "unknown-hook", "unknown-agent", "bundle"):
            self.assertTrue(planted[key].exists(), key)
            self.assertIn("left in place (not in the retire list): ", out)
        self.assertIn(f"left in place (not in the retire list): {planted['unknown-in-skill']}", out)
        self.assertIn(f"left in place (not in the retire list): {planted['unknown-skill'].parent}", out)
        self.assertIn(f"left in place (not in the retire list): {planted['unknown-agent']}", out)
        self.assertIn(f"left in place (not in the retire list): {self.codex / 'approved-runtimes'}", out)
        self.assertTrue(hand.exists())
        self.assertIn(f"kept {hand}", out)
        # The retired hooks' registrations go; the founder's stay, and no Stop hook is added.
        self.assertEqual(commands(self.claude / "settings.json", "SessionStart"), ["mine"])
        self.assertEqual(commands(self.claude / "settings.json"), [])
        # The planted Codex file held only retired entries, so with no Stop hook added it goes whole.
        self.assertFalse((self.codex / "hooks.json").exists())
        for root in (self.claude, self.codex):
            self.assertTrue((root / "skills" / SKILL / "SKILL.md").is_file())

    def test_retire_is_skipped_when_an_install_step_failed(self):
        planted, _ = self.plant()
        (self.claude / "CLAUDE.md").mkdir()  # the global file cannot be backed up or written
        r = self.install("--retire-v5", ok=False)
        self.assertEqual(r.returncode, 1)
        self.assertIn("SKIPPED: an install step above failed", r.stdout)
        self.assertTrue(all(p.exists() for p in planted.values()))


class GuardTest(InstallCase):
    def git(self, repo, *args, ok=True):
        r = subprocess.run(["git", *args], cwd=repo, env=self.env, capture_output=True, text=True)
        if ok:
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def test_installed_pre_push_hook_blocks_a_planted_secret(self):
        self.install()
        repo, remote = self.home / "work", self.home / "remote.git"
        repo.mkdir()
        self.git(self.home, "init", "-q", "--bare", str(remote))
        self.git(repo, "init", "-q", "-b", "main")
        self.write(repo / "README.md", "fixture\n")
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-q", "-m", "init")
        self.git(repo, "remote", "add", "origin", str(remote))
        scripts = self.claude / "skills" / SKILL / "scripts"
        r = subprocess.run(["bash", str(scripts / "git-hooks.sh"), str(repo)], env=self.env,
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn(str(scripts / "guard.py"), (repo / ".git" / "hooks" / "pre-push").read_text())
        # The installed pre-commit hook needs a private-name list; a synthetic one, never the real.
        names = self.write(self.home / "names.txt", "zarquon-widget\n")
        self.env["PD_PRIVATE_IDENTIFIERS"] = str(names)

        self.git(repo, "checkout", "-q", "-b", "clean")
        self.write(repo / "notes.txt", "nothing secret\n")
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-q", "-m", "clean")
        self.git(repo, "push", "-q", "origin", "clean")  # the control: the hook lets this through

        self.git(repo, "checkout", "-q", "-b", "leak")
        key = "AKIA" + "Q7RZM2XK4PLD9WTE"
        self.write(repo / "config.py", f'AWS_KEY = "{key}"\n')
        self.git(repo, "add", "-A")
        self.git(repo, "commit", "-q", "-m", "leak", "--no-verify")  # reach pre-push past pre-commit
        r = self.git(repo, "push", "origin", "leak", ok=False)
        self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("guard BLOCKED", r.stdout + r.stderr)
        self.assertIn("AWS access key id", r.stdout + r.stderr)
        self.assertNotIn("leak", self.git(remote, "branch").stdout)

    def tree_scan_guard(self, files: dict[str, str], links: dict[str, str]):
        """Build a fixture repo (files committed with -f, then symlinks added), stage it the way
        verify.sh does, and return the guard's result over the scratch tree."""
        repo = self.home / f"fixture{len(list(self.home.glob('fixture*')))}"
        repo.mkdir()
        self.git(repo, "init", "-q", "-b", "main")
        self.write(repo / ".gitignore", "*.log\n")
        for rel, text in files.items():
            self.write(repo / rel, text)
        for rel, target in links.items():
            os.symlink(target, repo / rel)
        self.git(repo, "add", "-A", "-f")
        self.git(repo, "commit", "-q", "-m", "init")
        names = self.write(self.home / "names.txt", "zarquon-widget\n")
        env = {**self.env, "PD_PRIVATE_IDENTIFIERS": str(names)}
        scan = self.home / (repo.name + "-scan")
        r = subprocess.run(["python3", str(INSTALL / "tests" / "tree_scan.py"), str(repo), str(scan)],
                           env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        guard = SKILLS / SKILL / "scripts" / "guard.py"
        return subprocess.run(["python3", str(guard), "--staged"], cwd=scan, env=env,
                              capture_output=True, text=True)

    def test_tree_guard_scans_ignored_tracked_files_and_symlinks(self):
        control = self.tree_scan_guard({"notes.txt": "nothing secret\n"}, {})
        self.assertEqual(control.returncode, 0, control.stdout + control.stderr)
        ignored = self.tree_scan_guard({"build.log": "see zarquon-widget\n"}, {})
        self.assertNotEqual(ignored.returncode, 0, "a tracked file an ignore rule matches went unscanned")
        link = self.tree_scan_guard({"notes.txt": "nothing secret\n"}, {"pointer": "/srv/zarquon-widget/data"})
        self.assertNotEqual(link.returncode, 0, "a symlink's link text went unscanned")


class LinksInVerify(unittest.TestCase):
    def test_verify_runs_the_shipped_link_check(self):
        text = (INSTALL / "verify.sh").read_text(encoding="utf-8")
        self.assertIn('docs.py" links "$ROOT"', text)
        self.assertNotIn("link_check.py", text)


class E2ERunTest(InstallCase):
    def test_e2e_run_rehearses_install_identity_and_rollback(self):
        """The skill's e2e_run.sh, in this fixture's scratch HOME: the install and uninstall of a
        disposable home are byte-checked and the D29 rollback sequence runs in a temporary clone."""
        r = subprocess.run(["bash", str(SKILLS / SKILL / "tests" / "e2e_run.sh")], env=self.env,
                           capture_output=True, text=True, cwd=self.home, timeout=600)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for check in ("install", "uninstall", "rollback to v6-base", "uninstall after rollback"):
            self.assertRegex(r.stdout, rf"(?m)^e2e_run: {check} +ok \(")
        for harness in ("claude", "codex"):
            for check in ("migration negatives", "migration missing proofs", "migration fresh proofs",
                          "migration immutable bytes", "migration stale tree", "migration environment",
                          "migration DONE"):
                self.assertRegex(r.stdout, rf"(?m)^e2e_run: {harness} {check} +ok \(")
        self.assertRegex(r.stdout.splitlines()[-1], r"^e2e_run: PASS \(.*install byte-identity, rollback to v6-base\)$")


class M2InstallFixes(InstallCase):
    """The M2 diff review's installer findings, one closing test each."""

    def test_install_and_parity_support_spaces_in_harness_homes(self):
        self.codex.rmdir()  # the fixture's own Codex home; this test uses the spaced one only
        spaced = self.home / "my home"
        claude, codex = spaced / ".claude", spaced / ".codex"
        codex.mkdir(parents=True)
        self.env.update(HOME=str(spaced), CODEX_HOME=str(codex))
        self.install()
        # A split path would land beside "my home" (an absolute "<home>/my") or under the cwd ("home/...").
        self.assertEqual(sorted(p.name for p in self.home.iterdir()), ["my home"])
        for root, name in ((claude, "CLAUDE.md"), (codex, "AGENTS.md")):
            self.assertEqual((root / name).read_text(encoding="utf-8"), GLOBAL)
            self.assertTrue((root / "skills" / SKILL / "SKILL.md").is_file(), root)
        r = subprocess.run(["bash", str(INSTALL / "verify.sh"), "--installed-only"], env=self.env,
                           capture_output=True, text=True, cwd=self.home)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("verify: installed_parity ok", r.stdout)
        self.assertEqual(r.stdout.strip().splitlines()[-1], "verify: PASS")
        self.assertEqual(sorted(p.name for p in self.home.iterdir()), ["my home"])

    def test_uninstall_preserves_preexisting_unknown_skill_files(self):
        skill = self.claude / "skills" / SKILL
        mine = self.write(skill / "scripts" / "my_local_tool.py", "mine\n")
        notes = self.write(skill / "notes" / "todo.md", "mine too\n")
        self.install()
        dry = self.install("--uninstall", "--dry-run").stdout
        self.assertIn(f"left in place (not in this package): {mine}", dry)
        out = self.install("--uninstall").stdout
        self.assertEqual(mine.read_text(), "mine\n")
        self.assertEqual(notes.read_text(), "mine too\n")
        self.assertIn(f"left in place (not in this package): {mine}", out)
        self.assertIn(f"left in place (not in this package): {notes}", out)
        # Only the foreign files and the directories holding them remain; every shipped file is gone.
        left = sorted(str(p.relative_to(skill)) for p in skill.rglob("*"))
        self.assertEqual(left, ["notes", "notes/todo.md", "scripts", "scripts/my_local_tool.py"])
        self.assertFalse((self.codex / "skills").exists(), "a skill holding only shipped files goes whole")

    def test_global_instruction_symlink_target_survives_install_and_uninstall(self):
        target = self.write(self.home / "dotfiles" / "CLAUDE.md", "my own rules\n")
        same = self.write(self.home / "dotfiles" / "AGENTS.md", GLOBAL)
        self.claude.mkdir()
        link, same_link = self.claude / "CLAUDE.md", self.codex / "AGENTS.md"
        link.symlink_to(target)
        same_link.symlink_to(same)

        self.install()
        self.assertEqual(target.read_text(), "my own rules\n", "install wrote through the symlink")
        self.assertFalse(link.is_symlink())
        self.assertEqual(link.read_text(encoding="utf-8"), GLOBAL)
        backups = list(self.claude.glob("CLAUDE.md.bak-*"))
        self.assertEqual(len(backups), 1)
        self.assertTrue(backups[0].is_symlink(), "the link itself is the backup")
        self.assertEqual(os.readlink(backups[0]), str(target))
        # Equal content behind a symlink: no write, no backup.
        self.assertTrue(same_link.is_symlink())
        self.assertFalse(list(self.codex.glob("AGENTS.md.bak-*")))

        self.install("--uninstall")
        self.assertTrue(link.is_symlink(), "uninstall restores the link")
        self.assertEqual(os.readlink(link), str(target))
        self.assertEqual(target.read_text(), "my own rules\n")
        self.assertFalse(list(self.claude.glob("CLAUDE.md.bak-*")))
        self.assertTrue(same_link.is_symlink(), "a symlink the installer did not write stays")
        self.assertEqual(same.read_text(encoding="utf-8"), GLOBAL)


if __name__ == "__main__":
    unittest.main()
