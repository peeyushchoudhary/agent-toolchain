"""Private report coverage from disposable checkouts, check history and transcripts."""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path

from test_usage import jsonl

SKILL = Path(__file__).resolve().parents[1] / "skills" / "execution-methodology"
sys.path.insert(0, str(SKILL / "tests"))
from fixtures.goal_fixture import Repo, env  # noqa: E402

SCRIPTS = SKILL / "scripts"


class ReportTest(unittest.TestCase):
    def test_private_wait_report(self):
        repo, other = Repo(), Repo()
        self.addCleanup(repo.cleanup)
        self.addCleanup(other.cleanup)
        with tempfile.TemporaryDirectory(prefix="report-fixture-") as scratch:
            home = Path(scratch).resolve()
            linked = home / "linked"
            repo.git("worktree", "add", "-q", "--detach", str(linked))
            tree = repo.tree()
            self.assertEqual(other.tree(), tree)
            goal = "fixture-private-goal"
            command = "python3 emit.py # <fixture-private-command>"

            def digest(value):
                return hashlib.sha256(value.encode()).hexdigest()

            # An ordinary receipt under the heavy lock writes the two row shapes the report reads.
            result = repo.gate("receipt", "--goal", goal, "--name", "full_gate", "--cmd", command,
                               "--heavy-lock", str(home / "heavy.lock"))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            checks = repo.path(f".runs/{goal}/checks.jsonl")
            receipt, = checks.parent.joinpath("receipts").glob("*.json")
            self.assertEqual(json.loads(receipt.read_bytes())["verdict"], "PASS")
            admitted, mirror = map(json.loads, checks.read_bytes().splitlines())
            self.assertEqual((admitted["label"], admitted["verdict"], admitted["wait_s"], admitted["tree"]),
                             ("wait", "ADMITTED", 0, tree))
            self.assertEqual((mirror["label"], mirror["verdict"]), ("receipt", "PASS"))

            now = datetime(2026, 1, 15, tzinfo=timezone.utc)
            start = now - timedelta(days=7)
            old = start - timedelta(seconds=1)
            inside = start + timedelta(days=1)
            repo.write("new.txt", "different tree")
            repo.commit("Move to a new tree")
            next_tree = repo.tree()
            second_command = "python3 emit.py # <fixture-private-alternate>"

            def check(**fields):
                return {**mirror, "finished_at": inside.isoformat(), "started_at": inside.isoformat(), **fields}

            def wait(**fields):
                return {**admitted, "finished_at": inside.isoformat(), **fields}

            linked_checks = linked / ".runs" / goal / checks.name
            jsonl(linked_checks, [check(), check(), check(), wait(wait_s=99)])
            jsonl(checks.with_name("unused.jsonl"), [check(), check()])
            jsonl(checks.parent.parent / "other-goal" / checks.name, [check(), check()])
            jsonl(checks, [
                check(started_at=start.isoformat(), duration_s=11),
                check(label="check", started_at=None, verdict="FAIL", duration_s=4),
                check(duration_s=True),
                check(tree=next_tree, duration_s=21),
                check(started_at=old.isoformat()),
                check(started_at="invalid time", finished_at="invalid time"),
                check(label="baseline", verdict="RECORDED", duration_s=90),
                check(verdict="REFUSED", duration_s=0),
                check(label=["check"]),
                check(label="rerun-failed", command=second_command, duration_s=0),
                wait(finished_at=start.isoformat()),
                wait(wait_s=4.5),
                wait(tree=next_tree, wait_s=12),
                wait(wait_s=True),
                wait(wait_s=-1),
                wait(wait_s=None),
                wait(finished_at=old.isoformat(), wait_s=99),
                wait(verdict="PASS", wait_s=99),
            ])
            with checks.open("ab") as stream:
                stream.write(b'{broken\n\xff\n[]\n' + b'[' * 3000 + b']' * 3000 + b'\n')

            def response(stamp, ident, input_):
                return {"type": "token_usage_record", "timestamp": stamp.isoformat(), "payload": {
                    "response_id": ident, "usage": {"input_tokens": input_, "cached_input_tokens": 2,
                                                   "output_tokens": 3, "reasoning_output_tokens": 1}}}

            sessions = home / ".codex" / "sessions"
            first = response(start, "fixture-private-response-first", 10)
            for name, cwd, rows in (
                ("main", repo.dir, [response(old, "fixture-private-old", 99), first]),
                ("linked", linked, [first, response(inside, "fixture-private-response-second", 20)]),
                ("other", other.dir, [response(inside, "fixture-private-unrelated", 99)]),
            ):
                jsonl(sessions / f"{name}.jsonl", [{"type": "session_meta", "payload": {"cwd": str(cwd)}}, *rows])

            evidence = {path: path.read_bytes() for path in (checks, linked_checks, receipt)}
            launch = ("import sys; from datetime import datetime; from unittest.mock import patch\n"
                      "sys.path.insert(0, sys.argv.pop(1)); import report\n"
                      "now = datetime.fromisoformat(sys.argv.pop(1))\n"
                      "with patch.object(report, 'datetime', wraps=datetime) as clock:\n"
                      "    clock.now.return_value = now\n"
                      "    sys.exit(report.main())\n")

            def run(*args, cwd=repo.dir):
                return subprocess.run(
                    [sys.executable, "-B", "-c", launch, str(SCRIPTS), now.isoformat(),
                     "--goal", goal, *args],
                    cwd=cwd, env=env(HOME=str(home), CODEX_HOME=str(home / ".codex")),
                    capture_output=True, text=True, timeout=10)

            result = run()
            self.assertEqual((result.returncode, result.stderr), (0, ""), result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["window"], {"days": 7, "since": start.isoformat()})
            self.assertEqual(set(data), {"window", "checkout_checks", "repository_usage"})
            local = data["checkout_checks"]
            self.assertTrue(local["available"])
            self.assertEqual(local["verdicts"], dict(PASS=4, FAIL=1, REFUSED=1, RECORDED=1))
            self.assertEqual(local["run_s"], dict(known=4, unknown=1, median=7.5, p95=21))
            self.assertEqual(local["wait_s"], dict(known=3, unknown=3, median=4.5, p95=12))
            self.assertEqual(local["possible_duplicates"], {
                "command": [{"tree": tree, "digest": digest(command), "count": 3}],
            })
            self.assertEqual(data["repository_usage"]["codex"], {
                "input_tokens": 30, "cached_input_tokens": 4, "output_tokens": 6, "reasoning_output_tokens": 2,
                "gross_tokens": 36, "uncached_tokens": 32, "transcripts": 2, "auto_review": None,
            })

            html = run("--html")
            self.assertEqual((html.returncode, html.stderr), (0, ""), html.stderr)
            self.assertIn("<!doctype html>", html.stdout)
            self.assertIn("Repository usage", html.stdout)
            self.assertNotIn("<script", html.stdout)
            self.assertNotIn("href=", html.stdout)
            for private in (str(repo.dir), str(other.dir), str(home), "fixture-private-"):
                self.assertNotIn(private, result.stdout + result.stderr + html.stdout + html.stderr)
            for invalid in ("0", "366", "1.5", "nan"):
                rejected = run("--days", invalid)
                self.assertEqual(rejected.returncode, 2)
                self.assertEqual(rejected.stdout, "")
            empty = run("--days", "1", cwd=other.dir)
            self.assertEqual((empty.returncode, empty.stderr), (0, ""), empty.stderr)
            empty_data = json.loads(empty.stdout)
            self.assertFalse(empty_data["checkout_checks"]["available"])
            self.assertEqual(empty_data["checkout_checks"]["wait_s"], dict(known=0, unknown=0, median=None, p95=None))
            self.assertEqual({path: path.read_bytes() for path in evidence}, evidence)


if __name__ == "__main__":
    unittest.main()
