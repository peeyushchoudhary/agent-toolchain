"""Repository cost from planted transcripts in disposable harness homes."""
from __future__ import annotations

import json
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / "skills" / "execution-methodology"
sys.path.insert(0, str(SKILL / "tests"))
from fixtures.goal_fixture import GOAL, Repo, env  # noqa: E402

sys.path.insert(0, str(GOAL.parent))


def jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


class UsageTest(unittest.TestCase):
    def test_worktree_response_accounting(self):
        repo, other = Repo(), Repo()
        self.addCleanup(repo.cleanup)
        self.addCleanup(other.cleanup)
        with tempfile.TemporaryDirectory(prefix="usage-fixture-") as scratch:
            home = Path(scratch).resolve()
            linked = home / "linked"
            repo.git("worktree", "add", "-q", "--detach", str(linked))
            nested = repo.dir / "nested"
            repo.git("init", "-q", str(nested))
            codex = home / "codex"
            sessions = codex / "sessions"
            projects = home / ".claude" / "projects"
            start = datetime.fromisoformat(repo.git("log", "-1", "--format=%cI", "goal/F-9/approved"))
            before = (start - timedelta(seconds=1)).isoformat()
            boundary = start.isoformat()
            after = (start + timedelta(seconds=1)).isoformat()
            later = (start + timedelta(seconds=2)).isoformat()

            def meta(cwd, **extra):
                return {"type": "session_meta", "payload": {"cwd": str(cwd), **extra}}

            def count(stamp, input_, cached, output, reasoning):
                total = {"input_tokens": input_, "output_tokens": output}
                if cached is not None:
                    total["cached_input_tokens"] = cached
                if reasoning is not None:
                    total["reasoning_output_tokens"] = reasoning
                return {"type": "event_msg", "timestamp": stamp, "payload": {
                    "type": "token_count", "info": {"total_token_usage": total}}}

            def response(stamp, id_, input_, cached, output, reasoning, model="fixture-model"):
                return {"type": "token_usage_record", "timestamp": stamp, "payload": {
                    "response_id": id_, "model": model, "usage": {
                        "input_tokens": input_, "cached_input_tokens": cached, "output_tokens": output,
                        "reasoning_output_tokens": reasoning, "total_tokens": input_ + output,
                    },
                }}

            first = response(after, "resp-fixture-first", 30, 10, 9, 3)
            old = response(before, "resp-fixture-old", 10, 3, 2, 1)
            jsonl(sessions / "b-main.jsonl", [
                {"type": "session_meta", "payload": ["bad"]}, old, meta(repo.dir / "tests"),
                count(before, 100, 25, 20, 6), count(boundary, 120, 30, 25, 7),
                first, first, count(after, 156, 42, 36, 11), count(after, 156, 42, 36, 11),
                response(after, "resp-fixture-next", 13, 4, 4, 1), count(after, 169, 46, 40, 12),
                count(after, "4000", 48, 44, 14), count(after, 180, 48, 44, 14),
            ])
            duplicate_count = count(after, 40, 13, 11, 4)
            duplicate_count["payload"]["response_id"] = "resp-fixture-old"
            duplicate_count["payload"]["info"]["last_token_usage"] = {
                "input_tokens": 10, "cached_input_tokens": 3, "output_tokens": 2, "reasoning_output_tokens": 1}
            jsonl(sessions / "a-copy.jsonl", [
                meta(linked), first, count(after, 30, 10, 9, 3),
                {**old, "timestamp": after}, duplicate_count, duplicate_count,
                count(after, 42, 14, 12, 4),
            ])
            review = response(after, "resp-fixture-review", 7, 2, 5, 2, model="codex-auto-review")
            jsonl(sessions / "c-review.jsonl", [
                meta(linked / "tests"), review, count(after, 9, 3, 6, 2),
                response("bad time", "resp-fixture-invalid", 999, 0, 999, 0),
                response(after, ["bad id"], 999, 0, 999, 0),
            ])
            for name, unrelated in (("other", other.dir), ("nested", nested)):
                jsonl(sessions / f"{name}.jsonl", [meta(unrelated), count(after, 999, 0, 999, 0)])
            with (sessions / "b-main.jsonl").open("ab") as file:
                file.write(b'{broken\n\xff\n[]\n' + b'[' * 3000 + b']' * 3000 + b'\n')

            def message(stamp, id_, input_, created, cached, output, cwd):
                return {"type": "assistant", "timestamp": stamp, "cwd": str(cwd), "message": {
                    "id": id_, "usage": {"input_tokens": input_, "cache_creation_input_tokens": created,
                                         "cache_read_input_tokens": cached, "output_tokens": output}}}

            def claude(cwd):
                return projects / re.sub(r"[^A-Za-z0-9]", "-", str(cwd))

            msg = message(after, "msg-fixture-first", 10, 3, 5, 4, repo.dir)
            jsonl(claude(repo.dir) / "main.jsonl", [msg, message(before, "old", 999, 0, 0, 0, repo.dir)])
            jsonl(claude(linked) / "main" / "subagents" / "agent.jsonl", [
                {**msg, "cwd": str(linked)}, message(boundary, "second", 7, 0, 2, 3, linked),
                message(after, "bad", True, 0, 0, 999, linked),
            ])
            for unrelated in (other.dir, nested):
                jsonl(claude(unrelated) / "main.jsonl", [message(after, "other", 999, 0, 0, 999, unrelated)])

            def cost(cwd, *args):
                return subprocess.run([sys.executable, str(GOAL), "cost", *args], cwd=cwd,
                                      env=env(HOME=str(home), CODEX_HOME=str(codex)), capture_output=True,
                                      text=True, timeout=30)

            def totals(input_, cached, output, reasoning, transcripts):
                return {"input_tokens": input_, "cached_input_tokens": cached, "output_tokens": output,
                        "reasoning_output_tokens": reasoning, "gross_tokens": input_ + output,
                        "uncached_tokens": None if cached is None else input_ - cached + output,
                        "transcripts": transcripts}

            expected = {
                "claude": {**totals(27, 7, 7, None, 2), "auto_review": None},
                "codex": {**totals(91, 27, 31, 10, 3), "auto_review": totals(7, 2, 5, 2, 1)},
            }
            for root in (repo.dir, linked):
                result = cost(root, "--json")
                self.assertEqual((result.returncode, result.stderr), (0, ""), result.stderr)
                self.assertEqual(json.loads(result.stdout), expected)
                for private in (str(repo.dir), str(linked), str(home), "resp-fixture-", "msg-fixture-"):
                    self.assertNotIn(private, result.stdout + result.stderr)

            self.assertEqual(cost(linked).stdout.splitlines(),
                             ["claude: input 27 output 7 (2 transcripts)", "codex: input 91 output 31 (3 transcripts)"])
            import usage
            with patch.dict("os.environ", {"HOME": str(home), "CODEX_HOME": str(codex)}):
                self.assertEqual(usage.summary(linked, start), expected)

            jsonl(sessions / "later.jsonl", [meta(linked), count(later, 3, None, 2, None)])
            ref = subprocess.run(["git", "commit-tree", "HEAD^{tree}", "-m", "Later window"], cwd=repo.dir,
                                 env=env(GIT_COMMITTER_DATE=later), capture_output=True, text=True, check=True)
            result = cost(linked, "--json", "--since", ref.stdout.strip())
            self.assertEqual((result.returncode, result.stderr), (0, ""), result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["claude"], dict.fromkeys(expected["claude"]))
            self.assertEqual(data["codex"], {**totals(3, None, 2, None, 1), "auto_review": None})

    def codex_totals(self, *events):
        repo = Repo()
        self.addCleanup(repo.cleanup)
        with tempfile.TemporaryDirectory(prefix="usage-fixture-") as scratch:
            stamp = repo.git("log", "-1", "--format=%cI")
            codex = Path(scratch) / "codex"
            jsonl(codex / "sessions" / "rollout.jsonl", [
                {"type": "session_meta", "payload": {"cwd": str(repo.dir)}},
                *({"timestamp": stamp, **event} for event in events),
            ])
            result = repo.goal("cost", "--json", HOME=scratch, CODEX_HOME=str(codex))
            self.assertEqual((result.returncode, result.stderr), (0, ""), result.stderr)
            return json.loads(result.stdout)["codex"]

    def test_counter_precedes_matching_response(self):
        values = {"input_tokens": 30, "cached_input_tokens": 12, "output_tokens": 7, "reasoning_output_tokens": 3}
        counter = {"type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": values}}}
        response = {"type": "token_usage_record", "payload": {
            "response_id": "first", "model": "codex-auto-review", "usage": values}}
        totals = self.codex_totals(counter, response)
        self.assertEqual({key: totals[key] for key in values}, values)
        self.assertEqual(totals["auto_review"]["gross_tokens"], 37)
        self.assertEqual(totals["uncached_tokens"], 25)

        # Legacy growth after a late response must still count, even with missing counter subsets.
        later = {"type": "event_msg", "payload": {"type": "token_count", "info": {
            "total_token_usage": {"input_tokens": 35, "output_tokens": 8}}}}
        totals = self.codex_totals(counter, counter, response, later)
        self.assertEqual(totals["gross_tokens"], 43)
        self.assertIsNone(totals["cached_input_tokens"])

    def test_duplicate_after_counter_preserves_legacy_growth(self):
        values = {"input_tokens": 30, "cached_input_tokens": 10, "output_tokens": 8, "reasoning_output_tokens": 2}
        response = {"type": "token_usage_record", "payload": {
            "response_id": "repeated", "model": "codex-auto-review", "usage": values}}
        counter = {"type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": values}}}
        later = {"input_tokens": 35, "cached_input_tokens": 12, "output_tokens": 9, "reasoning_output_tokens": 3}
        legacy = {"type": "event_msg", "payload": {"type": "token_count", "info": {"total_token_usage": later}}}
        totals = self.codex_totals(response, counter, response, legacy)
        self.assertEqual({key: totals[key] for key in later}, later)
        self.assertEqual(totals["auto_review"]["gross_tokens"], 38)

    def test_legacy_sibling_slug_isolation(self):
        repo = Repo()
        self.addCleanup(repo.cleanup)
        with tempfile.TemporaryDirectory(prefix="usage-fixture-") as scratch:
            home = Path(scratch).resolve()
            linked, sibling = home / "app", home / "app-tools"
            repo.git("worktree", "add", "-q", "--detach", str(linked))
            repo.git("init", "-q", str(sibling))
            stamp = repo.git("log", "-1", "--format=%cI")

            def plant(directory, name, tokens, **extra):
                slug = re.sub(r"[^A-Za-z0-9]", "-", str(directory))
                usage = {"input_tokens": tokens, "output_tokens": 1}
                jsonl(home / ".claude" / "projects" / slug / f"{name}.jsonl", [
                    {"type": "assistant", "timestamp": stamp, "message": {"id": name, "usage": usage}, **extra}])

            plant(linked, "root", 10)
            plant(linked / "tests", "subdirectory", 20)
            plant(sibling, "unrelated", 100)
            plant(sibling / "tests", "unrelated-subdirectory", 200)
            # The sibling and the worktree's tools directory share a slug. An explicit cwd resolves it.
            plant(linked / "tools", "known", 5, cwd=str(linked / "tools"))
            result = repo.goal("cost", "--json", HOME=scratch, CODEX_HOME=str(home / "codex"))
            self.assertEqual((result.returncode, result.stderr), (0, ""), result.stderr)
            totals = json.loads(result.stdout)["claude"]
            self.assertEqual((totals["input_tokens"], totals["output_tokens"], totals["transcripts"]), (35, 3, 3))
