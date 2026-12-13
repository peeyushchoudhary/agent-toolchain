#!/usr/bin/env python3
"""Audit linked worktrees offline and preview or retire one verified idle worktree."""
from __future__ import annotations

import argparse
import json
import os
import re
import stat
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

if __name__ == "__main__":
    sys.dont_write_bytecode = True
from goal import append_record, contains, git_try, now, worktree_record  # noqa: E402
from usage import when  # noqa: E402

OID = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
GOAL = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]*")
COUNTS = ("live", "missing", "recorded", "unrecorded", "dirty", "ignored", "locked", "nested")


class Retained(Exception):
    pass


def git(root, *args):
    result = git_try(root, *args)
    result.check_returncode()
    return result.stdout


def git_path(root, *args):
    return Path(os.fsdecode(git(root, "rev-parse", *args).removesuffix(b"\n"))).resolve()


def file_type(path):
    try:
        return stat.S_IFMT(path.lstat().st_mode)
    except FileNotFoundError:
        return None


def worktrees(root):
    # Keep the registered spelling so a symlink cannot become authority to remove its destination.
    listed = []
    for record in git(root, "worktree", "list", "--porcelain", "-z", "--expire", "now").split(b"\0\0"):
        if not record:
            continue
        keys = dict(line.partition(" ")[::2] for line in os.fsdecode(record).split("\0"))
        path = Path(keys["worktree"])
        if not path.is_absolute() or any(w["path"] == path for w in listed):
            raise ValueError("ambiguous worktree list")
        branch = keys.get("branch")
        if branch is not None and not branch.startswith("refs/heads/"):
            raise ValueError("invalid worktree branch")
        listed.append({"path": path, "head": keys.get("HEAD"),
                       "branch": branch.removeprefix("refs/heads/") if branch else None,
                       "locked": "locked" in keys, "prunable": "prunable" in keys})
    if not listed:
        raise ValueError("empty worktree list")
    return listed


def outstanding(path):
    """Read the existing own/remove ledger without dropping ambiguous or unreadable rows."""
    for folder in (path.parent.parent, path.parent):
        kind = file_type(folder)
        if kind is None:
            return {}
        if kind != stat.S_IFDIR:
            raise Retained("unsafe ownership ledger")
    kind = file_type(path)
    if kind is None:
        return {}
    if kind != stat.S_IFREG:
        raise Retained("unsafe ownership ledger")

    def unique(pairs):
        row = dict(pairs)
        if len(row) != len(pairs):
            raise ValueError("duplicate ownership field")
        return row

    entries = {}
    body = path.read_text(encoding="utf-8")
    if body and not body.endswith("\n"):
        raise ValueError("incomplete ownership ledger")
    for line in body.split("\n"):
        if not line:
            continue
        row = json.loads(line, object_pairs_hook=unique)
        if not isinstance(row, dict) or not isinstance(row.get("path"), str) or not Path(row["path"]).is_absolute():
            raise ValueError("invalid ownership path")
        recorded = Path(row["path"])
        if set(row) == {"path", "head", "branch", "at"} and (owned_at := when(row["at"])):
            if not isinstance(row["head"], str) or not OID.fullmatch(row["head"]) or (
                    row["branch"] is not None and not isinstance(row["branch"], str)):
                raise ValueError("invalid ownership identity")
            entries.setdefault(recorded, []).append((row["head"], row["branch"], owned_at))
        elif ("removed" in row and set(row) <= {"path", "removed", "branch_removed", "reason", "reconciliation"}
              and all(isinstance(value, str) for value in row.values())):
            # Older clients combined worktree and branch removal, sometimes with an audit note.
            # These records can only drop a claim, even if a directory still exists at this path.
            entries.pop(recorded, None)
        elif set(row) != {"path", "branch_removed"} or not isinstance(row["branch_removed"], str):
            raise ValueError("invalid ownership record")
    return entries


def filter_overrides(root):
    # Inventory and retirement run offline, including in repositories with external clean filters.
    result = git_try(root, "config", "--null", "--name-only", "--get-regexp", r"^filter\..*\.(clean|process)$")
    if result.returncode != 1:
        result.check_returncode()
    overrides = []
    for key in os.fsdecode(result.stdout).split("\0"):
        if key:
            overrides += ["-c", f"{key}=", "-c", f"{key.rsplit('.', 1)[0]}.required=false"]
    return overrides


def status(root, overrides, untracked):
    # Summarize the superproject in audit. Retirement refuses gitlinks before checking files.
    submodules = "dirty" if untracked == "normal" else "none"
    return {line[:2] for line in git(root, *overrides, "status", "--porcelain=v1", "-z", "--no-renames",
                                    f"--untracked-files={untracked}", "--ignored=traditional",
                                    f"--ignore-submodules={submodules}").split(b"\0") if line}


def audit_root(root, row):
    common = git_path(root, "--path-format=absolute", "--git-common-dir")
    linked = worktrees(root)[1:]
    ledger = worktree_record(SimpleNamespace(root=root, goal="unused"))
    runs = ledger.parent.parent
    kind = file_type(runs)
    if kind is not None and kind != stat.S_IFDIR:
        raise Retained("unsafe ownership ledger")
    recorded = set()
    if kind is not None:
        for folder in runs.iterdir():
            if GOAL.fullmatch(folder.name) and file_type(folder) == stat.S_IFDIR:
                recorded.update(outstanding(folder / ledger.name))
    for w in linked:
        path = w["path"]
        row["locked"] += w["locked"]
        row["nested"] += any(other["path"] in path.parents for other in linked)
        row["recorded" if path in recorded else "unrecorded"] += 1
        if w["prunable"] or file_type(path) is None:
            row["missing"] += 1
            continue
        if (file_type(path) != stat.S_IFDIR or git_path(path, "--show-toplevel") != path
                or git_path(path, "--path-format=absolute", "--git-common-dir") != common):
            raise ValueError("replaced worktree")
        marks = status(path, filter_overrides(path), "normal")
        row["live"] += 1
        row["ignored"] += b"!!" in marks
        row["dirty"] += bool(marks - {b"!!"})


def audit(roots):
    out = []
    exit_code = 0
    for slot, supplied in enumerate(roots, 1):
        row = dict.fromkeys(COUNTS, 0) | {"slot": slot, "state": "unavailable"}
        try:
            root = Path(supplied).resolve()
            if supplied and file_type(root) == stat.S_IFDIR:
                probe = git_try(root, "rev-parse", "--is-bare-repository")
                if probe.returncode:
                    # Git returns the same code for a plain directory and several broken states.
                    if not (probe.stderr.startswith(b"fatal: not a git repository") and
                            file_type(root / ".git") is None and file_type(root / "HEAD") is None):
                        probe.check_returncode()
                else:
                    top = git_path(root, "--absolute-git-dir" if probe.stdout == b"true\n" else "--show-toplevel")
                    if top == root:
                        audit_root(root, row)
                        row["state"] = "ok"
        except subprocess.CalledProcessError:
            row = dict.fromkeys(COUNTS, 0) | {"slot": slot, "state": "git_error"}
        except (OSError, ValueError, Retained, KeyError, RuntimeError):
            row = dict.fromkeys(COUNTS, 0) | {"slot": slot, "state": "error"}
        exit_code = max(exit_code, {"ok": 0, "unavailable": 1}.get(row["state"], 2))
        out.append(row)
    print(json.dumps(out))
    return exit_code


def admin_dir(common, path):
    """Find the one Git registration that points back to the requested checkout."""
    registrations = common / "worktrees"
    if file_type(registrations) != stat.S_IFDIR:
        raise Retained("missing or unsafe worktree administration")
    matches = []
    for admin in registrations.iterdir():
        pointer = admin / "gitdir"
        if file_type(admin) == stat.S_IFDIR and file_type(pointer) == stat.S_IFREG:
            dest = Path(os.fsdecode(pointer.read_bytes().removesuffix(b"\n")))
            if (admin / dest).resolve() == path / ".git":
                matches.append(admin)
    if len(matches) != 1:
        raise Retained("ambiguous worktree registration")
    return matches[0]


def tree_entries(root, head):
    entries = {}
    for line in git(root, "ls-tree", "--full-tree", "-r", "-z", head).split(b"\0")[:-1]:
        meta, name = line.split(b"\t", 1)
        mode, _kind, oid = meta.split()
        entries[name] = (mode, oid)
    return entries


def staged_changes(root, admin, head):
    """Compare actual stage-zero index entries to the worktree HEAD, including modes and removals."""
    if file_type(admin / "index") != stat.S_IFREG:
        raise Retained("missing or unsafe administrative index")
    index_git = ("--git-dir", str(admin))
    index = {}
    for line in git(root, *index_git, "ls-files", "--stage", "-v", "-z").split(b"\0")[:-1]:
        meta, name = line.split(b"\t", 1)
        flag, mode, oid, stage = meta.split()
        if flag != b"H" or stage != b"0" or name in index:
            raise Retained("hidden index flags or conflicts")
        index[name] = (mode, oid)
    diff = (*index_git, "diff-index", "--cached", "--name-only", "-z", "--no-renames",
            "--no-ext-diff", "--no-textconv", "--ignore-submodules=none")
    if git(root, *diff, "--ita-visible-in-index", head) != git(root, *diff, "--ita-invisible-in-index", head):
        raise Retained("intent-to-add index entries")
    original = tree_entries(root, head)
    if any(mode == b"160000" for entries in (index, original) for mode, _oid in entries.values()):
        raise Retained("submodules")
    return {name: index.get(name) for name in original.keys() | index.keys()
            if original.get(name) != index.get(name)}


def retire(args, cwd):
    if not GOAL.fullmatch(args.goal) or not OID.fullmatch(args.head) or args.apply != args.idle or not args.path:
        raise ValueError("use a goal, a full HEAD and both --apply and --idle for removal")
    root = git_path(cwd, "--show-toplevel")
    common = git_path(root, "--path-format=absolute", "--git-common-dir")
    head = git(root, "rev-parse", "--verify", "HEAD^{commit}").strip().decode("ascii")
    path = Path(os.path.abspath(args.path))
    kind = file_type(path)
    if kind not in (None, stat.S_IFDIR) or Path(args.path).resolve() != path:
        raise Retained("symlink or replaced checkout")
    main, *linked = worktrees(root)
    if path == main["path"].resolve() or contains(path, cwd):
        raise Retained("main or current checkout")
    matches = [w for w in linked if w["path"].resolve() == path]
    if len(matches) != 1 or matches[0]["path"] != path:
        raise Retained("missing or ambiguous worktree registration")
    target = matches[0]
    # Builders under the main checkout are ordinary. Keep both sides of linked-to-linked nesting.
    if any(w["path"] in path.parents or w["path"].resolve() in path.parents for w in linked):
        raise Retained("nested inside another linked worktree")
    nested = any(path in w["path"].parents or path in w["path"].resolve().parents for w in (main, *linked))
    if contains(path, common) or target["locked"] or nested:
        raise Retained("locked or holds a nested worktree")
    ledger = worktree_record(SimpleNamespace(root=root, goal=args.goal))
    owned = outstanding(ledger).get(path, [])
    if target["head"] != args.head or len(owned) != 1 or owned[0][:2] != (args.head, target["branch"]):
        raise Retained("no unique matching ownership record")
    ancestry = git_try(root, "merge-base", "--is-ancestor", args.head, head)
    if ancestry.returncode == 1:
        raise Retained("worktree HEAD is outside integrating HEAD")
    ancestry.check_returncode()

    admin = admin_dir(common, path)
    if file_type(admin / "modules") is not None:
        raise Retained("submodule administration")
    if any(file_type(admin / name) is not None for name in (
            "MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-apply", "rebase-merge", "sequencer")):
        raise Retained("unfinished Git operation")
    # The ledger's own timestamp has second precision. Its last write can give a tighter bound.
    born = getattr(admin.stat(), "st_birthtime", None)
    if born is not None and born > min(owned[0][2].timestamp() + 1, ledger.stat().st_mtime):
        raise Retained("worktree registration was created after ownership was recorded")
    index_git = ("--git-dir", str(admin))
    admin_common = git(root, *index_git, "rev-parse", "--path-format=absolute", "--git-common-dir")
    actual_head = git(root, *index_git, "rev-parse", "--verify", "HEAD^{commit}").strip().decode("ascii")
    if Path(os.fsdecode(admin_common.removesuffix(b"\n"))).resolve() != common or actual_head != args.head:
        raise Retained("replaced worktree registration")
    missing = kind is None
    if missing:
        if not target["prunable"]:
            raise Retained("missing checkout with a registration Git has not marked prunable")
    elif (target["prunable"] or file_type(path / ".git") != stat.S_IFREG
          or git_path(path, "--absolute-git-dir") != admin or git_path(path, "--show-toplevel") != path):
        raise Retained("replaced checkout")
    changed = staged_changes(root, admin, args.head)
    if missing and changed:
        raise Retained("missing checkout with staged changes")
    overrides = []
    if not missing:
        overrides = filter_overrides(path)
        marks = status(path, overrides, "all")
        if any(mark[1:] != b" " for mark in marks) or bool(marks) != bool(changed):
            raise Retained("unstaged, untracked, ignored or conflicted files")
        if changed:
            if head == args.head:
                raise Retained("staged changes differ from integrating HEAD")
            integrated = tree_entries(root, head)
            if any(entry != integrated.get(name) for name, entry in changed.items()):
                raise Retained("staged changes differ from integrating HEAD")
    if args.apply:
        git(root, *overrides, "worktree", "remove", *(["--force"] if missing or changed else []), "--", str(path))
        try:
            append_record(ledger, {"path": str(path), "removed": now()})
        except OSError:
            print("workspaces.py: removed checkout but could not record removal", file=sys.stderr)
            return 2
    print("retire: removed" if args.apply else "retire: eligible (preview)")
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    inventory = commands.add_parser("audit")
    inventory.add_argument("roots", nargs="+", metavar="ROOT")
    removal = commands.add_parser("retire")
    removal.add_argument("--goal", required=True)
    removal.add_argument("--head", required=True)
    removal.add_argument("--apply", action="store_true")
    removal.add_argument("--idle", action="store_true", help="attest no session, job or child uses PATH")
    removal.add_argument("path", metavar="PATH")
    args = parser.parse_args(argv)

    saved = dict(os.environ)
    # The ownership helpers also invoke Git, so scope the read settings to the whole command.
    clean = {k: v for k, v in saved.items() if not k.startswith("GIT_")}
    clean.update(LC_ALL="C", GIT_ALLOW_PROTOCOL="", GIT_NO_LAZY_FETCH="1", GIT_NO_REPLACE_OBJECTS="1",
                 GIT_OPTIONAL_LOCKS="0", GIT_CONFIG_COUNT="4", GIT_CONFIG_KEY_0="core.fsmonitor",
                 GIT_CONFIG_VALUE_0="false", GIT_CONFIG_KEY_1="core.untrackedCache", GIT_CONFIG_VALUE_1="false",
                 GIT_CONFIG_KEY_2="core.fileMode", GIT_CONFIG_VALUE_2="true",
                 GIT_CONFIG_KEY_3="core.ignoreStat", GIT_CONFIG_VALUE_3="false")
    os.environ.clear()
    os.environ.update(clean)
    try:
        return audit(args.roots) if args.command == "audit" else retire(args, Path.cwd())
    except Retained as exc:
        print(f"retire: retained ({exc})")
        return 1
    except (subprocess.CalledProcessError, OSError, ValueError, KeyError, RuntimeError):
        print("workspaces.py: invalid arguments or unreadable workspace state", file=sys.stderr)
        return 2
    finally:
        os.environ.clear()
        os.environ.update(saved)


if __name__ == "__main__":
    sys.exit(main())
