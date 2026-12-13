#!/usr/bin/env python3
"""Serve one explicitly bound heavy gate over local MCP stdio."""
from __future__ import annotations

import argparse
import contextlib
import json
import os
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

import jobs

PROTOCOL = "2025-11-25"
HANDOFF_S = 2
STARTUP_FIELDS = ("state", "goal", "session", "job", "tree", "kind", "cmd", "priority", "work")
TOOLS = {
    "factory_submit": "Queue the bound check and return its state.",
    "factory_status": "Read the bound check's state.",
    "factory_wait": "Wait up to the specified seconds for the bound check.",
}


class RPCError(Exception):
    def __init__(self, code, message):
        self.code = code
        self.message = message


class BindingParser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, "session: invalid startup binding\n")


def timed_out(signum, frame):
    raise jobs.JobError("timed out waiting for local job state")


@contextlib.contextmanager
def until(deadline):
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        timed_out(None, None)
    # Queue.update uses a blocking flock. Bound even an unexpectedly held scheduling lock.
    signal.setitimer(signal.ITIMER_REAL, remaining)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)


class Session:
    def __init__(self, args):
        self.args = args
        queue = jobs.Queue(args.state)
        self.root = queue.root
        self.identity = queue.identity(args)
        self.state_id = self.state_identity(queue)
        self.key = jobs.job_key(self.identity)
        self.binding = {
            "tree": args.tree, "kind": args.kind, "priority": args.priority,
            "command_hash": jobs.gate.cmd_hash(args.cmd),
            "work": jobs.gate.cmd_hash(args.work) if args.work else None,
        }
        self.argv = [sys.executable, "-B", str(Path(jobs.__file__).resolve()), "run"]
        self.argv.extend(f"--{field}={getattr(args, field)}" for field in STARTUP_FIELDS
                         if getattr(args, field) is not None)
        self.initializing = False
        self.initialized = False

    @staticmethod
    def state_identity(queue):
        info = queue.path.stat()
        return info.st_dev, info.st_ino

    def queue(self):
        queue = jobs.Queue(self.args.state)
        if queue.identity(self.args) != self.identity or self.state_identity(queue) != self.state_id:
            raise jobs.JobError("the startup checkout or state binding changed")
        return queue

    def row(self, queue):
        with queue.update() as rows:
            row = rows.get(self.key)
        if row and any(row[field] != expected for field, expected in self.binding.items()):
            raise jobs.JobError("conflicting invocation for this job")
        return row

    def submit(self):
        deadline = time.monotonic() + HANDOFF_S
        with contextlib.ExitStack() as handoff:
            with until(deadline):
                queue = self.queue()
                # Serialize the launch decision across stdio connections until the queue owns it.
                handoff.enter_context(jobs.lock(queue.path / (self.key + ".submit"), blocking=True))
                row = self.row(queue)
                if jobs.tracked_files(queue.root, self.args.tree) is None:
                    raise jobs.JobError("the bound tree is no longer clean and current")
                if row:
                    return jobs.result(queue, self.args.job, row)

            worker = subprocess.Popen(self.argv, cwd=self.root, start_new_session=True,
                                      stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                      stderr=subprocess.DEVNULL, close_fds=True)
            try:
                with until(deadline):
                    row = self.row(queue)
                    while row is None:
                        if worker.poll() is not None:
                            row = self.row(queue)
                            if row is None:
                                raise jobs.JobError("the bound worker did not enter the queue")
                            break
                        time.sleep(jobs.POLL_S)
                        row = self.row(queue)
            except BaseException:
                # An unconfirmed launch must not linger and enqueue after the caller got an error.
                if worker.returncode is None:
                    with contextlib.suppress(ProcessLookupError):
                        os.killpg(worker.pid, signal.SIGKILL)
                    worker.wait(timeout=HANDOFF_S)
                raise

        # Reap while stdio is idle. EOF can exit without waiting for accepted work.
        threading.Thread(target=worker.wait, daemon=True).start()
        with until(deadline):
            return jobs.result(queue, self.args.job, row)

    def wait(self, seconds):
        deadline = time.monotonic() + seconds
        with until(deadline + HANDOFF_S):
            queue = self.queue()
            while True:
                row = self.row(queue)
                left = deadline - time.monotonic()
                if (row and row["state"] not in jobs.PENDING) or left <= 0:
                    return jobs.result(queue, self.args.job, row)
                time.sleep(min(jobs.POLL_S, left))

    def dispatch(self, method, params):
        if method == "initialize":
            client = params.get("clientInfo")
            if (self.initializing or not isinstance(params.get("protocolVersion"), str)
                    or not isinstance(params.get("capabilities"), dict) or not isinstance(client, dict)
                    or not all(isinstance(client.get(field), str) for field in ("name", "version"))):
                raise RPCError(-32602, "Invalid initialize parameters")
            self.initializing = True
            return {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}},
                    "serverInfo": {"name": "agentic-factory", "version": "1"}}
        if method not in ("ping", "tools/list", "tools/call"):
            raise RPCError(-32601, "Method not found")
        if method == "ping":
            require_fields(params, ())
            return {}
        if not self.initialized:
            raise RPCError(-32000, "Session is not initialized")
        if method == "tools/list":
            require_fields(params, ())
            return {"tools": [describe_tool(name, description) for name, description in TOOLS.items()]}

        require_fields(params, ("name", "arguments"))
        name = params.get("name")
        arguments = params.get("arguments", {})
        if not isinstance(name, str) or name not in TOOLS or not isinstance(arguments, dict):
            raise RPCError(-32602, "Invalid tool or arguments")
        if name == "factory_wait":
            seconds = arguments.get("seconds")
            if arguments.keys() != {"seconds"} or type(seconds) is not int or not 0 <= seconds <= 60:
                raise RPCError(-32602, "Expected integer seconds from 0 to 60")
        elif arguments:
            raise RPCError(-32602, "This tool takes no arguments")
        else:
            seconds = 0
        try:
            view = self.submit() if name == "factory_submit" else self.wait(seconds)
        except jobs.JobError as exc:
            raise RPCError(-32000, str(exc)) from None
        except (OSError, RuntimeError, ValueError, OverflowError, subprocess.SubprocessError):
            raise RPCError(-32000, "Unable to verify the checkout or private state") from None
        return {"content": [{"type": "text", "text": jobs.encode(view)}]}


def require_fields(params, allowed):
    if params.keys() - {*allowed, "_meta"}:
        raise RPCError(-32602, "Invalid parameters")


def describe_tool(name, description):
    schema = {"type": "object", "properties": {}, "additionalProperties": False}
    if name == "factory_wait":
        schema["properties"]["seconds"] = {"type": "integer", "minimum": 0, "maximum": 60}
        schema["required"] = ["seconds"]
    return {"name": name, "description": description, "inputSchema": schema}


def unique_object(pairs):
    fields = {}
    for key, value in pairs:
        if key in fields:
            raise ValueError("duplicate JSON field")
        fields[key] = value
    return fields


def invalid_constant(value):
    raise ValueError("non-JSON constant")


def respond(session, line):
    reply = {"jsonrpc": "2.0", "id": None}
    try:
        try:
            if not line.endswith(b"\n"):
                raise ValueError("incomplete frame")
            request = json.loads(line.decode("utf-8"), object_pairs_hook=unique_object,
                                 parse_constant=invalid_constant)
        except (ValueError, RecursionError):
            raise RPCError(-32700, "Parse error") from None
        if (not isinstance(request, dict) or request.get("jsonrpc") != "2.0"
                or not isinstance(request.get("method"), str) or not request["method"]
                or request.keys() - {"jsonrpc", "id", "method", "params"}):
            raise RPCError(-32600, "Invalid request")
        method = request["method"]
        params = request.get("params", {})
        if "id" not in request:
            if (method == "notifications/initialized" and session.initializing
                    and isinstance(params, dict) and not params.keys() - {"_meta"}
                    and isinstance(params.get("_meta", {}), dict)):
                session.initialized = True
            return
        if type(request["id"]) not in (str, int):
            raise RPCError(-32600, "Invalid request ID")
        reply["id"] = request["id"]
        if not isinstance(params, dict) or not isinstance(params.get("_meta", {}), dict):
            raise RPCError(-32602, "Invalid parameters")
        reply["result"] = session.dispatch(method, params)
    except RPCError as exc:
        reply["error"] = {"code": exc.code, "message": exc.message}
    print(jobs.encode(reply), flush=True)


def main(argv=None):
    parser = BindingParser(description=__doc__)
    parser.add_argument("--state", required=True)
    for flag in ("goal", "session", "job"):
        parser.add_argument("--" + flag, type=jobs.identifier, required=True)
    parser.add_argument("--tree", required=True)
    parser.add_argument("--kind", choices=jobs.KINDS, required=True)
    parser.add_argument("--cmd", required=True)
    parser.add_argument("--priority", choices=jobs.PRIORITIES, default="normal")
    parser.add_argument("--work", type=jobs.identifier)
    args = parser.parse_args(argv)
    if not jobs.TREE.fullmatch(args.tree) or not args.cmd.strip() or args.cmd.startswith("module:"):
        parser.error("invalid tree or command")
    signal.signal(signal.SIGALRM, timed_out)
    try:
        with until(time.monotonic() + HANDOFF_S):
            session = Session(args)
    except (OSError, RuntimeError, ValueError, OverflowError):
        print("session: unable to verify the startup binding", file=sys.stderr)
        return 2
    for line in sys.stdin.buffer:
        respond(session, line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
