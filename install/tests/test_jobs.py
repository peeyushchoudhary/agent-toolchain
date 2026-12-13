"""Exercise the shared queue with the gate's real scratch repositories and marker-based holders."""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import shlex
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "execution-methodology"
sys.path.insert(0, str(SKILL / "tests"))
from fixtures.goal_fixture import Repo, env  # noqa: E402

JOBS = SKILL / "scripts" / "jobs.py"
EMIT = "python3 emit.py"
HOLD = """import fcntl, pathlib, runpy, sys, time
ready, release, order = map(pathlib.Path, sys.argv[1:])
with order.open('a') as out:
    print(ready.name, file=out)
lease = ready.with_suffix(".child").open("w")
fcntl.flock(lease, fcntl.LOCK_EX)
ready.touch()
end = time.monotonic() + 30
while not release.exists():
    if time.monotonic() >= end:
        sys.exit('release marker timed out')
    time.sleep(0.01)
runpy.run_path("emit.py", run_name="__main__")
"""


class JobsTest(unittest.TestCase):
    def setUp(self):
        scratch = tempfile.TemporaryDirectory(prefix="jobs-test-")
        self.addCleanup(scratch.cleanup)
        self.scratch = Path(scratch.name).resolve()
        self.state = self.scratch / "state"
        self.state.mkdir(mode=0o700)
        self.first, self.second = Repo(), Repo()
        self.addCleanup(self.first.cleanup)
        self.addCleanup(self.second.cleanup)
        self.side = self.scratch / "side"
        self.first.git("worktree", "add", "-q", "--detach", str(self.side))

    def args(self, verb, job, session="one", state=None):
        return [str(JOBS), verb, "--state", str(state or self.state), "--goal", "F-9",
                "--session", session, "--job", job]

    def invocation(self, job, cmd=EMIT, session="one", priority="normal", kind="check", tree=None, state=None):
        return [*self.args("run", job, session, state), "--tree", tree or self.first.tree(),
                "--kind", kind, "--cmd", cmd, "--priority", priority]

    def run_cli(self, cwd, *args, **extra):
        return subprocess.run([sys.executable, *args], cwd=cwd, env=env(**extra),
                              capture_output=True, text=True, timeout=10)

    def launch(self, cwd, *args):
        proc = subprocess.Popen([sys.executable, *args], cwd=cwd, env=env(),
                                stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
                                start_new_session=True)

        def cleanup():
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.communicate(timeout=10)

        self.addCleanup(cleanup)
        return proc

    def finish(self, proc, code):
        out, err = proc.communicate(timeout=10)
        self.assertEqual(proc.returncode, code, out + err)
        return out

    def wait_for(self, predicate):
        end = time.monotonic() + 10
        while time.monotonic() < end:
            value = predicate()
            if value:
                return value
            time.sleep(0.01)
        self.fail("timed out waiting for marker or job state")

    def status(self, cwd, job, session="one", wait=0):
        res = self.run_cli(cwd, *self.args("status", job, session), "--wait", str(wait))
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        return json.loads(res.stdout)

    def queued(self, cwd, job, cmd=EMIT, session="one", priority="normal", kind="check"):
        proc = self.launch(cwd, *self.invocation(job, cmd, session, priority, kind))
        self.wait_for(lambda: self.status(cwd, job, session)["state"] == "queued")
        return proc

    def holder(self, job):
        return "exec " + shlex.join([sys.executable, "-c", HOLD, str(self.scratch / job),
                                     str(self.scratch / f"release-{job}"), str(self.scratch / "order")])

    def release(self, job):
        (self.scratch / f"release-{job}").touch()

    def test_changed_repository_binding_before_admission(self):
        gitfile = self.side / ".git"
        original = gitfile.read_text()
        replacement = f"gitdir: {self.second.path('.git')}\n"
        self.assertEqual(self.first.tree(), self.second.tree())

        with (self.state / "heavy.lock").open("a") as heavy:
            fcntl.flock(heavy, fcntl.LOCK_EX)
            waiting = self.queued(self.side, "waiting", kind="full_gate")
            gitfile.write_text(replacement)
            self.assertEqual(self.first.git("-C", str(self.side), "status", "--porcelain"), "")
        self.assertEqual(json.loads(self.finish(waiting, 2))["state"], "stale")
        self.assertFalse((self.side / ".runs").exists())

        gitfile.write_text(original)
        self.assertEqual(self.status(self.side, "waiting")["state"], "stale")
        running = self.launch(self.side, *self.invocation("running", self.holder("running"), kind="full_gate"))
        self.wait_for((self.scratch / "running").exists)
        gitfile.write_text(replacement)
        self.release("running")
        self.assertEqual(json.loads(self.finish(running, 2))["state"], "stale")
        (receipt,) = (self.side / ".runs/F-9/receipts").glob("*.json")
        self.assertEqual(json.loads(receipt.read_text())["verdict"], "FAIL")

    def test_status_deadline_with_held_schedule_lock(self):
        with (self.state / "heavy.lock").open("a") as heavy:
            fcntl.flock(heavy, fcntl.LOCK_EX)
            pending = self.queued(self.first.dir, "pending")
            with (self.state / "schedule.lock").open("r+") as schedule:
                fcntl.flock(schedule, fcntl.LOCK_EX)
                for wait in ("0", "0.2"):
                    proc = self.launch(self.first.dir, *self.args("status", "pending"), "--wait", wait)
                    try:
                        out, err = proc.communicate(timeout=2)
                    except subprocess.TimeoutExpired:
                        self.fail(f"status --wait {wait} blocked on the scheduling lock")
                    self.assertEqual(proc.returncode, 0, out + err)
                    self.assertEqual(json.loads(out)["state"], "queued")
        self.finish(pending, 0)

    def test_duplicate_ledger_fields_fail_closed(self):
        running = self.launch(self.first.dir, *self.invocation("running", self.holder("running")))
        self.wait_for((self.scratch / "running").exists)
        os.killpg(running.pid, signal.SIGKILL)
        self.finish(running, -signal.SIGKILL)
        self.assertEqual(self.status(self.first.dir, "running")["state"], "interrupted")

        ledger = self.state / "jobs.json"
        original = ledger.read_text()
        for duplicate in ('"state":"running"', '"acknowledged":true'):
            with self.subTest(duplicate=duplicate):
                ambiguous = original.replace("}", "," + duplicate + "}", 1)
                ledger.write_text(ambiguous)
                status = self.run_cli(self.first.dir, *self.args("status", "running"))
                self.assertEqual(status.returncode, 2, status.stdout + status.stderr)
                successor = self.run_cli(self.second.dir, *self.invocation("successor"))
                self.assertEqual(successor.returncode, 2, successor.stdout + successor.stderr)
                self.assertFalse(self.second.path(".runs").exists())
                self.assertEqual(ledger.read_text(), ambiguous)

    def test_fair_session_jobs(self):
        first, second = self.first.dir, self.second.dir
        legacy = self.launch(second, str(SKILL / "scripts" / "gate.py"), "check", "--goal", "F-9",
                             "--heavy-lock", str(self.state / "heavy.lock"), "--cmd", self.holder("legacy"))
        self.wait_for((self.scratch / "legacy").exists)
        self.assertEqual(self.status(first, "normal")["state"], "missing")
        normal = self.queued(first, "normal", self.holder("normal"))
        abandoned = self.queued(self.side, "abandoned")
        self.assertEqual(self.run_cli(first, *self.args("acknowledge", "abandoned")).returncode, 2)
        abandoned.kill()
        self.finish(abandoned, -signal.SIGKILL)
        self.assertEqual(self.status(self.side, "abandoned")["state"], "interrupted")
        self.assertEqual(self.run_cli(first, *self.args("acknowledge", "abandoned")).returncode, 2)
        older = self.queued(self.side, "older", self.holder("older"), "two")
        sample = self.queued(second, "sample", self.holder("sample"), priority="sample")
        peer = self.queued(second, "peer", self.holder("peer"))
        release = self.queued(first, "release", self.holder("release"), priority="release")
        duplicate = self.launch(first, *self.invocation("normal", self.holder("normal")))
        distinct = self.queued(first, "normal", self.holder("distinct"), session="two", priority="sample")
        conflict = self.run_cli(first, *self.invocation("normal", EMIT))
        self.assertEqual(conflict.returncode, 2, conflict.stdout + conflict.stderr)
        self.assertEqual(self.status(self.side, "normal")["state"], "missing")
        self.assertEqual(self.first.gate("check", "--cmd", EMIT).returncode, 0)
        self.assertEqual(self.first.gate("check", "--cmd", EMIT, "--heavy-lock",
                                         str(self.state / "heavy.lock")).returncode, 3)
        lock_inode = (self.state / "heavy.lock").stat().st_ino

        self.release("legacy")
        self.finish(legacy, 0)
        # Release first, then rotate to the unserved project, then resume FIFO across linked checkouts.
        order = (("release", release), ("peer", peer), ("normal", normal), ("older", older),
                 ("sample", sample), ("distinct", distinct))
        for name, proc in order:
            self.wait_for((self.scratch / name).exists)
            self.release(name)
            self.finish(proc, 0)
        self.finish(duplicate, 0)
        self.assertEqual((self.scratch / "order").read_text().splitlines(),
                         ["legacy", "release", "peer", "normal", "older", "sample", "distinct"])
        self.assertEqual((self.state / "heavy.lock").stat().st_ino, lock_inode)
        passed = self.status(first, "normal", wait=1)
        self.assertEqual((passed["state"], passed["current"]), ("passed", True))
        self.assertGreater(passed["wait_s"], 0)
        self.assertGreaterEqual(passed["run_s"], 0)

        # Dirtiness while queued, stale history on another tree, and a real gate failure.
        blocked = self.launch(second, *self.invocation("blocked", self.holder("blocked")))
        self.wait_for((self.scratch / "blocked").exists)
        stale = self.queued(first, "stale")
        self.first.write("stray.txt", "dirty")
        self.release("blocked")
        self.finish(blocked, 0)
        self.finish(stale, 2)
        self.assertEqual(self.status(first, "stale")["state"], "stale")
        self.assertFalse(self.status(first, "normal")["current"])
        self.first.path("stray.txt").unlink()
        failure = self.run_cli(first, *self.invocation("failure"), GATE_FIXTURE_MODE="crash")
        self.assertEqual(failure.returncode, 1, failure.stdout + failure.stderr)
        self.assertEqual(self.status(first, "failure")["state"], "failed")

        # Restoration leaves a clean tree, so the in-process gate check must prevent PASS evidence.
        restoring = self.launch(first, *self.invocation("restore", self.holder("restore"), kind="full_gate"))
        self.wait_for((self.scratch / "restore").exists)
        original = self.first.read("docs/design.md")
        self.first.write("docs/design.md", "changed")
        self.first.write("docs/design.md", original)
        self.release("restore")
        self.finish(restoring, 2)
        self.assertEqual(self.status(first, "restore")["state"], "stale")
        (receipt,) = list(self.first.path(".runs/F-9/receipts").glob("*.json"))
        recorded = json.loads(receipt.read_text())
        self.assertEqual((recorded["verdict"], recorded["tree"], recorded["name"]),
                         ("FAIL", self.first.tree(), "full_gate"))

        # A dead admitted worker blocks all queued projects until the child is checked and the
        # interrupted job is acknowledged, even if its checkout has already been removed.
        running = self.launch(self.side, *self.invocation("running", self.holder("running")))
        self.wait_for((self.scratch / "running").exists)
        follower = self.queued(second, "follower", self.holder("follower"))
        self.assertEqual(self.run_cli(first, *self.args("acknowledge", "running")).returncode, 2)
        running.kill()
        self.assertEqual(self.status(self.side, "running")["state"], "interrupted")
        self.assertEqual(self.status(second, "follower", wait=0.2)["state"], "queued")
        self.assertEqual(self.run_cli(second, *self.args("acknowledge", "running")).returncode, 2)

        def child_stopped():
            with (self.scratch / "running.child").open() as lease:
                try:
                    fcntl.flock(lease, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    return False
                return True

        self.assertFalse(child_stopped())
        retry = self.run_cli(self.side, *self.invocation("running", self.holder("running")))
        self.assertEqual(retry.returncode, 2, retry.stdout + retry.stderr)
        self.release("running")
        self.wait_for(child_stopped)
        self.finish(running, -signal.SIGKILL)
        self.first.git("worktree", "remove", str(self.side))
        ack = self.run_cli(first, *self.args("acknowledge", "running"))
        self.assertEqual(ack.returncode, 0, ack.stdout + ack.stderr)
        self.assertEqual(json.loads(ack.stdout)["state"], "interrupted")
        self.wait_for((self.scratch / "follower").exists)
        self.release("follower")
        self.finish(follower, 0)

        # An existing ID never triggers replay, and project history includes its removed checkout.
        project_query = ("import json, sys; sys.path.insert(0, sys.argv[1]); import jobs; "
                         "print(json.dumps(jobs.project_records(sys.argv[2], 'F-9')))")
        rows = self.run_cli(first, "-B", "-c", project_query, str(JOBS.parent), str(self.state))
        self.assertEqual(rows.returncode, 0, rows.stderr)
        history = json.loads(rows.stdout)
        self.assertEqual([row["state"] for row in history].count("interrupted"), 2)
        self.assertEqual(len(history), 9)
        self.assertNotIn(str(self.scratch), rows.stdout)
        self.assertNotIn(EMIT, rows.stdout)
        for row in history:
            self.assertLessEqual({"tree", "kind", "state", "queued_at", "wait_s", "run_s", "command_hash", "work"},
                                 row.keys())

        e2e = self.run_cli(second, *self.invocation("e2e", kind="e2e"), "--work", "shared-tests")
        self.assertEqual(e2e.returncode, 0, e2e.stdout + e2e.stderr)
        (receipt,) = list(self.second.path(".runs/F-9/receipts").glob("*.json"))
        evidence = json.loads(receipt.read_text())
        self.assertEqual((evidence["verdict"], evidence["tree"], evidence["name"], evidence["command"]),
                         ("PASS", self.second.tree(), "e2e", EMIT))
        rows = self.run_cli(second, "-B", "-c", project_query, str(JOBS.parent), str(self.state))
        self.assertEqual(rows.returncode, 0, rows.stderr)
        e2e_row = next(row for row in json.loads(rows.stdout) if row["kind"] == "e2e")
        self.assertEqual(e2e_row["work"], hashlib.sha256(b"shared-tests").hexdigest())

        tree = self.first.tree()
        self.first.write("new.txt", "new")
        self.first.commit("new tree")
        self.assertEqual(self.status(first, "normal")["state"], "passed")
        self.assertFalse(self.status(first, "normal")["current"])
        self.assertEqual(self.run_cli(first, *self.invocation("normal", self.holder("normal"), tree=tree)).returncode,
                         2)
        self.assertEqual((self.scratch / "order").read_text().splitlines().count("normal"), 1)

        inside = self.first.path(".runs/unsafe")
        inside.mkdir()
        alias = self.scratch / "alias"
        alias.symlink_to(self.state)
        public = self.scratch / "public"
        public.mkdir(mode=0o755)
        for unsafe in (Path("relative"), inside, alias, public):
            with self.subTest(state=unsafe):
                res = self.run_cli(first, *self.invocation("unsafe", state=unsafe))
                self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
        malformed = self.scratch / "malformed"
        malformed.mkdir(mode=0o700)
        (malformed / "jobs.json").write_text('[{"state":"running"}]')
        refused = self.run_cli(first, *self.args("status", "unsafe", state=malformed))
        self.assertEqual(refused.returncode, 2, refused.stdout + refused.stderr)
        self.assertIn("malformed job ledger", refused.stderr)
        for invalid in (self.invocation("../unsafe"), self.invocation("short-tree", tree=tree[:12])):
            res = self.run_cli(first, *invalid)
            self.assertEqual(res.returncode, 2, res.stdout + res.stderr)


if __name__ == "__main__":
    unittest.main()
