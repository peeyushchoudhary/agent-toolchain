"""Offline inventory and targeted retirement with real Git worktrees and ownership records."""
from __future__ import annotations

import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills" / "execution-methodology"
sys.path.insert(0, str(SKILL / "tests"))
from fixtures.goal_fixture import Repo, env  # noqa: E402

WORKSPACES = SKILL / "scripts" / "workspaces.py"
sys.path.insert(0, str(WORKSPACES.parent))
import workspaces  # noqa: E402


class WorkspacesTest(unittest.TestCase):
    def test_replaced_checkout_without_birthtime_is_retained(self):
        repo = Repo()
        self.addCleanup(repo.cleanup)
        checkout = repo.path(".claude/worktrees/builder")
        repo.git("worktree", "add", "-q", "-b", "builder", str(checkout))
        own = ("own", "--goal", "F-9", str(checkout))
        self.assertEqual(repo.goal(*own).returncode, 0)
        ledger = repo.path(".runs/F-9/worktrees.jsonl")
        before = ledger.read_bytes()
        args = ["retire", "--goal", "F-9", "--head", repo.git("rev-parse", "HEAD")]
        real_stat = Path.stat

        def without_birthtime(path, *args, **kwargs):
            # Keep only the portable stat fields, even on filesystems that report birth time.
            return os.stat_result(tuple(real_stat(path, *args, **kwargs)))

        def retire(code, *flags):
            output = io.StringIO()
            with patch.dict(os.environ, env()), patch.object(Path, "cwd", return_value=repo.dir), \
                    patch.object(Path, "stat", without_birthtime), redirect_stdout(output):
                result = workspaces.main([*args, *flags, str(checkout)])
            self.assertEqual(result, code, output.getvalue())

        retire(0)
        ledger.write_text(json.dumps(dict(json.loads(before), at="2000-01-01T00:00:00Z")) + "\n")
        retire(1)
        ledger.write_bytes(before)
        retire(0)
        repo.git("worktree", "remove", str(checkout))
        repo.git("worktree", "add", "-q", str(checkout), "builder")
        self.assertEqual(repo.goal(*own).returncode, 0)
        audit = repo.run(WORKSPACES, "audit", str(repo.dir))
        self.assertEqual(audit.returncode, 0, audit.stdout + audit.stderr)
        self.assertEqual(json.loads(audit.stdout)[0]["recorded"], 1)
        retire(1, "--apply", "--idle")
        retire(1)
        self.assertTrue((checkout / ".git").is_file())
        self.assertEqual(ledger.read_bytes(), before)

    def test_owned_nested_checkout_is_retained(self):
        repo = Repo()
        self.addCleanup(repo.cleanup)
        parent = repo.path(".claude/worktrees/outer")
        child = parent / ".claude/worktrees/inner"
        args = ("retire", "--goal", "F-9", "--head", repo.git("rev-parse", "HEAD"))
        for path in (parent, child):
            repo.git("worktree", "add", "-q", "--detach", str(path))
            own = repo.goal("own", "--goal", "F-9", str(path))
            self.assertEqual(own.returncode, 0, own.stdout + own.stderr)
            if path == parent:
                preview = repo.run(WORKSPACES, *args, str(parent))
                self.assertEqual(preview.returncode, 0, preview.stdout + preview.stderr)

        ledger = repo.path(".runs/F-9/worktrees.jsonl")
        before = ledger.read_bytes()
        for path in (child, parent):
            for flags in ((), ("--apply", "--idle")):
                with self.subTest(checkout=path.name, flags=flags):
                    result = repo.run(WORKSPACES, *args, *flags, str(path))
                    self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
                    self.assertIn("nested", result.stdout)
        self.assertTrue((child / ".git").is_file())
        self.assertEqual(ledger.read_bytes(), before)

    def test_combined_removal_records_only_revoke_ownership(self):
        repo = Repo()
        self.addCleanup(repo.cleanup)
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        checkout = Path(scratch.name).resolve() / "worker"
        repo.git("worktree", "add", "-q", "--detach", str(checkout))
        self.assertEqual(repo.goal("own", "--goal", "F-9", str(checkout)).returncode, 0)
        ledger = repo.path(".runs/F-9/worktrees.jsonl")
        own = json.loads(ledger.read_text())
        for extra in ({}, {"reason": "reconciled", "reconciliation": "offline"}):
            with self.subTest(annotations=bool(extra)):
                removed = dict(path=str(checkout), removed=own["at"], branch_removed=own["at"], **extra)
                ledger.write_text(json.dumps(own) + "\n" + json.dumps(removed) + "\n")
                audit = repo.run(WORKSPACES, "audit", str(repo.dir))
                self.assertEqual(audit.returncode, 0, audit.stdout + audit.stderr)
                row, = json.loads(audit.stdout)
                self.assertEqual((row["recorded"], row["unrecorded"]), (0, 1))
                retire = repo.run(WORKSPACES, "retire", "--goal", "F-9", "--head", own["head"],
                                  "--apply", "--idle", str(checkout))
                self.assertEqual(retire.returncode, 1, retire.stdout + retire.stderr)
                self.assertTrue(checkout.is_dir())

    def test_retire_only_integrated_worktree(self):
        repo, other = Repo(), Repo()
        self.addCleanup(repo.cleanup)
        self.addCleanup(other.cleanup)
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        root = Path(scratch.name).resolve()
        base = repo.git("rev-parse", "HEAD")
        ledger = repo.path(".runs/F-9/worktrees.jsonl")

        def builder(name, project=repo, *, parent=root, own=True):
            path = parent / name
            project.git("worktree", "add", "-q", "-b", name, str(path))
            if own:
                result = project.goal("own", "--goal", "F-9", str(path))
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return path

        def git(path, *args):
            return repo.git("-C", str(path), *args)

        def retire(path, *flags, code=0, head=base, cwd=repo.dir):
            result = subprocess.run([sys.executable, str(WORKSPACES), "retire", "--goal", "F-9",
                                     "--head", head, *flags, str(path)], cwd=cwd, env=env(),
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, code, result.stdout + result.stderr)
            return result

        staged = builder("private-staged")
        (staged / "-[file]\n.txt").write_text("integrated\n")
        git(staged, "add", "--", "-[file]\n.txt")
        git(staged, "rm", "-q", "tests/test_a.py")
        ignored = builder("private-ignored")
        (ignored / ".runs").mkdir()
        (ignored / ".runs" / "local").write_text("keep ignored evidence\n")
        untracked = builder("private-untracked")
        (untracked / "local").write_text("keep untracked work\n")
        locked = builder("private-locked")
        repo.git("worktree", "lock", str(locked))
        parent = builder("private-parent")
        nested = builder("private-nested", parent=parent, own=False)
        clean = builder("private-clean", other)
        unowned = builder("private-unowned", own=False)
        gone = builder("private-gone")
        gone_changed = builder("private-gone-changed")
        git(gone_changed, "rm", "-q", "tests/test_a.py")
        for path in (gone, gone_changed):
            shutil.rmtree(path)
        reused = builder("private-reused")

        repo.git("remote", "add", "origin", "blocked://fixture")
        before = ledger.read_bytes()
        index = git(staged, "rev-parse", "--path-format=absolute", "--git-path", "index")
        index_before = Path(index).read_bytes()
        result = repo.run(WORKSPACES, "audit", str(other.dir), str(root / "absent"), str(repo.dir),
                          GIT_DIR=str(other.path(".git")))
        self.assertEqual((result.returncode, result.stderr), (1, ""), result.stdout + result.stderr)
        first, absent, last = json.loads(result.stdout)
        self.assertEqual([(r["slot"], r["state"]) for r in (first, absent, last)],
                         [(1, "ok"), (2, "unavailable"), (3, "ok")])
        self.assertEqual((first["live"], first["recorded"]), (1, 1))
        self.assertEqual({key: last[key] for key in
                          ("live", "missing", "recorded", "unrecorded", "dirty", "ignored", "locked", "nested")},
                         {"live": 8, "missing": 2, "recorded": 8, "unrecorded": 2, "dirty": 3,
                          "ignored": 1, "locked": 1, "nested": 1})
        self.assertNotIn(str(root), result.stdout)
        self.assertNotIn("private-", result.stdout)
        self.assertEqual(ledger.read_bytes(), before)
        self.assertEqual(Path(index).read_bytes(), index_before)

        broken = root / "private-broken"
        broken.mkdir()
        (broken / ".git").write_text("gitdir: absent\n")
        result = repo.run(WORKSPACES, "audit", str(broken), str(other.dir))
        self.assertEqual((result.returncode, result.stderr), (2, ""), result.stdout + result.stderr)
        self.assertEqual([row["state"] for row in json.loads(result.stdout)], ["git_error", "ok"])
        self.assertNotIn("private-", result.stdout)

        retire(reused)
        repo.git("worktree", "remove", str(reused))
        repo.git("worktree", "add", "-q", str(reused), reused.name)
        retire(reused, "--apply", "--idle", code=1)
        self.assertTrue(reused.is_dir())

        repo.write("-[file]\n.txt", "integrated\n")
        repo.commit("integrate only the addition")
        retire(staged, code=1)
        repo.git("rm", "-q", "tests/test_a.py")
        repo.commit("integrate the deletion")
        retire(staged)
        retire(staged, "--apply", code=2)
        self.assertEqual(ledger.read_bytes(), before)
        (staged / "emit.py").write_text("unstaged after preview\n")
        retire(staged, "--apply", "--idle", code=1)
        git(staged, "restore", "emit.py")
        git(staged, "update-index", "--assume-unchanged", "emit.py")
        retire(staged, "--apply", "--idle", code=1)
        git(staged, "update-index", "--no-assume-unchanged", "emit.py")

        alias = root / "alias"
        alias.symlink_to(staged, target_is_directory=True)
        for path in (repo.dir, alias, ignored, untracked, locked, parent, nested, unowned, clean, gone_changed):
            with self.subTest(path=path.name):
                retire(path, "--apply", "--idle", code=1)
        retire(staged, "--apply", "--idle", code=1, cwd=staged)
        retire(staged, "--apply", "--idle", code=1, cwd=unowned)
        self.assertEqual(ledger.read_bytes(), before)
        retire(staged, "--apply", "--idle")
        self.assertFalse(staged.exists())
        retire(staged, "--apply", "--idle", code=1)
        retire(gone)
        retire(gone, "--apply", "--idle")
        listed = repo.git("worktree", "list", "--porcelain", "-z")
        self.assertNotIn(f"worktree {gone}\0", listed)
        self.assertIn(f"worktree {gone_changed}\0", listed)
        self.assertEqual((ignored / ".runs/local").read_text(), "keep ignored evidence\n")
        self.assertEqual((untracked / "local").read_text(), "keep untracked work\n")
        self.assertTrue(all(p.is_dir() for p in (locked, parent, nested, unowned, clean)))
        for path in (staged, gone, gone_changed):
            self.assertEqual(repo.git("rev-parse", f"refs/heads/{path.name}"), base)
        removed = [json.loads(line) for line in ledger.read_bytes()[len(before):].splitlines()]
        self.assertEqual([row["path"] for row in removed], [str(staged), str(gone)])
        self.assertTrue(all(set(row) == {"path", "removed"} for row in removed))
        repo.git("worktree", "add", "-q", str(staged), staged.name)
        retire(staged, "--apply", "--idle", code=1)
        self.assertTrue(staged.is_dir())

        sample = root / "detached-sample"
        other.git("worktree", "add", "-q", "--detach", str(sample))
        result = other.goal("own", "--goal", "F-9", str(sample))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        retire(sample, "--apply", "--idle", cwd=other.dir, head=other.git("rev-parse", "HEAD"))
        self.assertFalse(sample.exists())
        self.assertTrue(clean.is_dir())


if __name__ == "__main__":
    unittest.main()
