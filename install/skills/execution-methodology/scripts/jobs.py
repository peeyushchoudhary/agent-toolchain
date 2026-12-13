#!/usr/bin/env python3
"""Queue a bound heavy gate and retrieve its result from private local state."""
from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import json
import math
import os
import re
import stat
import sys
import tempfile
import time
from pathlib import Path

import gate

IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
TREE = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
DIGEST = re.compile(r"[0-9a-f]{64}")
IDENTITY = ("project", "checkout", "goal", "session", "job")
BINDING = ("tree", "kind", "command_hash", "priority", "work")
HISTORY = ("tree", "kind", "state", "queued_at", "wait_s", "run_s", "command_hash", "work")
KINDS = ("check", "full_gate", "e2e")
PRIORITIES = ("release", "normal", "sample")
PENDING = ("queued", "running")
STATES = (*PENDING, "passed", "failed", "stale", "interrupted")
POLL_S = 0.1


class JobError(RuntimeError):
    pass


def identifier(value):
    if not IDENTIFIER.fullmatch(value):
        raise argparse.ArgumentTypeError("expected 1–64 letters, digits, underscores or hyphens, starting alphanumeric")
    return value


def wait_seconds(value):
    seconds = float(value)
    if not 0 <= seconds <= 60:
        raise argparse.ArgumentTypeError("expected seconds from 0 to 60")
    return seconds


def encode(value):
    return json.dumps(value, separators=(",", ":"), allow_nan=False)


def job_key(row):
    return gate.cmd_hash(encode([row[key] for key in IDENTITY]))


def private_state(state, root, common):
    path = Path(state)
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise JobError("state must be an absolute directory without symlinks or traversal")
    uid = os.getuid()
    info = path.stat()
    if not stat.S_ISDIR(info.st_mode) or stat.S_IMODE(info.st_mode) != 0o700 or info.st_uid != uid:
        raise JobError("state must be a user-owned mode 0700 directory")
    for parent in (path, *path.parents):
        if os.path.lexists(parent / ".git"):
            raise JobError("state must be outside checkouts and Git metadata")
        info = parent.stat()
        if info.st_uid not in (0, uid) or (info.st_mode & 0o022 and not info.st_mode & stat.S_ISVTX):
            raise JobError("state parents must be trusted")
    if (path.is_relative_to(root) or path.is_relative_to(common)
            or gate.git(path, "rev-parse", "--git-dir", check=False)):
        raise JobError("state must be outside checkouts and Git metadata")
    return path


def open_private(path, flags):
    """Open a stable regular file without following links or blocking on special files."""
    fd = os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_nlink != 1 or info.st_mode & 0o022):
            raise JobError("unsafe state file")
        return fd
    except BaseException:
        os.close(fd)
        raise


@contextlib.contextmanager
def lock(path, *, blocking=False, create=True):
    fd = open_private(path, os.O_RDWR | (os.O_CREAT if create else 0))
    try:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | (0 if blocking else fcntl.LOCK_NB))
        except BlockingIOError:
            yield False
        else:
            yield True
    finally:
        os.close(fd)


def unique_row(pairs):
    row = dict(pairs)
    if len(row) != len(pairs):
        raise JobError("malformed job ledger")
    return row


def valid_row(row):
    fields = {*IDENTITY, *BINDING, *HISTORY, "admitted", "acknowledged"}
    if not isinstance(row, dict) or row.keys() != fields:
        return False
    hashes = [row[key] for key in (*IDENTITY, "command_hash")]
    if row["work"] is not None:
        hashes.append(row["work"])
    if not all(isinstance(value, str) and DIGEST.fullmatch(value) for value in hashes):
        return False
    if not isinstance(row["tree"], str) or not TREE.fullmatch(row["tree"]):
        return False
    if row["kind"] not in KINDS or row["priority"] not in PRIORITIES or row["state"] not in STATES:
        return False
    for key in ("queued_at", "wait_s", "run_s"):
        value = row[key]
        if value is None and key != "queued_at":
            continue
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            return False
    admitted = row["admitted"]
    if (admitted is None) != (row["wait_s"] is None):
        return False
    if admitted is not None and (type(admitted) is not int or admitted < 1):
        return False
    state = row["state"]
    if (state == "queued" and admitted is not None
            or state not in ("queued", "interrupted") and admitted is None
            or (state in ("passed", "failed", "stale")) != (row["run_s"] is not None)):
        return False
    return type(row["acknowledged"]) is bool and (
        not row["acknowledged"] or state == "interrupted" and admitted is not None)


class Queue:
    def __init__(self, state):
        self.root = gate.repo_root().resolve()
        common = Path(gate.git(self.root, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()
        self.project = hashlib.sha256(os.fsencode(common)).hexdigest()
        self.checkout = hashlib.sha256(os.fsencode(self.root)).hexdigest()
        self.path = private_state(state, self.root, common)
        self.ledger = self.path / "jobs.json"

    def lease(self, key, *, create=False):
        return lock(self.path / (key + ".lease"), create=create)

    def save(self, rows):
        # As in gate.write_receipt, a killed writer leaves the last complete record in place.
        with tempfile.NamedTemporaryFile(mode="w", prefix=".jobs-", dir=self.path, delete=False) as stream:
            tmp = Path(stream.name)
            try:
                stream.write(encode(list(rows.values())) + "\n")
                stream.close()
                os.replace(tmp, self.ledger)
            finally:
                tmp.unlink(missing_ok=True)

    @contextlib.contextmanager
    def update(self, *, allow_snapshot=False):
        with lock(self.path / "schedule.lock", blocking=not allow_snapshot) as acquired:
            try:
                fd = open_private(self.ledger, os.O_RDONLY)
            except FileNotFoundError:
                raw = []
            else:
                with os.fdopen(fd) as stream:
                    raw = json.load(stream, object_pairs_hook=unique_row)
            if not isinstance(raw, list) or not all(valid_row(row) for row in raw):
                raise JobError("malformed job ledger")
            rows = {job_key(row): row for row in raw}
            admissions = [row["admitted"] for row in raw if row["admitted"] is not None]
            if len(raw) != len(rows) or len(admissions) != len(set(admissions)):
                raise JobError("malformed job ledger")
            if not acquired:
                # Status can read the last atomic snapshot. Only the lock holder may reap dead workers.
                yield rows
                return
            changed = False
            for key, row in rows.items():
                if row["state"] in PENDING:
                    with self.lease(key) as abandoned:
                        if abandoned:
                            row["state"] = "interrupted"
                            changed = True
            if changed:
                self.save(rows)
            yield rows

    def identity(self, args):
        return {"project": self.project, "checkout": self.checkout, "goal": gate.cmd_hash(args.goal),
                "session": gate.cmd_hash(args.session), "job": gate.cmd_hash(args.job)}


def selected(rows):
    last = {}
    for row in rows.values():
        if row["admitted"] is not None:
            project = row["project"]
            last[project] = max(last.get(project, 0), row["admitted"])
            if row["state"] == "running" or row["state"] == "interrupted" and not row["acknowledged"]:
                return None
    # Dict insertion order is enqueue order, and min keeps the first of equal keys.
    return min((key for key, row in rows.items() if row["state"] == "queued"), default=None,
               key=lambda key: (PRIORITIES.index(rows[key]["priority"]), last.get(rows[key]["project"], 0)))


def current_tree(root, tree):
    head = gate.git(root, "rev-parse", "-q", "--verify", "HEAD^{tree}", check=False)
    if tree != head:
        return False
    status = gate.git(root, "-c", "core.fsmonitor=false", "status", "--porcelain", "-z",
                      "--untracked-files=all", "--ignore-submodules=none")
    # Gate evidence is private scratch. Tracked changes under .runs still count as edits.
    return all(entry.startswith("?? .runs/") for entry in status.split("\0") if entry)


def tracked_files(root, tree):
    """Return tracked identities for the requested clean tree, or None if verification fails."""
    try:
        if not current_tree(root, tree):
            return None
        entries = gate.git(root, "ls-files", "-v", "-z")
        identities = {}
        for entry in filter(None, entries.split("\0")):
            # Skip-worktree and assume-unchanged entries can hide changes from status.
            if not entry.startswith("H "):
                return None
            path = entry[2:]
            info = (root / path).lstat()
            identities[path] = (info.st_dev, info.st_ino, info.st_size, info.st_mode, info.st_ctime_ns)
        return identities
    except (OSError, RuntimeError):
        return None


def result(queue, job, row, *, local=True):
    fields = ("tree", "kind", "state", "wait_s", "run_s")
    view = {field: row[field] if row else None for field in fields}
    view["state"] = row["state"] if row else "missing"
    current = bool(local and row and row["state"] != "stale"
                   and tracked_files(queue.root, row["tree"]) is not None)
    return {"job": job, **view, "current": current}


def run_result(queue, job, row):
    view = result(queue, job, row)
    print(encode(view))
    if view["state"] == "passed" and view["current"]:
        return 0
    return 1 if view["state"] == "failed" else 2


def run_gate(queue, args, row):
    def bound_files():
        # Resolve Git's current checkout and common directory even when the tree still matches.
        try:
            current = Queue(queue.path)
        except (OSError, RuntimeError):
            return None
        if current.project != row["project"] or current.checkout != row["checkout"]:
            return None
        return tracked_files(current.root, row["tree"])

    before = bound_files()
    if before is None:
        return "stale"
    intact = None

    def integrity():
        nonlocal intact
        intact = bound_files() == before
        return intact

    if args.kind == "check":
        argv = ["check"]
    else:
        argv = ["receipt", "--name", args.kind]
    with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
        code = gate.main([*argv, "--goal", args.goal, f"--cmd={args.cmd}"], integrity=integrity)
    if code == 2:
        return "interrupted"
    if not (integrity() if intact is None else intact):
        return "stale"
    return "passed" if code == 0 else "failed"


def run_job(queue, args):
    if not TREE.fullmatch(args.tree) or not args.cmd.strip() or args.cmd.startswith("module:"):
        raise JobError("run needs a full tree ID and a valid gate command")
    request = {**queue.identity(args), "tree": args.tree, "kind": args.kind, "priority": args.priority,
               "command_hash": gate.cmd_hash(args.cmd), "work": gate.cmd_hash(args.work) if args.work else None}
    key = job_key(request)
    with contextlib.ExitStack() as worker:
        with queue.update() as rows:
            existing = rows.get(key)
            if existing:
                if any(existing[field] != request[field] for field in BINDING):
                    raise JobError("conflicting invocation for this job")
            else:
                if not worker.enter_context(queue.lease(key, create=True)):
                    raise JobError("job lease is already held")
                enqueued = time.monotonic()
                rows[key] = {**request, "state": "queued", "queued_at": time.time(), "admitted": None,
                             "wait_s": None, "run_s": None, "acknowledged": False}
                queue.save(rows)

        if existing:
            while existing["state"] in PENDING:
                time.sleep(POLL_S)
                with queue.update() as rows:
                    existing = rows[key]
            return run_result(queue, args.job, existing)

        while True:
            with contextlib.ExitStack() as slot:
                with queue.update() as rows:
                    granted = (selected(rows) == key
                               and slot.enter_context(lock(queue.path / "heavy.lock")))
                    if granted:
                        started = time.monotonic()
                        row = rows[key]
                        order = max((job["admitted"] or 0 for job in rows.values()), default=0) + 1
                        row.update(state="running", admitted=order, wait_s=round(started - enqueued, 3))
                        queue.save(rows)
                if granted:
                    verdict = run_gate(queue, args, row)
                    finished = time.monotonic()
                    with queue.update() as rows:
                        row = rows[key]
                        row.update(state=verdict, run_s=None if verdict == "interrupted"
                                   else round(finished - started, 3))
                        queue.save(rows)
                    break
            time.sleep(POLL_S)
    return run_result(queue, args.job, row)


def status(queue, args):
    key = job_key(queue.identity(args))
    deadline = time.monotonic() + args.wait
    while True:
        with queue.update(allow_snapshot=True) as rows:
            row = rows.get(key)
        left = deadline - time.monotonic()
        if row and row["state"] not in PENDING or left <= 0:
            print(encode(result(queue, args.job, row)))
            return 0
        time.sleep(min(POLL_S, left))


def acknowledge(queue, args):
    identity = queue.identity(args)
    with queue.update() as rows:
        matches = [row for row in rows.values()
                   if row["state"] == "interrupted" and row["admitted"] is not None
                   and not row["acknowledged"]
                   and all(row[key] == identity[key] for key in IDENTITY if key != "checkout")]
        if len(matches) != 1:
            raise JobError("acknowledge needs one unacknowledged interrupted running job in this repository")
        row = matches[0]
        # A handled gate error can record interruption just before its worker drops the lease.
        with queue.lease(job_key(row)) as released:
            if not released:
                raise JobError("the interrupted worker still holds its lease")
            row["acknowledged"] = True
            queue.save(rows)
    print(encode(result(queue, args.job, row, local=row["checkout"] == queue.checkout)))
    return 0


def project_records(state, goal):
    """Return private, path-free job history for this repository's goal across its worktrees."""
    identifier(goal)
    queue = Queue(state)
    goal_hash = gate.cmd_hash(goal)
    with queue.update() as rows:
        return [{key: row[key] for key in HISTORY} for row in rows.values()
                if row["project"] == queue.project and row["goal"] == goal_hash]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="action", required=True)
    for action in ("run", "status", "acknowledge"):
        parser = sub.add_parser(action)
        parser.add_argument("--state", required=True)
        for flag in ("goal", "session", "job"):
            parser.add_argument("--" + flag, type=identifier, required=True)
        if action == "run":
            parser.add_argument("--tree", required=True)
            parser.add_argument("--kind", choices=KINDS, required=True)
            parser.add_argument("--cmd", required=True)
            parser.add_argument("--priority", choices=PRIORITIES, default="normal")
            parser.add_argument("--work", type=identifier)
        elif action == "status":
            parser.add_argument("--wait", type=wait_seconds, default=0)
    args = ap.parse_args(argv)
    try:
        queue = Queue(args.state)
        return {"run": run_job, "status": status, "acknowledge": acknowledge}[args.action](queue, args)
    except JobError as exc:
        print(f"jobs: {exc}", file=sys.stderr)
    except (OSError, RuntimeError, ValueError, OverflowError):
        print("jobs: unable to verify the checkout or private state", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
