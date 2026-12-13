"""Exercise the bound session over a real stdio connection."""
from __future__ import annotations

import fcntl
import json
import select
import shlex
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parents[1] / "skills" / "execution-methodology"
sys.path.insert(0, str(SKILL / "tests"))
from fixtures.goal_fixture import Repo, env  # noqa: E402

SESSION = SKILL / "scripts" / "session.py"


class SessionTest(unittest.TestCase):
    def launch(self, repo, args):
        proc = subprocess.Popen([sys.executable, "-B", str(SESSION), *args], cwd=repo.dir, env=env(),
                                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                text=True, encoding="utf-8")

        def cleanup():
            if proc.poll() is None:
                proc.kill()
            proc.communicate(timeout=10)

        self.addCleanup(cleanup)
        return proc

    def test_stdio_session_round_trip(self):
        scratch = tempfile.TemporaryDirectory(prefix="session-test-")
        self.addCleanup(scratch.cleanup)
        state = Path(scratch.name).resolve() / "state"
        state.mkdir(mode=0o700)
        repo = Repo()
        self.addCleanup(repo.cleanup)
        tree = repo.tree()
        marker = state / "ran"
        private_log = "private fixture gate output"
        code = ("import runpy, sys; print(sys.argv[2]); "
                "open(sys.argv[1], 'a').write('ran\\n'); runpy.run_path('emit.py', run_name='__main__')")
        cmd = shlex.join([sys.executable, "-c", code, str(marker), private_log])
        args = ["--state", str(state), "--goal", "F-9", "--session", "fixture-session", "--job", "bound",
                "--tree", tree, "--kind", "full_gate", "--cmd", cmd, "--work", "fixture-work"]
        request_id = 0

        def send(proc, message):
            proc.stdin.write(message + "\n")
            proc.stdin.flush()

        def receive(proc):
            self.assertTrue(select.select([proc.stdout], [], [], 10)[0], "no stdio reply")
            line = proc.stdout.readline()
            self.assertTrue(line, "session exited before replying")
            for private in (str(state), str(repo.dir), private_log, "fixture-session", "fixture-work", cmd):
                self.assertNotIn(private, line)
            response = json.loads(line)
            self.assertEqual(response["jsonrpc"], "2.0")
            return response

        def rpc(proc, method, params=None, error=None):
            nonlocal request_id
            request_id += 1
            request = {"jsonrpc": "2.0", "id": request_id, "method": method}
            if params is not None:
                request["params"] = params
            send(proc, json.dumps(request))
            response = receive(proc)
            self.assertEqual(response["id"], request_id)
            if error is not None:
                self.assertEqual(response["error"]["code"], error)
                return None
            return response["result"]

        def connect(argv=args):
            proc = self.launch(repo, argv)
            result = rpc(proc, "initialize", {"protocolVersion": "2025-11-25", "capabilities": {},
                                              "clientInfo": {"name": "fixture", "version": "1"}})
            self.assertEqual(result["protocolVersion"], "2025-11-25")
            self.assertIn("tools", result["capabilities"])
            send(proc, '{"jsonrpc":"2.0","method":"notifications/initialized"}')
            self.assertEqual(rpc(proc, "ping"), {})
            return proc

        def tool(proc, name, arguments=None, error=None):
            params = {"name": name}
            if arguments is not None:
                params["arguments"] = arguments
            result = rpc(proc, "tools/call", params, error)
            if error is None:
                self.assertFalse(result.get("isError", False))
                (content,) = result["content"]
                self.assertEqual(content["type"], "text")
                view = json.loads(content["text"])
                self.assertEqual(view.keys(), {"job", "tree", "kind", "state", "current", "wait_s", "run_s"})
                return view

        def disconnect(proc):
            proc.stdin.close()
            proc.stdin = None
            out, err = proc.communicate(timeout=5)
            self.assertEqual((proc.returncode, out, err), (0, "", ""))

        with (state / "heavy.lock").open("w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            proc = connect()
            listed = rpc(proc, "tools/list")["tools"]
            self.assertEqual({tool["name"] for tool in listed}, {"factory_submit", "factory_status", "factory_wait"})
            self.assertEqual(tool(proc, "factory_status")["state"], "missing")

            send(proc, '{"jsonrpc":"2.0","method":"tools/call","params":{"name":"factory_submit"}}')
            send(proc, '{"jsonrpc":"2.0","method":"unknown","params":{"private":"ignored"}}')
            self.assertEqual(tool(proc, "factory_status")["state"], "missing")
            send(proc, '{"jsonrpc":')
            malformed = receive(proc)
            self.assertIsNone(malformed["id"])
            self.assertEqual(malformed["error"]["code"], -32700)
            rpc(proc, "unknown", error=-32601)
            tool(proc, "factory_submit", {"cmd": private_log}, error=-32602)
            for invalid in (True, 1.0, -1, 61, "1", None):
                tool(proc, "factory_wait", {"seconds": invalid}, error=-32602)
            tool(proc, "factory_wait", {}, error=-32602)
            tool(proc, "factory_status", [], error=-32602)
            self.assertEqual(tool(proc, "factory_status")["state"], "missing")

            with (state / "schedule.lock").open("r+") as schedule:
                fcntl.flock(schedule, fcntl.LOCK_EX)
                tool(proc, "factory_submit", error=-32000)
            self.assertEqual(tool(proc, "factory_status")["state"], "missing")

            queued = tool(proc, "factory_submit")
            self.assertEqual((queued["state"], queued["current"]), ("queued", True))
            self.assertEqual(tool(proc, "factory_submit", {}), queued)
            start = time.monotonic()
            self.assertEqual(tool(proc, "factory_wait", {"seconds": 1}), queued)
            self.assertGreaterEqual(time.monotonic() - start, 1)
            self.assertFalse(marker.exists())
            disconnect(proc)

            proc = connect()
            self.assertEqual(tool(proc, "factory_status"), queued)
            self.assertEqual(tool(proc, "factory_submit"), queued)
            altered = args.copy()
            altered[altered.index("--cmd") + 1] = "python3 emit.py"
            conflicting = connect(altered)
            tool(conflicting, "factory_submit", error=-32000)
            tool(conflicting, "factory_status", error=-32000)
            disconnect(conflicting)

        passed = tool(proc, "factory_wait", {"seconds": 5})
        self.assertEqual((passed["tree"], passed["state"], passed["current"]), (tree, "passed", True))
        self.assertEqual(tool(proc, "factory_submit"), passed)
        self.assertEqual(marker.read_text(), "ran\n")
        (receipt,) = list(repo.path(".runs/F-9/receipts").glob("*.json"))
        evidence = json.loads(receipt.read_text())
        self.assertEqual((evidence["tree"], evidence["verdict"], evidence["command"]), (tree, "PASS", cmd))

        repo.write("new.txt", "new tree")
        repo.commit("change the fixture tree")
        self.assertEqual(tool(proc, "factory_status"), {**passed, "current": False})
        tool(proc, "factory_submit", error=-32000)
        fresh = args.copy()
        fresh[fresh.index("--job") + 1] = "unstarted"
        stale = connect(fresh)
        tool(stale, "factory_submit", error=-32000)
        self.assertEqual(tool(stale, "factory_wait", {"seconds": 0})["state"], "missing")
        self.assertEqual(marker.read_text(), "ran\n")
        disconnect(stale)
        disconnect(proc)


if __name__ == "__main__":
    unittest.main()
