#!/usr/bin/env python3
"""Goal state computed from docs/goals/<id>/plan.md and git: lint, status, next, resume, packet, done, migration-proofs, cost, own, cleanup, review, portfolio, launch.

The plan is --plan, else docs/goals/<--goal>/plan.md, else the one plan whose last milestone is not
tagged goal/<id>/<Mn>. `cost` sums the harness transcripts' tokens; it records, never enforces.
`own` records a goal's linked worktree; `cleanup` removes recorded worktrees and branches origin/main holds.
`review` runs the other vendor's read-only reviewer with REVIEWERS' exact model and effort; its `fix` stage
reviews what changed since the merge review and keeps one verdict per content, which `done` row 8 needs.
Exit codes: 0 ok or done, 1 finding or not done, 2 usage or internal error.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from gate import cmd_hash, git, module_key, read_receipt, receipt_path  # noqa: E402
import modmap  # noqa: E402
import migrations  # noqa: E402
import usage  # noqa: E402
from usage import records, worktrees  # noqa: E402
from modmap import MapError, glob_re, matches, overlap  # noqa: E402

KEYS = ("goal", "title", "gate", "full_gate", "milestones", "touches", "protected")
TOUCHES = ("none", "data", "auth", "external", "interface", "ui")
SPEC_HEADINGS = ("Users and problem", "What changes for the user", "Acceptance criteria", "Non-goals", "Constraints")
TASK_RE = re.compile(r"^###\s+\[([ x!])\]\s+(T\d+)\s+[—–-]+\s*(.*)$")
FIELD_RE = re.compile(r"^(writes|tests-may-change|reads|gate|needs):\s*(.*)$")
TASK_FIELDS = ("writes", "tests-may-change", "reads", "gate", "needs")
BUDGET_S = 600
TEST_RE = re.compile(r"(^|/)(tests?|__tests__|spec)/|(^|/)src/test/|(^|/)test_[^/]*\.py$"
                     r"|_(test|spec)\.[^/.]+$|\.(test|spec)\.[^/]+$|Tests?\.(java|kt|cs|swift)$")
SKIP_RE = re.compile(r"\bunittest\.(skip\w*|expectedFailure)\b|@(skip|skipIf|skipUnless)\s*\(|@expectedFailure\b"
                     r"|\.skipTest\s*\(|\bpytest\.(skip|xfail)\s*\("
                     r"|\bpytest\.mark\.(skip|skipif|xfail)\b|\.only\s*\(|\b(it|describe|test)\.skip\s*\("
                     r"|\bx(it|describe)\(|@Disabled\b|@Ignore\b")
# A bare skip(...) call counts only in a file that imports skip from pytest or unittest: a word
# match everywhere would also flag earlier commits' strings, and an import is what makes it a skip.
SKIP_IMPORT_RE = re.compile(r"^\s*from\s+(pytest|unittest)\s+import\s+(\([^)]*|[^\n]*)\bskip\b", re.M)
BARE_SKIP_RE = re.compile(r"(?<![\w.])skip\s*\(")
# A JUnit method closes a finding under one of these annotations, bare or qualified by a JUnit package
# (org.junit. is JUnit 4, whose only one is Test); no other qualifier counts.
JUNIT_TEST_ANNOTATIONS = ("Test", "ParameterizedTest", "RepeatedTest", "TestFactory", "TestTemplate")
JUNIT_PACKAGES = ("org.junit.jupiter.api.", "org.junit.jupiter.params.", "org.junit.")
# The other vendor's reviewer, keyed by the chief's harness: (CLI, exact model ID, effort). roles.md
# states the same; `review` passes these to the CLI, and `done` accepts a review.md only from one.
REVIEWERS = {"claude": ("codex", "gpt-6.3-astra", "medium"), "codex": ("claude", "claude-opus-5-6", "high")}
REVIEW_STAGES = ("design", "plan", "merge", "fix")
OPEN_BLOCKING_RE = re.compile(r"^\s*- \[ \] BLOCKING\b", re.M)
RUNTIME_PIN = "docs/agents/execution/runtime.json"
MIGRATE_NOTICE = (f"this project still carries the v5.1 runtime pin ({RUNTIME_PIN}); "
                  "migrate it first, following docs/runbooks/migrate-v5.md")

class PlanError(Exception):
    pass

class SeveralPlans(PlanError):
    pass

def flow(text: str):
    """Parse a YAML-ish flow value: {k: v, ...}, [a, b], "quoted" or a bare scalar. ValueError when a
    bracket is left open or text follows the value, so `"true" && false` is not read as `true`."""
    def value(i):
        while text[i:i + 1].isspace():
            i += 1
        ch = text[i:i + 1]
        if ch and ch in "[{":
            close, out, i = "]" if ch == "[" else "}", [] if ch == "[" else {}, i + 1
            while True:
                while text[i:i + 1] in (" ", ","):
                    i += 1
                if text[i:i + 1] == "":
                    raise ValueError(f"unterminated {ch} in: {text}")
                if text[i:i + 1] == close:
                    return out, i + 1
                if text[i] in "]}":
                    raise ValueError(f"expected {close} in: {text}")
                if close == "]":
                    item, i = value(i)
                    out.append(item)
                else:
                    key, colon, _ = text[i:].partition(":")
                    if not colon:
                        raise ValueError(f"no ':' after {key.strip()!r} in: {text}")
                    item, i = value(i + len(key) + 1)
                    out[key.strip()] = item
        if ch and ch in "\"'":
            # "..." takes \" and \\ escapes; '...' takes '' for a quote. Anything else is literal.
            out, i = [], i + 1
            while i < len(text):
                c = text[i]
                if ch == '"' and c == "\\" and text[i + 1:i + 2] in ('"', "\\"):
                    out.append(text[i + 1])
                    i += 2
                elif c == ch and ch == "'" and text[i + 1:i + 2] == "'":
                    out.append("'")
                    i += 2
                elif c == ch:
                    return "".join(out), i + 1
                else:
                    out.append(c)
                    i += 1
            raise ValueError(f"unterminated quoted value: {text}")
        m = re.match(r"[^,\]}]*", text[i:])
        return m.group(0).strip(), i + m.end()
    out, end = value(0)
    if text[end:].strip():
        raise ValueError(f"text after the value: {text}")
    return out

def parse_plan(text: str) -> dict:
    """Frontmatter, sections, tasks (with writes, tests-may-change, reads, gate and needs), Decisions and Parked."""
    plan = {"meta": {}, "milestones": {}, "sections": {}, "tasks": {}, "errors": []}
    lines = (text or "").splitlines()
    if lines and lines[0].strip() == "---" and "---" in [l.strip() for l in lines[1:]]:
        end = 1 + [l.strip() for l in lines[1:]].index("---")
        key = None
        for n, line in enumerate(lines[1:end], 2):
            m = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
            try:
                if m:
                    key, val = m.group(1), m.group(2).strip()
                    plan["meta"][key] = flow(val) if val and val[0] in "[{\"'" else val if val else {}
                elif key == "milestones" and line.strip():
                    mid, _, val = line.strip().partition(":")
                    plan["meta"].setdefault(key, {})[mid.strip()] = {}  # stays empty if malformed
                    plan["meta"][key][mid.strip()] = flow(val.strip())
            except ValueError as exc:  # a malformed key stays unset; lint names the line
                plan["errors"].append(f"line {n}: {exc}")
        lines = lines[end + 1:]
    for mid, spec in (plan["meta"].get("milestones") or {}).items():
        spec = spec if isinstance(spec, dict) else {}
        plan["milestones"][mid] = {"tasks": list(spec.get("tasks") or []), "e2e": spec.get("e2e") or ""}
    section, task = None, None
    for line in lines:
        if line.startswith("## "):
            section, task = line[3:].strip().split(" (")[0].strip(), None
            plan["sections"].setdefault(section, [])
            continue
        if section is None:
            continue
        plan["sections"][section].append(line)
        m = TASK_RE.match(line)
        if section == "Tasks" and m:
            task = {"id": m.group(2), "state": m.group(1), "title": m.group(3).strip(),
                    "writes": [], "tests-may-change": [], "reads": [], "gate": "", "needs": []}
            if task["id"] in plan["tasks"]:
                plan["errors"].append(f"duplicate task id {task['id']}")
            plan["tasks"][task["id"]] = task
        elif section == "Tasks" and line.startswith("### "):
            plan["errors"].append(f"malformed task header: {line.strip()}")
        elif task is not None and (f := FIELD_RE.match(line)):  # gate: is one command, never split
            task[f.group(1)] = f.group(2).strip() if f.group(1) == "gate" else [
                x.strip() for x in f.group(2).split(",") if x.strip()]
    for name in ("Decisions", "Parked"):
        plan[name.lower()] = [l for l in plan["sections"].get(name, []) if l.strip()]
    return plan

def frozen_view(text) -> str:
    """The plan with ticks normalised, Decisions/Parked bodies dropped, and task field lines (writes,
    tests-may-change, reads, gate, needs) dropped only where parse_plan reads them: under a task header in Tasks."""
    out, skip, section, task = [], False, None, False
    for line in (text or "").splitlines():
        if line.startswith("## "):
            section, task = line[3:].strip().split(" (")[0].strip(), False
            skip = section in ("Decisions", "Parked")
        elif skip or (task and FIELD_RE.match(line)):
            continue
        task = task or (section == "Tasks" and bool(TASK_RE.match(line)))
        out.append(re.sub(r"^(###\s+)\[[ x!]\]", r"\1[ ]", line))
    return "\n".join(out).rstrip()

def widenings(old, new):
    """['T5 tests-may-change: a -> a, b'] for every task field (TASK_FIELDS) that differs."""
    shown = lambda v: (v if isinstance(v, str) else ", ".join(v)) or "(none)"  # noqa: E731
    return [f"{tid} {k}: {shown(was)} -> {shown(t[k])}"
            for tid, t in new["tasks"].items() for k in TASK_FIELDS
            if t[k] != (was := old["tasks"].get(tid, {}).get(k, "" if k == "gate" else []))]

def adds_decision(old, new) -> bool:
    return bool(Counter(new["decisions"]) - Counter(old["decisions"]))

def goal_has(ctx, name):
    """docs/goals/<id>/<name> when it is in the working tree or at the approval tag, else None."""
    rel = (Path(ctx.plan_rel).parent / name).as_posix()
    return rel if (ctx.root / rel).is_file() or file_at(ctx.root, ctx.tag("approved"), rel) is not None else None

def protected_entries(plan, ctx=None):
    """The plan's protected entries plus a v7.1 goal's unlisted defaults: spec.md whole, and
    design.md's Interfaces and Data touched sections when the page exists; and the module map
    when it exists at the approval tag, unless a task of the approved plan names the map's exact
    path in its writes: then the goal maintains the map. An explicit protected entry covering the
    map, at approval or in the supplied plan, always keeps it protected."""
    out = [p for p in plan["meta"].get("protected") or [] if isinstance(p, str)]
    if getattr(ctx, "root", None) is not None and (spec := goal_has(ctx, "spec.md")):
        design = goal_has(ctx, "design.md")
        out += [spec] + ([f"{design}#interfaces", f"{design}#data-touched"] if design else [])
    if getattr(ctx, "root", None) is not None and file_at(ctx.root, ctx.tag("approved"), modmap.MAP) is not None:
        approved = ctx.plan_at(ctx.tag("approved"))
        explicit = out + [p for p in approved["meta"].get("protected") or [] if isinstance(p, str)]
        maintained = any(modmap.MAP in t["writes"] for t in approved["tasks"].values()) and not any(
            matches(modmap.MAP, [p.partition("#")[0]]) for p in explicit)
        if not maintained:
            out.append(modmap.MAP)
    if getattr(ctx, "root", None) is not None:
        if migration := goal_has(ctx, "test-migrations.json"):
            out.append(migration)
            try:
                rev = ctx.tag("approved") if rev_ok(ctx.root, ctx.tag("approved")) else None
                out += [o["path"] for e in migration_entries(ctx, rev) for o in e["originals"]]
            except migrations.MigrationError:  # lint names malformed metadata; it grants no exception
                pass
    return list(dict.fromkeys(out))

def path_protected(plan, ctx=None):
    # An entry with a '#section' anchor protects part of a file, which a path glob cannot judge;
    # lint and the HEAD writes check compare only whole-path entries. Row 4 also judges every entry,
    # whole or anchored (protected_text), commit by commit against the plan at the commit's parent.
    return [p for p in protected_entries(plan, ctx) if "#" not in p]

def slug(heading: str) -> str:
    """The GitHub heading anchor; its one home is docs.py, which imports this module, so the import is late."""
    from docs import slug as rule
    return rule(heading)

def protected_text(text, anchor):
    """The sections of text that anchor names: D1-D19 spans ## D1 … ## D19; a heading slug spans that
    heading to the next heading of the same or a higher level; an anchor naming no heading, the file."""
    m = re.match(r"^([A-Za-z]+)(\d+)(?:-(?:\1)?(\d+))?$", anchor)
    out, keep, fence = [], 0, None
    lines = (text or "").splitlines()
    for line in lines:
        s = line.lstrip()  # a ``` or ~~~ fence hides headings until its own marker closes it
        fence = (None if s.startswith(fence) else fence) if fence else (s[:3] if s.startswith(("```", "~~~")) else None)
        if m:
            h = None if fence else re.match(r"^#{1,2}\s+(.*)$", line)
            n = h and re.match(rf"{re.escape(m.group(1))}(\d+)\b", h.group(1))
            keep = (bool(n) and int(m.group(2)) <= int(n.group(1)) <= int(m.group(3) or m.group(2))) if h else keep
        else:  # keep is the open section's heading level, 0 outside it
            h = None if fence else re.match(r"^(#{1,6})\s+(.*?)\s*#*$", line)
            if h and (not keep or len(h.group(1)) <= keep):
                keep = len(h.group(1)) if slug(h.group(2)) == anchor else 0
        if keep:
            out.append(line)
    return "\n".join(out if out or m else lines)

def settled(text):
    """text without its trailing empty or whitespace-only lines; every other byte kept."""
    return re.sub(r"(\n[ \t]*)+\Z", "", text or "")

def file_at(root, rev, path):
    proc = subprocess.run(["git", "show", f"{rev}:{path}"], cwd=root, capture_output=True)
    return proc.stdout.decode(errors="replace") if proc.returncode == 0 else None

def blob_at(root, rev, path):
    """A tracked Git object's (mode, raw bytes), without file_at's replacement decoding."""
    try:
        encoded = path.encode()
        proc = subprocess.run(["git", "ls-tree", "-z", rev, "--", path], cwd=root, capture_output=True)
        if proc.returncode or not proc.stdout:
            return None
        head, _, name = proc.stdout.rstrip(b"\0").partition(b"\t")
        mode, kind, oid = head.split()
        if kind != b"blob" or name != encoded:
            return None
        proc = subprocess.run(["git", "cat-file", "blob", oid.decode("ascii")], cwd=root, capture_output=True)
        return (mode.decode("ascii"), proc.stdout) if proc.returncode == 0 else None
    except (OSError, UnicodeError) as exc:
        raise migrations.MigrationError(f"{path!r}: unavailable Git blob ({exc})") from None

def content_key(root, plan_rel, reviewed, commit):
    """The name of commit's content under the merge review of `reviewed`: every path, mode and blob, with
    plan.md read without tick marks and Decisions/Parked bodies. Lines end where parse_plan ends them."""
    listing, plan = git_try(root, "ls-tree", "-r", "-z", "--full-tree", commit), blob_at(root, commit, plan_rel)
    if listing.returncode:
        raise RuntimeError(f"git ls-tree {commit}: {listing.stderr.decode(errors='replace').strip()}")
    records = listing.stdout
    if plan:
        lines = plan[1].decode(errors="surrogateescape").splitlines(keepends=True)
        stripped = [l.strip() for l in lines]
        body = 2 + stripped[1:].index("---") if stripped[:1] == ["---"] and "---" in stripped[1:] else 0
        out, section = lines[:body], ""  # the frontmatter counts whole: no section starts inside it
        for line in lines[body:]:
            if line.startswith("## "):
                section = line[3:].strip().split(" (")[0].strip()  # the section's name, as parse_plan reads it
            elif section in ("Decisions", "Parked"):
                continue
            tick = section == "Tasks" and TASK_RE.match(line)  # a task's heading, nowhere else
            out.append(line[:tick.start(1)] + " " + line[tick.end(1):] if tick else line)
        digest = hashlib.sha256("".join(out).encode(errors="surrogateescape")).hexdigest().encode()
        name = b"\t" + os.fsencode(plan_rel)
        records = b"\0".join(r[:r.rindex(b" ", 0, -len(name)) + 1] + digest + name if r.partition(b"\t")[2] == name[1:]
                             else r for r in records.split(b"\0"))
    return hashlib.sha256(reviewed.encode() + b"\0" + records).hexdigest()[:16]

def migration_entries(ctx, rev=None):
    """The fixed declaration at rev (working tree by default), bound to the approved or HEAD baseline."""
    rel = (Path(ctx.plan_rel).parent / "test-migrations.json").as_posix()
    approved = rev_ok(ctx.root, ctx.tag("approved"))
    baseline = ctx.tag("approved") if approved else "HEAD"
    if rev is None:
        path = ctx.root / rel
        try:
            text = path.read_bytes() if path.exists() or path.is_symlink() else None
        except OSError as exc:
            raise migrations.MigrationError(f"{rel}: {exc}") from None
    else:
        obj = blob_at(ctx.root, rev, rel)
        text = obj[1] if obj else None
    if approved:
        obj = blob_at(ctx.root, baseline, rel)
        frozen = obj[1] if obj else None
        if text != frozen:
            raise migrations.MigrationError(f"{rel}: declaration differs from approval")
    if text is None:
        return []
    try:
        baseline_map = json.loads(file_at(ctx.root, baseline, modmap.MAP) or "null")
        return migrations.parse(text, baseline_map, lambda p: blob_at(ctx.root, baseline, p))
    except (ValueError, AttributeError, UnicodeError) as exc:
        raise migrations.MigrationError(f"{rel}: {exc}") from None

def migration_lint(ctx):
    try:
        entries = migration_entries(ctx)
        if entries:
            current = (modmap.load(ctx.root) if rev_ok(ctx.root, ctx.tag("approved")) else
                       json.loads(file_at(ctx.root, "HEAD", modmap.MAP) or "null"))
            migrations.allowed(entries, current, lambda p: blob_at(ctx.root, "HEAD", p))
    except (migrations.MigrationError, MapError) as exc:
        return [f"test migrations: {exc}"]
    return []

def migration_proofs(ctx):
    """Version-1 descriptors bound to the working proposal or approval-frozen declaration."""
    entries = migration_entries(ctx)
    applied = set()
    if entries:
        current = (modmap.load(ctx.root) if rev_ok(ctx.root, ctx.tag("approved")) else
                   json.loads(file_at(ctx.root, "HEAD", modmap.MAP) or "null"))
        applied = migrations.allowed(entries, current, lambda p: blob_at(ctx.root, "HEAD", p))
    return {"version": 1, "migrations": [
        {"module": e["module"], "applied": e["module"] in applied, "proofs": migrations.proofs(e)}
        for e in entries]}

def cmd_migration_proofs(ctx, a):
    try:
        data = migration_proofs(ctx)
    except (migrations.MigrationError, MapError, OSError, ValueError) as exc:
        print(f"test migrations: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(data))
    return 0

def migration_gaps(ctx, tree):
    """Applied migrations need clean exact-tree receipts, independently of full/E2E evidence."""
    try:
        data = migration_proofs(ctx)
    except (migrations.MigrationError, MapError, OSError, ValueError) as exc:
        return [f"test migrations: {exc}"]
    gaps = []
    for entry in data["migrations"]:
        if not entry["applied"]:
            continue
        for proof in entry["proofs"]:
            key = (module_key(proof["module"], {"test": proof["command"]})
                   if proof["kind"] == "module" else proof["command"])
            receipt = read_receipt(receipt_path(ctx.root, ctx.goal, tree, key))
            if not migrations.proof_ok(proof, receipt, tree):
                detail = f": {proof['command']}" if proof["kind"] == "successor" else ""
                gaps.append(f"no valid migration {proof['kind']} proof for {entry['module']} on tree {tree[:10]}{detail}")
    return gaps

def migration_lines(ctx, tree):
    """The same declaration, limits and canonical receipt instructions for approval and packets."""
    try:
        data = migration_proofs(ctx)
        if not data["migrations"]:
            return ["none"]
        rel = (Path(ctx.plan_rel).parent / "test-migrations.json").as_posix()
        declaration = json.dumps(json.loads((ctx.root / rel).read_bytes()))
    except (migrations.MigrationError, MapError, OSError, ValueError) as exc:
        return [f"test migrations: {exc}"]
    out = [f"Declaration: {rel}", declaration,
           "BYTES_ONLY: byte preservation only; this does not certify historical replay or semantic equivalence.",
           "Preservation receipts require --count none; module and successor proofs require positive executed counts."]
    for entry in data["migrations"]:
        out.append(f"Module {entry['module']}: {'applied' if entry['applied'] else 'unapplied; proofs not required yet'}")
        for proof in entry["proofs"]:
            args = ["gate.py", "receipt", "--goal", ctx.goal]
            args += ["--modules", proof["module"]] if proof["kind"] == "module" else ["--cmd", proof["command"]]
            if not proof["tests"]:
                args += ["--count", "none"]
            out += [f"{proof['kind']} command:", proof["command"], f"Receipt: {shlex.join(args)}"]
    return out + ["Migration proof gaps:", *(migration_gaps(ctx, tree) or ["none"])]

def rev_ok(root, rev):
    return bool(rev and git(root, "rev-parse", "-q", "--verify", f"{rev}^{{commit}}", check=False))

def changes(root, parent, commit):
    """[(status, path)] for one commit (a root commit diffs against the empty tree)."""
    out = git(root, "diff-tree", "-r", "--root", "--no-commit-id", "--name-status", "--no-renames",
              "-z", *([parent, commit] if parent else [commit]))
    parts = out.split("\0")
    return [(parts[k][0], parts[k + 1]) for k in range(0, len(parts) - 1, 2) if parts[k]]

class Ctx:
    def __init__(self, root: Path, plan_path: Path):
        if not plan_path.is_file():
            raise PlanError(f"plan not found: {plan_path}")
        self.root = root
        self.plan_rel = plan_path.resolve().relative_to(root).as_posix()
        self.plan = parse_plan(plan_path.read_text())
        self.goal = str(self.plan["meta"].get("goal") or "")
        if not self.goal:
            raise PlanError(f"{self.plan_rel}: frontmatter has no goal")
        self.runs = root / ".runs" / self.goal

    def tag(self, name):
        return f"goal/{self.goal}/{name}"

    def active(self):
        return next((m for m in self.plan["milestones"] if not rev_ok(self.root, self.tag(m))), None)

    def plan_at(self, rev):
        return parse_plan(file_at(self.root, rev, self.plan_rel) or "")

def find_ctx(plan=None, goal=None, cwd=None) -> Ctx:
    root = Path(os.path.realpath(git(cwd or os.getcwd(), "rev-parse", "--show-toplevel")))
    if (root / RUNTIME_PIN).exists():
        raise PlanError(MIGRATE_NOTICE)
    if plan:
        return Ctx(root, Path(cwd or os.getcwd()) / plan)
    if goal:
        return Ctx(root, root / "docs" / "goals" / goal / "plan.md")
    open_ = [c for c in (Ctx(root, p) for p in sorted(root.glob("docs/goals/*/plan.md")))
             if c.active() is not None]
    if len(open_) != 1:
        raise (SeveralPlans if open_ else PlanError)(f"{len(open_)} open plans under docs/goals/; pass --goal or --plan")
    return open_[0]

def lint(ctx):
    plan, errs = ctx.plan, list(ctx.plan["errors"])
    errs += [f"frontmatter: {k} is missing" for k in KEYS if k not in plan["meta"]]
    named = {t for m in plan["milestones"].values() for t in m["tasks"]}
    errs += [f"{t}: in no milestone" for t in plan["tasks"] if t not in named]
    for mid, m in plan["milestones"].items():
        errs += [f"{mid}: names missing task {t}" for t in m["tasks"] if t not in plan["tasks"]]
        errs += [f"{mid}: no e2e"] if not m["e2e"] else []
    protected = path_protected(plan, ctx)
    for t in plan["tasks"].values():
        errs += [f"{t['id']}: no writes"] if not t["writes"] else []
        if overlap(t["writes"], protected):
            errs.append(f"{t['id']}: writes intersect protected")
    return errs + (spec_lint(ctx) + map_lint(ctx) + migration_lint(ctx)
                   if getattr(ctx, "root", None) is not None else [])

def map_lint(ctx):
    """docs/goals/modules.json's problems, or its MapError, as modules.json: errors; with full_gate: modules,
    a map that names no replaced command or has no count-none module."""
    try:
        m = modmap.load(ctx.root)
    except MapError as exc:
        return [f"modules.json: {exc}"]
    errs = [f"modules.json: {p}" for p in modmap.problems(m)] if m is not None else []
    if ctx.plan["meta"].get("full_gate") == "modules":
        errs += [] if (m or {}).get("replaces") else ["full_gate: modules needs the map to name the command it replaces"]
        errs += [] if any(s.get("count") == "none" for s in ((m or {}).get("modules") or {}).values()) else [
            "full_gate: modules needs a count-none module for the non-test checks"]
    return errs

def spec_lint(ctx):
    """A goal with docs/goals/<id>/spec.md in the working tree is a v7.1 goal: every task with writes
    has reads, touches is valid and backed by design.md, the spec is in shape and its ACn are traced.
    A goal with neither a spec nor an approval tag is a new goal without its spec."""
    plan, goal_dir = ctx.plan, ctx.root / Path(ctx.plan_rel).parent
    spec_rel = str(Path(ctx.plan_rel).parent / "spec.md")
    if not (goal_dir / "spec.md").is_file():  # approved with a spec: it stays required (Interface 1)
        if not rev_ok(ctx.root, ctx.tag("approved")):
            return ["no spec.md and no approval tag: a new goal needs a spec"]
        return [f"{spec_rel}: in the approved commit, missing from the tree"] if file_at(
            ctx.root, ctx.tag("approved"), spec_rel) is not None else []
    text, errs = (goal_dir / "spec.md").read_text(), []
    errs += [f"{t['id']}: writes and no reads" for t in plan["tasks"].values() if t["writes"] and not t["reads"]]
    touches = plan["meta"].get("touches")
    if touches is not None and not isinstance(touches, (list, str)):
        errs.append(f"touches: {touches!r} is not a list")
    touches = touches if isinstance(touches, list) else [touches] if isinstance(touches, str) and touches else []
    errs += [f"touches: unknown value {v!r}" for v in touches if v not in TOUCHES]
    if any(v != "none" for v in touches) and not (goal_dir / "design.md").is_file():
        errs.append(f"touches: [{', '.join(map(str, touches))}] without design.md")
    words, plain = len(text.split()), text.replace("*", "")
    errs += [f"spec.md: {words} words, over 400"] if words > 400 else []
    short = re.search(r"^What changes for the user:\s*nothing\b", plain, re.M)
    if not short:
        errs += [f"spec.md: no {h} heading" for h in SPEC_HEADINGS if not re.search(rf"^(#+\s*)?{h}\b", plain, re.M)]
    elif not plain[short.end():].strip(" .\t\n"):  # the two-line form names the goal's tests on line two
        errs.append("spec.md: two-line form with no criteria line")
    tasks = plan["sections"].get("Tasks", [])
    body = "\n".join(tasks[next((k for k, l in enumerate(tasks) if TASK_RE.match(l)), len(tasks)):])
    errs += [f"{ac}: in no task" for ac in re.findall(r"^\s*[-*]\s+(AC\d+)\b", text, re.M)
             if not re.search(rf"\b{ac}\b", body)]
    return errs

def plan_only(ctx, subject, ch, plan_same) -> bool:
    """Row 3's plan-only commit: subject '<id>:', only plan.md changed, its frozen view unchanged."""
    return subject.startswith(f"{ctx.goal}:") and plan_same and all(p == ctx.plan_rel for _s, p in ch)

def map_shrinks(old: str | None, new: str | None, files: list[str]) -> list[str]:
    """What the map `new` takes from the checks that the map `old` ran; a maintained map may only
    grow. A removed module or need, or a changed test or count, can drop tests. A removed path, of a
    module or of shared (whose changes select every module), counts only when one of `files` it
    matched is no longer matched, so replacing globs with a wider one is growth. A malformed `old`
    is map_lint's to name; a malformed `new` is a finding, since it may run nothing."""
    def parse(text):
        try:
            m = json.loads(text) if text is not None else {}
        except ValueError:
            return None
        return m if isinstance(m, dict) and isinstance(m.get("modules", {}), dict) else None
    def globs(v):
        return [g for g in v if isinstance(g, str)] if isinstance(v, list) else []
    def lost(before, after):
        return [g for g in before if g not in after and any(
            glob_re(g).match(f) and not matches(f, after) for f in files)]
    o, n = parse(old), parse(new)
    if o is None:
        return []
    if n is None:
        return ["is not a valid map"]
    out = [f"removes shared {g}" for g in lost(globs(o.get("shared")), globs(n.get("shared")))]
    nm = n.get("modules") or {}
    for name, mod in (o.get("modules") or {}).items():
        mod = mod if isinstance(mod, dict) else {}
        if name not in nm:
            out.append(f"removes module {name}")
            continue
        new_mod = nm[name] if isinstance(nm[name], dict) else {}
        out += [f"removes paths {g} from {name}" for g in lost(globs(mod.get("paths")), globs(new_mod.get("paths")))]
        out += [f"removes needs {v} from {name}" for v in globs(mod.get("needs")) if v not in globs(new_mod.get("needs"))]
        out += [f"changes {name}'s {key}" for key in ("test", "count") if mod.get(key) != new_mod.get(key)]
    return out

def commit_findings(ctx, base):
    """Rows 3, 4 and 5 over every commit in base..HEAD."""
    rows = {3: [], 4: [], 5: []}
    migration_rel = (Path(ctx.plan_rel).parent / "test-migrations.json").as_posix()
    try:
        migration_records = migration_entries(ctx, base)
    except migrations.MigrationError as exc:
        migration_records = []
        rows[5].append(f"test migrations: {exc}")
    migration_paths = {migration_rel, *(o["path"] for e in migration_records for o in e["originals"])}
    for c in git(ctx.root, "rev-list", "--reverse", f"{base}..HEAD").split():
        subject, short = git(ctx.root, "log", "-1", "--format=%s", c), c[:10]
        parent = git(ctx.root, "rev-parse", "-q", "--verify", f"{c}^1", check=False)
        ch = changes(ctx.root, parent, c)
        # These approval-frozen identities apply even to a commit with an invalid task subject.
        rows[4] += [f"{short} changes protected {path}" for _status, path in ch if path in migration_paths]
        if migration_records:
            try:
                current_map = json.loads(file_at(ctx.root, c, modmap.MAP) or "null")
                migrations.allowed(migration_records, current_map, lambda p: blob_at(ctx.root, c, p))
            except (ValueError, AttributeError) as exc:
                rows[5].append(f"{short} test migrations: {exc}")
        plan_same = frozen_view(file_at(ctx.root, parent, ctx.plan_rel) if parent else "") == \
            frozen_view(file_at(ctx.root, c, ctx.plan_rel))
        tids = sorted(set(re.findall(r"\[(T\d+)\]", subject)))
        before = ctx.plan_at(parent) if parent and file_at(ctx.root, parent, ctx.plan_rel) else None
        if before and widenings(before, ctx.plan_at(c)) and not adds_decision(before, ctx.plan_at(c)):
            rows[3].append(f"{short} changes a task field without adding a Decisions line")
        if len(tids) != 1:
            if not plan_only(ctx, subject, ch, plan_same):
                rows[3].append(f"{short} names {len(tids)} tasks and is not plan-only")
            continue
        # Writes are judged at the parent, so a later widening cannot excuse an earlier escape. The
        # one exception: a commit whose parent has no plan (the commit that adds it) is read at itself.
        plan = before or ctx.plan_at(c)
        task = plan["tasks"].get(tids[0])
        if task is None:
            rows[4].append(f"{short} names {tids[0]}, which its parent's plan does not have")
            continue
        entries = protected_entries(plan, ctx)
        for status, path in ch:
            for entry in entries:
                ppath, _, anchor = entry.partition("#")  # whole file, or only the anchored sections
                if entry not in migration_paths and glob_re(ppath).match(path) and (not anchor or settled(protected_text(
                        file_at(ctx.root, parent, path) if parent else "", anchor))
                        != settled(protected_text(file_at(ctx.root, c, path), anchor))):
                    rows[4].append(f"{short} [{tids[0]}] changes protected {entry}")
            if path == ctx.plan_rel and plan_same:
                continue  # ticks and writes lines; the frozen view is row 6's to judge
            if not matches(path, task["writes"]):
                rows[4].append(f"{short} [{tids[0]}] {path} outside writes")
            if TEST_RE.search(path) and status in "MDT" and not matches(path, task["tests-may-change"]):
                rows[5].append(f"{short} {'deletes' if status == 'D' else 'modifies'} test {path}")
            if TEST_RE.search(path) and status != "D":
                diff = git(ctx.root, "diff", "-U0",
                           *(["--no-ext-diff", "--no-textconv"] if getattr(ctx, "read_only", False) else []),
                           parent or "4b825dc642cb6eb9a060e54bf8d69288fbee4904",
                           c, "--", path)
                bare = SKIP_IMPORT_RE.search(file_at(ctx.root, c, path) or "")
                if any(l.startswith("+") and (SKIP_RE.search(l) or bare and BARE_SKIP_RE.search(l))
                       for l in diff.splitlines()):
                    rows[5].append(f"{short} adds a skip/only/xfail marker in {path}")
    if overlap([w for t in ctx.plan_at("HEAD")["tasks"].values() for w in t["writes"]],
               path_protected(ctx.plan_at("HEAD"), ctx)):
        rows[4].append("a writes glob at HEAD intersects protected")
    # A maintained map is judged as HEAD runs it against the approved one, so no sequence of commits
    # (an invalid map between, a file deleted and restored) can hide what it takes away.
    approved_map = file_at(ctx.root, base, modmap.MAP)
    if approved_map is not None and modmap.MAP not in protected_entries(ctx.plan_at("HEAD"), ctx):
        files = [f for f in git(ctx.root, "ls-tree", "-r", "-z", "--name-only", "HEAD").split("\0") if f]
        admitted = set()
        try:
            current_entries = migration_entries(ctx) if migration_records else []
            if current_entries:
                current_map = json.loads(file_at(ctx.root, "HEAD", modmap.MAP) or "null")
                admitted = migrations.allowed(current_entries, current_map, lambda p: blob_at(ctx.root, "HEAD", p))
        except (ValueError, AttributeError) as exc:
            rows[5].append(f"test migrations: {exc}")
        rows[5] += [f"the module map at HEAD {what} since approval"
                    for what in map_shrinks(approved_map, file_at(ctx.root, "HEAD", modmap.MAP), files)
                    if what not in {f"changes {name}'s test" for name in admitted}]
    return rows

def balanced(code, i):
    """The index after the ')' that closes the '(' at code[i], or None when it stays open."""
    depth = 0
    for j in range(i, len(code)):
        depth += {"(": 1, ")": -1}.get(code[j], 0)
        if depth == 0:
            return j + 1
    return None

def annotation_run(text):
    """(text's annotation names, text without them and their argument lists); None when a list stays open."""
    names, rest, i = [], [], 0
    while a := re.compile(r"@([\w$]+(?:\.[\w$]+)*)(\s*\()?").search(text, i):
        names.append(a.group(1))
        rest.append(text[i:a.start()] + " ")
        i = balanced(text, a.end() - 1) if a.group(2) else a.end()
        if i is None:
            return None
    return names, "".join(rest) + text[i:]

def disabling(names):
    return any((s := n.rpartition(".")[2]).startswith("Disabled") or s == "Ignore" for n in names)

def class_annotations(head):
    """(the annotations on head, the words before its class keyword) when the '{' after it opens a class
    body, else None: an interface, enum, record, object, method or lambda body is not a class."""
    run = annotation_run(head)
    words = re.findall(r"[\w$]+", re.split(r"[(:=]", run[1])[0]) if run else []
    if "class" not in words or set(words) & {"interface", "enum", "record", "object"}:
        return None
    return run[0], set(words[:words.index("class")])

def junit_method(code, start, i, kotlin) -> bool:
    """code[start:i] is the declaration text before a name that a '(' follows: an annotation run with a
    JUnit test annotation, no disabling one and no private or static, then (Kotlin) fun or (Java) a
    return type; and a body follows the parameters, any Kotlin return type and any throws clause. A
    @TestFactory alone returns a type other than void; any other test returns void, which in Kotlin
    is no return type or Unit (an expression body without one counts as Unit)."""
    run = annotation_run(code[start:i])
    shape = (r"\s*(?:[a-z]+\s+)*fun\s*(?:<[^;{}()]*>\s*)?" if kotlin else
             r"\s*(?:[a-z]+\s+)*(?:<[^;{}()]*>\s*)?(?P<type>[\w$]+(?:\.[\w$]+)*(?:\s*<[^;{}()]*>)?(?:\s*\[\s*\])*)\s*")
    decl = run and re.fullmatch(shape, run[1])
    if not decl or re.search(r"\b(private|static)\b", run[1]) or disabling(run[0]):
        return False
    kinds = {s for n in run[0] if (s := n.rpartition(".")[2]) in JUNIT_TEST_ANNOTATIONS and (
             (q := n[:len(n) - len(s)]) == "" or q in JUNIT_PACKAGES and (q != "org.junit." or s == "Test"))}
    if not kinds:
        return False
    end = balanced(code, code.index("(", i))
    returns = r"(?::\s*(?P<type>[\w$]+(?:\.[\w$]+)*(?:\s*<[^;{}()=]*>)?\??)\s*)?" if kotlin else ""
    after = end and re.match(rf"\s*{returns}(?:throws\s+[\w$.]+(?:\s*,\s*[\w$.]+)*\s*)?(?P<body>\{{|=(?!=))",
                             code[end:])
    if not after or after.group("body") == "=" and not kotlin:
        return False
    void = after.group("type") in (None, "Unit", "kotlin.Unit") if kotlin else decl.group("type") == "void"
    return kinds == {"TestFactory"} and not void if "TestFactory" in kinds else void

def defines_junit(body, name, kotlin) -> bool:
    """A bare name that a top-level class, or classes marked @Nested within it, declares as a runnable
    JUnit method (junit_method), with no disabling annotation on any of those classes."""
    if re.search(r"\.|::", name):
        return False
    # Comments, text blocks (Kotlin: raw strings), strings and characters become spaces, newlines kept.
    # Kotlin block comments nest, so one ends at the */ that brings its depth back to zero.
    raw = r'""".*?(?:"{3,}|\Z)' if kotlin else r'"""(?:\\.|.)*?(?:"""|\Z)'
    blank = re.compile(rf"//[^\n]*|/\*.*?(?:\*/|\Z)|{raw}|\"(?:\\.|[^\"\\\n])*\"|'(?:\\.|[^'\\\n])*'", re.S)
    code, i = [], 0
    while m := blank.search(body, i):
        end, depth = m.end(), 0
        if kotlin and m.group(0).startswith("/*"):
            for t in re.finditer(r"/\*|\*/|\Z", body[m.start():]):
                depth += {"/*": 1, "*/": -1}.get(t.group(0), -depth)  # an unclosed comment runs to the end
                if depth <= 0:
                    end = m.start() + t.end()
                    break
        code += [body[i:m.start()], re.sub(r"[^\n]", " ", body[m.start():end])]
        i = end
    code = "".join(code) + body[i:]
    hits = {m.start() for m in re.finditer(rf"(?<![\w$]){re.escape(name)}(?![\w$])\s*\(", code)}
    stack, depth, start = [], 0, 0  # one entry per open '{': its class's (annotations, modifiers), or None
    goes_on = re.compile(r"\s*[:{]")
    unrunnable = {"abstract", "private", "sealed"} if kotlin else {"abstract", "private"}
    for i, ch in enumerate(code):
        # No class is disabled, abstract or private; each inner one is @Nested and non-static: Kotlin
        # marks it inner, Java does not mark it static.
        if i in hits and depth == 0 and stack and None not in stack and not any(
                disabling(s[0]) or s[1] & unrunnable for s in stack) and all(
                {"Nested", "org.junit.jupiter.api.Nested"} & set(s[0])
                and ("inner" in s[1] if kotlin else "static" not in s[1]) for s in stack[1:]) and junit_method(
                code, start, i, kotlin):
            return True
        depth += {"(": 1, ")": -1}.get(ch, 0)
        if depth:  # inside parentheses, or past an unbalanced ')': nothing declares here
            continue
        if ch == "{":
            stack.append(class_annotations(code[start:i]))
        elif ch == "}" and stack:
            stack.pop()
        # A declaration starts after ; { } and, in Kotlin, after a line that is more than annotations and
        # modifiers, unless the declaration goes on: the line ends in : or , or the next one starts with : or {.
        if ch in "{};" or ch == "\n" and kotlin and not re.fullmatch(r"[a-z\s]*", (annotation_run(code[start:i])
                                                                                   or ("", "x"))[1]) and not (
                re.search(r"[:,]\s*\Z", code[start:i]) or goes_on.match(code, i)):
            start = i + 1
    return False

def defines_test(body, name, path) -> bool:
    """A runnable test. In a .java or .kt file, only a JUnit method (defines_junit). Elsewhere JS
    it/test('<name>') with exactly that name, or a Python def/async def whose name starts with test
    (what unittest and pytest discover), inside class C for 'C.test_x'."""
    if body is None:
        return False
    if path.endswith((".java", ".kt")):
        return defines_junit(body, name, path.endswith(".kt"))
    if re.search(rf"\b(it|test)\(\s*(?P<q>['\"`]){re.escape(name)}(?P=q)", body):
        return True
    *cls, fn = re.split(r"\.|::", name)
    if not fn.startswith("test") or len(cls) > 1:
        return False
    if cls:  # the class body: from its header to the next line that starts in column 0
        m = re.search(rf"^class {re.escape(cls[0])}\b.*?(?=^\S|\Z)", body, re.M | re.S)
        body = m.group(0) if m else ""
    return bool(re.search(rf"^\s*(async\s+)?def {re.escape(fn)}\(", body, re.M))

def reviewer_identity(chief):
    cli, model, effort = REVIEWERS[chief]
    return f"{cli} {model} at {effort}"

def pinned_reviewer(text, stage):
    """Whether text has exactly one reviewer: line, naming a REVIEWERS identity and the stage."""
    headers = re.findall(r"^[ \t]*reviewer:.*$", text, re.M)
    who = len(headers) == 1 and re.fullmatch(rf"reviewer: (.+) \(read-only\), \d{{4}}-\d\d-\d\d, {stage}", headers[0])
    return bool(who) and who[1] in [reviewer_identity(chief) for chief in REVIEWERS]

def merge_reviewed(ctx, text):
    """The full sha of review.md's reviewed: commit when that is HEAD or its ancestor, else None."""
    m = re.search(r"^reviewed:\s*(\S+)", text, re.M)
    if not m or not rev_ok(ctx.root, m.group(1)) or git_try(
            ctx.root, "merge-base", "--is-ancestor", m.group(1), "HEAD").returncode:
        return None
    return git(ctx.root, "rev-parse", f"{m.group(1)}^{{commit}}")

def fix_verdict(ctx, reviewed, key, data):
    """(PASS or BLOCK, None) when data is a valid fix review of the content `key` under the merge review of
    `reviewed`, else (None, why not). Row 8, `review` and `packet` all judge a fix review here."""
    body, _, seal = data.rpartition(b"sha256: ")
    if not body.endswith(b"\n") or seal != hashlib.sha256(body).hexdigest().encode() + b"\n":
        return None, "its last line is not the hash of the rest"
    text = body.decode(errors="replace")
    ranges, ends, verdicts = (re.findall(rf"^{name}:[ \t]*(.*?)[ \t]*$", text, re.M)
                              for name in ("range", "reviewed", "verdict"))
    if not pinned_reviewer(text, "fix"):
        return None, "expected exactly one pinned fix reviewer"
    start, _, end = ranges[0].partition("..") if len(ranges) == 1 else ("", "", "")
    if start != reviewed or not end or end != git(
            ctx.root, "rev-parse", "-q", "--verify", f"{end}^{{commit}}", check=False):
        return None, "expected exactly one range: from the merge review's commit to a commit"
    if ends != [end]:
        return None, "expected exactly one reviewed:, the range's end"
    if content_key(ctx.root, ctx.plan_rel, reviewed, end) != key:
        return None, "it reviewed other content"
    if verdicts != ["BLOCK" if OPEN_BLOCKING_RE.search(text) else "PASS"]:
        return None, "expected exactly one verdict:, BLOCK when a BLOCKING line is open and else PASS"
    return verdicts[0], None

def fix_review(ctx, reviewed, path):
    """fix_verdict of the file at path, or (None, None) when there is none; ValueError when it cannot be read."""
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        return None, None
    except OSError as exc:  # it may hold a verdict, so it is neither damaged nor replaceable
        raise ValueError(f"{path.name} cannot be read ({exc.strerror}); restore it") from None
    return fix_verdict(ctx, reviewed, path.stem.removeprefix("fix-review-"), data)

def fix_reviews(ctx, reviewed):
    """[(path, verdict)] for every valid fix review of the merge review of `reviewed`."""
    paths = sorted(p for p in ctx.runs.glob("fix-review-*.md") if re.fullmatch(r"fix-review-[0-9a-f]{16}", p.stem))
    return [(p, verdict) for p in paths if (verdict := fix_review(ctx, reviewed, p)[0])]

def review_findings(ctx):
    path = ctx.runs / "review.md"
    if not path.is_file():
        return [f"no {path.relative_to(ctx.root)}"]
    text, out = path.read_text(), []
    reviewed = merge_reviewed(ctx, text)
    if not reviewed:
        return ["review.md has no reviewed: <sha> that is HEAD or its ancestor"]
    if not pinned_reviewer(text, "merge"):
        pins = [reviewer_identity(chief) for chief in REVIEWERS]
        out.append("review.md expected exactly one merge reviewer: " + " or ".join(pins) + "; run goal.py review")
    out += ["an open - [ ] BLOCKING finding"] if OPEN_BLOCKING_RE.search(text) else []
    closed = set()  # the finding of every closure that holds
    lines = text.splitlines()
    for k, line in enumerate(lines):
        f = re.match(r"^\s*- \[x\] (R\d+) (resolved|removed)-by (\S+)(?: closes (\S+?)::(\S+))?", line)
        if not f:
            continue
        rid, kind, sha = f.group(1), f.group(2), f.group(3)
        full = git(ctx.root, "rev-parse", "-q", "--verify", f"{sha}^{{commit}}", check=False)
        if not full:
            out.append(f"{rid}: {sha} is not a commit")
            continue
        if full == reviewed or any(subprocess.run(["git", "merge-base", "--is-ancestor", a, b], cwd=ctx.root)
                                   .returncode for a, b in ((reviewed, full), (full, "HEAD"))):
            out.append(f"{rid}: {sha} is not a fix made after reviewed: {reviewed}")
            continue
        named = re.search(r"\[T\d+\]\[(R\d+)\]", git(ctx.root, "log", "-1", "--format=%s", full))
        if not named or named.group(1) != rid:
            out.append(f"{rid}: {sha}'s subject does not name [Tn][{rid}]")
            continue
        ch = changes(ctx.root, git(ctx.root, "rev-parse", "-q", "--verify", f"{full}^1", check=False), full)
        if kind == "resolved":
            test, name = f.group(4), f.group(5)
            body = file_at(ctx.root, "HEAD", test) if test else None
            if not (test and TEST_RE.search(test) and defines_test(body, name, test) and test in [p for _s, p in ch]):
                out.append(f"{rid}: closes {test}::{name}, which is absent at HEAD or not changed by {sha}")
                continue
        else:
            listed = next((l.split(":", 1)[1] for l in lines[k + 1:k + 6] if l.strip().startswith("paths:")), "")
            listed = [p.strip() for p in listed.split(",") if p.strip()]
            parent = git(ctx.root, "rev-parse", "-q", "--verify", f"{full}^1", check=False)

            def removes(s, q):  # deleted, or modified with lines removed and none added
                num = git(ctx.root, "diff", "--numstat", parent, full, "--", q).split() if s == "M" and parent else []
                return s == "D" or (len(num) >= 2 and num[0] == "0" and num[1] not in ("0", "-"))
            hits = {p: [(s, q) for s, q in ch if glob_re(p).match(q)] for p in listed}
            if not listed or not all(hits[p] and all(removes(s, q) for s, q in hits[p]) for p in listed):
                out.append(f"{rid}: {sha} does not remove or change the finding's paths")
                continue
        closed.add(rid)
    for rid in re.findall(r"^\s*- \[x\] BLOCKING (R\d+)\b", text, re.M):
        if rid not in closed:
            out.append(f"{rid}: checked BLOCKING without a resolved-by or removed-by closure that holds")
    head = git(ctx.root, "rev-parse", "HEAD")
    key, read = (content_key(ctx.root, ctx.plan_rel, reviewed, c) for c in (head, reviewed))
    path = ctx.runs / f"fix-review-{key}.md"
    try:
        verdict, why = ("PASS", None) if key == read else fix_review(ctx, reviewed, path)
    except ValueError as exc:
        return [*out, f"{head[:10]} after reviewed: {exc}"]
    if verdict != "PASS":
        out.append(f"{head[:10]} after reviewed: " + (
            f"{path.name} says BLOCK; fix its findings, commit, then run goal.py review --stage fix" if verdict else
            f"{path.name} is not valid ({why}); run goal.py review --stage fix" if why else
            "holds content the merge review did not read; run goal.py review --stage fix"))
    return out

def module_gaps(ctx, tree):
    """Row 7 under full_gate: modules: the first module of the map without a PASS module receipt on
    tree, else the tracked files no module covers."""
    m = modmap.load(ctx.root)
    if m is None:
        return [f"full_gate: modules and no {modmap.MAP}"]
    for name, spec in (m.get("modules") or {}).items():
        path = receipt_path(ctx.root, ctx.goal, tree, module_key(name, spec))
        r = json.loads(path.read_text()) if path.is_file() else {}
        if not (r.get("tree") == tree and r.get("module") == name and r.get("verdict") == "PASS"):
            return [f"no PASS module receipt for {name} on tree {tree[:10]}"]
    left = modmap.unmapped(m, git(ctx.root, "ls-files", "-z").split("\0")[:-1])
    return [f"{len(left)} tracked file(s) no module covers, first {left[0]}"] if left else []

def done_rows(ctx, mid):
    """{row: [reasons]} for milestone mid on HEAD; every list empty means done."""
    plan, head = ctx.plan_at("HEAD"), "HEAD"
    m, approved = plan["milestones"].get(mid), ctx.tag("approved")
    if m is None:
        raise PlanError(f"no milestone {mid} in the plan at HEAD")
    rows = {n: [] for n in range(1, 9)}
    parked = "\n".join(plan["parked"])
    for tid in m["tasks"]:
        state = plan["tasks"].get(tid, {}).get("state")
        if state != "x" and not (state == "!" and re.search(rf"\b{tid}\b", parked)):
            rows[1].append(f"{tid} is {'parked without a Parked line' if state == '!' else 'not [x]'}")
    status_args = []
    if getattr(ctx, "read_only", False):
        # Compare without executing repository filters; ordinary done keeps Git's conversions.
        for key in git(ctx.root, "config", "--null", "--name-only", "--get-regexp",
                       r"^filter\..*\.(clean|process)$", check=False).split("\0"):
            if key:
                status_args += ["-c", f"{key}=", "-c", f"{key.rsplit('.', 1)[0]}.required=false"]
    dirty = [l for l in git(ctx.root, *status_args, "status", "--porcelain", "--untracked-files=all").splitlines()
             if not l[3:].startswith(".runs/")]
    rows[2] += [f"{len(dirty)} uncommitted path(s), first {dirty[0][3:]}"] if dirty else []
    if not rev_ok(ctx.root, approved):
        rows.update({n: [f"tag {approved} not found"] for n in (3, 4, 5, 6)})
    else:
        rows.update(commit_findings(ctx, approved))
        if frozen_view(file_at(ctx.root, approved, ctx.plan_rel)) != frozen_view(file_at(ctx.root, head, ctx.plan_rel)):
            rows[6].append(f"{ctx.plan_rel} changed outside ticks, writes, Decisions and Parked")
    tree, full = git(ctx.root, "rev-parse", "HEAD^{tree}"), plan["meta"].get("full_gate")
    rows[7] += module_gaps(ctx, tree) if full == "modules" else []
    for label, cmd in ((("e2e", m["e2e"]),) if full == "modules" else (("full_gate", full), ("e2e", m["e2e"]))):
        path = receipt_path(ctx.root, ctx.goal, tree, cmd or "")
        r = json.loads(path.read_text()) if cmd and path.is_file() else {}
        if not (r.get("tree") == tree and r.get("command") == cmd and r.get("verdict") == "PASS"):
            rows[7].append(f"no PASS {label} receipt for tree {tree[:10]}")
    rows[7] += migration_gaps(ctx, tree)
    rows[8] = review_findings(ctx)
    return rows, tree

def milestone_arg(ctx, mid):
    mid = mid or ctx.active()
    if mid is None:
        raise PlanError("every milestone is tagged")
    return mid

def cmd_done(ctx, a):
    rows, tree = done_rows(ctx, mid := milestone_arg(ctx, a.milestone))
    for n, why in rows.items():
        print(f"row {n} ok" if not why else f"row {n}: {'; '.join(why[:5])}")
    print(f"DONE {mid} on tree {tree}" if not any(rows.values()) else f"NOT DONE {mid}")
    return 1 if any(rows.values()) else 0

def launch_gaps(ctx, mid, head, tree):
    """Validate opaque local documentation; never execute, dereference or print its values."""
    def unique(pairs):
        out = {}
        for key, value in pairs:
            if key in out:
                raise ValueError("duplicate field")
            out[key] = value
        return out

    fd = None
    try:
        fd = os.open(ctx.root, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        for part in (".runs", ctx.goal):
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fd)
            os.close(fd)
            fd = child
        child = os.open(f"launch-{mid}.json", os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
        os.close(fd)
        fd = child
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            return ["evidence"]
        with os.fdopen(fd, encoding="utf-8") as fh:
            fd = None
            record = json.load(fh, object_pairs_hook=unique)
    except (OSError, ValueError, RecursionError):
        return ["evidence"]
    finally:
        if fd is not None:
            os.close(fd)
    required = ("version", "goal", "milestone", "head", "tree", "mode", "risk",
                "target", "journey", "smoke", "observe", "stop", "contain", "recover")
    if not isinstance(record, dict):
        return ["evidence"]
    if set(record) - {*required, "previous", "rehearsal"}:
        return ["fields"]
    gaps = [key for key in required if key not in record]
    for key, expected in (("version", 1), ("goal", ctx.goal), ("milestone", mid), ("head", head), ("tree", tree)):
        if key in record and (record[key] != expected or key == "version" and type(record[key]) is not int):
            gaps.append(key)
    for key, choices in (("mode", ("first", "update")), ("risk", ("ordinary", "elevated"))):
        if key in record and record[key] not in choices:
            gaps.append(key)
    strings = ["target", "journey", "smoke", "observe", "stop", "contain", "recover"]
    strings += [key for key in ("previous", "rehearsal") if key in record]
    if record.get("mode") == "update":
        strings.append("previous")
    touches = ctx.plan["meta"]["touches"]
    if record.get("risk") == "elevated" or any(t in touches for t in ("data", "auth", "external")):
        strings.append("rehearsal")
    gaps += [key for key in strings if not isinstance(record.get(key), str) or not record[key].strip()]
    return list(dict.fromkeys(gaps))

def factory_tags(root, gid, env=None):
    """Resolve only real tag refs. Revision parsing also tries lookalike branch names."""
    prefix = f"refs/tags/goal/{gid}/"
    refs = git_try(root, "for-each-ref", "--format=%(refname) %(objectname)", prefix,
                   env=env, text=True, errors="surrogateescape")
    if refs.returncode:
        raise PlanError("unreadable local tags")
    return dict(line[len(prefix):].split(" ", 1) for line in refs.stdout.split("\n") if line.startswith(prefix))

def valid_committed_plan(plan):
    """Validate the parsed plan without consulting a possibly different working copy."""
    touches = plan["meta"].get("touches")
    values = touches if isinstance(touches, list) else [touches]
    return all(v in TOUCHES for v in values) and not lint(argparse.Namespace(plan=plan))

def cmd_launch(a):
    """Assess an explicit committed candidate. Prepared means documentary completeness only."""
    if (getattr(a, "plan", None) is not None or any(
            not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", value)
            for value in (getattr(a, "goal", None), a.milestone))):
        print("goal.py: launch requires explicit safe --goal and --milestone, without --plan", file=sys.stderr)
        return 2
    saved_env = dict(os.environ)
    read_env = {k: v for k, v in saved_env.items() if not k.startswith("GIT_")}
    read_env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="", GIT_OPTIONAL_LOCKS="0",
                    GIT_CONFIG_COUNT="1", GIT_CONFIG_KEY_0="core.fsmonitor", GIT_CONFIG_VALUE_0="false")
    try:
        os.environ.clear()
        os.environ.update(read_env)
        root = Path(os.path.realpath(git(os.getcwd(), "rev-parse", "--show-toplevel")))
        head = git(root, "rev-parse", "--verify", "HEAD^{commit}")
        if (root / RUNTIME_PIN).exists() or file_at(root, head, RUNTIME_PIN) is not None:
            raise PlanError("legacy checkout")
        rel = f"docs/goals/{a.goal}/plan.md"
        obj = blob_at(root, head, rel)
        if obj is None or obj[0] not in ("100644", "100755"):
            raise PlanError("unreadable plan")
        plan = parse_plan(obj[1].decode("utf-8"))
        if (plan["meta"].get("goal") != a.goal or a.milestone not in plan["milestones"]
                or not valid_committed_plan(plan)):
            raise PlanError("malformed plan")
        tags = factory_tags(root, a.goal)
        ctx = argparse.Namespace(root=root, plan_rel=rel, plan=plan, goal=a.goal, runs=root / ".runs" / a.goal,
                                 read_only=True, tag=tags.get,
                                 plan_at=lambda rev: parse_plan(file_at(root, rev, rel) or ""))
        tree = git(root, "rev-parse", f"{head}^{{tree}}")
        gaps = launch_gaps(ctx, a.milestone, head, tree)
        rows, assessed_tree = done_rows(ctx, a.milestone)
        approved = tags.get("approved")
        if not approved or git_try(root, "merge-base", "--is-ancestor", approved, head).returncode:
            gaps.append("approval")
        parked = [t["id"] for t in plan["tasks"].values() if t["state"] == "!"]
        if parked:
            gaps.append("parked")
        if assessed_tree != tree or git(root, "rev-parse", "--verify", "HEAD^{commit}") != head:
            gaps.append("head_changed")
        failed = [n for n, why in rows.items() if why]
        incomplete = bool(failed or gaps)
        print(json.dumps({"goal": a.goal, "milestone": a.milestone, "head": head, "tree": tree,
                          "failed_rows": failed, "parked": parked, "gaps": gaps,
                          "status": "incomplete" if incomplete else "prepared", "authorized": False}))
        return int(incomplete)
    except (PlanError, MapError, RuntimeError, OSError, ValueError, AttributeError, TypeError, KeyError):
        print("goal.py: unreadable launch state", file=sys.stderr)
        return 2
    finally:
        os.environ.clear()
        os.environ.update(saved_env)

def reaches(plan, a, b) -> bool:
    """True when task a needs task b, directly or through other tasks' needs; the visited set ends a cycle."""
    seen, todo = set(), list(plan["tasks"][a]["needs"])
    while todo:
        t = todo.pop()
        if t == b:
            return True
        if t in plan["tasks"] and t not in seen:
            seen.add(t)
            todo += plan["tasks"][t]["needs"]
    return False

def task_gate(ctx, task) -> str:
    """The task's gate: line; else, with docs/goals/modules.json, `modules: a, b` for its writes; else ''."""
    if task["gate"]:
        return task["gate"]
    m = modmap.load(ctx.root)
    names = modmap.select(m, task["writes"]) if m is not None else []
    return f"modules: {', '.join(names)}" if names else ""

def lint_warnings(ctx):
    """needs that name no earlier task; same-milestone pairs whose writes overlap with no needs path
    either way; tracked files the module map does not cover; a task with neither a gate: line nor a
    derived gate when the plan gate's last check in checks.jsonl took over budget."""
    plan, order = ctx.plan, list(ctx.plan["tasks"])
    out = [f"{t['id']} needs {n}, which is not an earlier task" for t in plan["tasks"].values() for n in t["needs"]
           if n not in order or order.index(n) >= order.index(t["id"])]
    for m in plan["milestones"].values():
        ids = [t for t in order if t in m["tasks"]]
        out += [f"{a} and {b} overlap in writes and neither needs the other" for i, a in enumerate(ids)
                for b in ids[i + 1:] if overlap(plan["tasks"][a]["writes"], plan["tasks"][b]["writes"])
                and not reaches(plan, a, b) and not reaches(plan, b, a)]
    try:  # a broken map is lint's error to name; here it derives no gate and covers no file
        m = modmap.load(ctx.root)
    except MapError:
        m = None
    left = modmap.unmapped(m, git(ctx.root, "ls-files", "-z").split("\0")[:-1]) if m is not None else []
    out += [f"modules.json: {len(left)} tracked file(s) no module covers, first {left[0]}"] if left else []
    cmd = plan["meta"].get("gate")
    last = [r for r in records(ctx.runs / "checks.jsonl") if r.get("label") == "check" and r.get("command") == cmd]
    took = last[-1].get("duration_s") if cmd and last else None
    if isinstance(took, (int, float)) and took > BUDGET_S:
        out += [f"{t['id']} has no gate line and the plan gate's last check took {round(took)} s (budget {BUDGET_S} s)"
                for t in plan["tasks"].values() if not (task_gate(ctx, t) if m is not None else t["gate"])]
    return out

def cmd_lint(ctx, a):
    errs = lint(ctx)
    print("".join(f"{t['id']} reads: {', '.join(t['reads'])}\n" for t in ctx.plan["tasks"].values() if t["reads"])
          + "".join(f"lint: {e}\n" for e in errs) + "".join(f"lint: warning: {w}\n" for w in lint_warnings(ctx))
          + f"lint: {'FAIL' if errs else 'PASS'} · "
          f"{len(ctx.plan['milestones'])} milestone(s), {len(ctx.plan['tasks'])} task(s)")
    return 1 if errs else 0

def status_lines(ctx):
    active = ctx.active()
    for mid, m in ctx.plan["milestones"].items():
        state = "tagged" if rev_ok(ctx.root, ctx.tag(mid)) else "active" if mid == active else "pending"
        ticks = " ".join(f"[{ctx.plan['tasks'].get(t, {}).get('state', '?')}]{t}" for t in m["tasks"])
        yield f"{mid} {state}: {ticks}"

def cmd_status(ctx, a):
    return print(f"{ctx.goal}: {ctx.plan['meta'].get('title', '')}\n" + "\n".join(status_lines(ctx))) or 0

def ready_tasks(plan, mid):
    """(ready, blocked): the active milestone's open tasks in plan order whose needs naming a task are all
    [x], and a 'T4 needs T2 (parked)' line for each other open one."""
    ready, blocked = [], []
    names = plan["milestones"].get(mid, {}).get("tasks", [])
    for t in (t for t in plan["tasks"].values() if t["id"] in names and t["state"] == " "):
        waits = [n for n in t["needs"] if n in plan["tasks"] and plan["tasks"][n]["state"] != "x"]
        if waits:
            blocked.append(f"{t['id']} needs " + ", ".join(
                f"{n} ({'parked' if plan['tasks'][n]['state'] == '!' else 'open'})" for n in waits))
        else:
            ready.append(t)
    return ready, blocked

def cmd_portfolio(a):
    """Committed plans and exact local tags for explicit roots; execute no project commands."""
    read_env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    read_env.update(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="")

    def read_git(root, *args, check=True):
        proc = git_try(root, *args, env=read_env, text=True, errors="strict")
        if check and proc.returncode:
            raise PlanError("unreadable Git state")
        return proc.stdout.rstrip("\n")

    out = []
    for slot, supplied in enumerate(a.roots, 1):
        row = {"slot": slot, "state": "unavailable", "goals": []}
        try:
            if not supplied:
                raise PlanError("empty checkout root")
            root = Path(supplied).resolve()
            if root != Path(read_git(root, "rev-parse", "--show-toplevel")).resolve():
                raise PlanError("not a checkout root")
            head = read_git(root, "rev-parse", "--verify", "HEAD^{commit}")
            if (root / RUNTIME_PIN).exists() or read_git(root, "ls-tree", "--name-only", head, "--", RUNTIME_PIN):
                raise PlanError(MIGRATE_NOTICE)
            paths = sorted(p for p in read_git(root, "ls-tree", "-r", "-z", "--name-only", head,
                                               "--", "docs/goals").split("\0")
                           if re.fullmatch(r"docs/goals/[^/]+/plan\.md", p))
            goals = []
            for path in paths:
                entry = read_git(root, "ls-tree", "-z", head, "--", path)
                if entry.split(" ", 1)[0] not in ("100644", "100755"):
                    raise PlanError("unreadable plan")
                plan = parse_plan(read_git(root, "show", f"{head}:{path}"))
                gid = plan["meta"].get("goal")
                if (not isinstance(gid, str) or gid != Path(path).parent.name
                        or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", gid) or not plan["milestones"]
                        or any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", m) for m in plan["milestones"])
                        or not valid_committed_plan(plan)):
                    raise PlanError("malformed plan")
                tags = factory_tags(root, gid, read_env)
                mid = next((m for m in plan["milestones"] if m not in tags or not read_git(
                    root, "rev-parse", "-q", "--verify", f"{tags[m]}^{{commit}}", check=False)), None)
                if mid is None:
                    continue
                approved = tags.get("approved")
                approval = ("absent" if not approved else "divergent" if git_try(
                    root, "merge-base", "--is-ancestor", approved, head, env=read_env).returncode else "valid")
                ready, _blocked = ready_tasks(plan, mid)
                order = list(plan["tasks"])
                bad_needs = any(n not in order or order.index(n) >= order.index(t["id"])
                                for t in plan["tasks"].values() for n in t["needs"])
                open_tasks = any(plan["tasks"][t]["state"] == " " for t in plan["milestones"][mid]["tasks"])
                action = ("resolve" if approval == "divergent" or bad_needs or open_tasks and not ready else
                          "approve" if approval == "absent" else "build" if ready else "close")
                goals.append({"goal": gid, "milestone": mid, "approval": approval, "action": action,
                              "ready": [t["id"] for t in ready] if action == "build" else [],
                              "parked": [t["id"] for t in plan["tasks"].values() if t["state"] == "!"]})
            row.update(state="ok" if goals else "idle", goals=goals)
        except (PlanError, RuntimeError, OSError, ValueError, AttributeError, TypeError, KeyError):
            pass  # a failed root has no diagnostic carrying private paths or task prose
        out.append(row)
    print(json.dumps(out))
    return int(any(r["state"] == "unavailable" for r in out))

def cmd_next(ctx, a):
    ready, blocked = ready_tasks(ctx.plan, ctx.active())
    print("\n".join([f"{t['id']} — {t['title']}" + (f" · gate: {g}" if (g := task_gate(ctx, t)) else "") for t in ready]
                    or [f"no ready task: {b}" for b in blocked] or ["no open task in the active milestone"]))
    return 0 if ready else 1

def cmd_resume(ctx, a):
    outcome = " ".join(l.strip() for l in ctx.plan["sections"].get("Outcome", []) if l.strip())
    (ready, blocked), first = ready_tasks(ctx.plan, ctx.active()), re.split(r"(?<=[.!?])\s", outcome, maxsplit=1)[0]
    step = (f"{ready[0]['id']} — {ready[0]['title']}" if ready else
            "no ready task; " + "; ".join(blocked) if blocked else "close the milestone")
    head = (f"Continue goal {ctx.goal}: {ctx.plan['meta'].get('title', '')}. Read {ctx.plan_rel} and the "
            f"execution-methodology skill. Next: {step}. "
            "Per task: work inside its writes, run the gate, commit as [Tn] with its tick; park [!] with a "
            "Parked line when blocked. When `goal.py done` prints DONE, close by references/close.md.\n"
            f"Outcome: {first}\n" + "\n".join(status_lines(ctx)))
    log = ctx.runs / "progress.md"
    tail = log.read_text().splitlines()[-20:] if log.is_file() else []
    while tail and len((head + "\n" + "\n".join(tail)).split()) > 150:
        tail.pop(0)
    text = head + ("\nProgress:\n" + "\n".join(tail) if tail else "")
    print(" ".join(text.split(" ")[:150]) if len(text.split()) > 150 else text)
    return 0

def html_blocks(text):
    """Each blank-line-separated block of text as an escaped <p>, its `- ` lines (and their indented
    continuations) as <li>; no Markdown beyond that."""
    out = []
    for block in re.split(r"\n\s*\n", (text or "").strip()):
        para, items = [], []
        for line in block.splitlines():
            if line.strip().startswith("- "):
                items.append(line.strip()[2:])
            elif items and line[:1].isspace():
                items[-1] += " " + line.strip()
            else:
                para.append(line.strip())
        out += [f"<p>{html.escape(' '.join(para))}</p>"] if para else []
        out += ["<ul>" + "".join(f"<li>{html.escape(i)}</li>" for i in items) + "</ul>"] if items else []
    return out

def approval_page(ctx):
    """.runs/<id>/approval.html from the working tree: the spec, the design's Structure and Interfaces,
    the task table, touches and protected, and the Parked - Q: lines."""
    plan, goal_dir, e = ctx.plan, ctx.root / Path(ctx.plan_rel).parent, html.escape
    read = lambda name: (goal_dir / name).read_text() if (goal_dir / name).is_file() else ""  # noqa: E731
    design = read("design.md")
    bodies, tid = {}, None  # a task's prose: the lines under its header that are not fields
    for line in plan["sections"].get("Tasks", []):
        tid = m.group(2) if (m := TASK_RE.match(line)) else tid
        if tid and not m and not FIELD_RE.match(line):
            bodies.setdefault(tid, []).append(line)
    rows = []
    for t in plan["tasks"].values():  # the test the prose names (a file's stem is not a name), else its files
        prose = " ".join(bodies.get(t["id"], []))
        named = re.search(r"(?<=::)test_\w+", prose) or re.search(r"\btest_\w+\b(?!\.py)", prose)
        shown = named.group(0) if named else ", ".join(t["tests-may-change"]) or "—"
        rows.append(f"<tr><td>{e(t['id'] + ' ' + t['title'])}</td><td>{e(', '.join(t['writes']))}</td>"
                    f"<td>{e(', '.join(t['reads']))}</td><td>{e(task_gate(ctx, t) or 'plan gate')}</td><td>{e(shown)}</td></tr>")
    meta = lambda k: ", ".join(map(str, v)) if isinstance(v := plan["meta"].get(k), list) else str(v or "none")  # noqa: E731
    questions = [l.strip()[2:] for l in plan["parked"] if l.strip().startswith("- Q:")]
    out = ["<!doctype html>", '<html><head><meta charset="utf-8">',
           "<style>body{font:15px/1.5 system-ui,sans-serif;max-width:60rem;margin:2rem auto;padding:0 1rem}"
           "table{border-collapse:collapse;width:100%}"
           "th,td{border:1px solid #999;padding:.3rem .5rem;text-align:left;vertical-align:top}</style>",
           f"<title>{e(ctx.goal)} approval</title></head><body>",
           f"<h1>{e(ctx.goal)}: {e(str(plan['meta'].get('title', '')))}</h1>", "<h2>spec.md</h2>",
           *(html_blocks(read("spec.md")) or ["<p>none</p>"])]
    for name in ("Structure", "Interfaces"):  # protected_text returns the whole file for an absent heading
        if re.search(rf"^## {name}\s*$", design, re.M):
            out += [f"<h2>design.md: {name}</h2>",
                    *html_blocks(re.sub(r"^## .*\n?", "", protected_text(design, slug(name)), count=1))]
    out += ["<h2>Tasks</h2>", "<table><tr><th>Task</th><th>Writes</th><th>Reads</th><th>Gate</th><th>Named test</th></tr>",
            *rows, "</table>"]
    if plan["meta"].get("full_gate") == "modules":  # the founder compares each module with the replaced command
        m = modmap.load(ctx.root) or {}
        out += ["<h2>Full gate</h2>", "<p>Check that every non-test check the replaced command runs is run by a module.</p>",
                f"<table><caption>{e(str(m.get('replaces') or 'none'))}</caption>"
                "<tr><th>Module</th><th>Command</th><th>Runs</th></tr>",
                *[f"<tr><td>{e(n)}</td><td>{e(str(s.get('test') or ''))}</td>"
                  f"<td>{'non-test checks' if s.get('count') == 'none' else 'tests'}</td></tr>"
                  for n, s in (m.get("modules") or {}).items()], "</table>"]
    out += [f"<p>touches: {e(meta('touches'))}</p>", f"<p>protected: {e(meta('protected'))}</p>",
            "<h2>Test migrations</h2>",
            "<pre>" + e("\n".join(migration_lines(ctx, git(ctx.root, "rev-parse", "-q", "--verify",
                                                         "HEAD^{tree}", check=False)))) + "</pre>",
            "<h2>Questions</h2>", "<ul>" + "".join(f"<li>{e(q)}</li>" for q in questions or ["none"]) + "</ul>",
            "</body></html>"]
    ctx.runs.mkdir(parents=True, exist_ok=True)
    path = ctx.runs / "approval.html"
    path.write_text("\n".join(out) + "\n")
    print(path)
    return 0

def cause_counts(text):
    """The cause: tags on the closure lines of closed BLOCKING findings only."""
    blocking = set(re.findall(r"^\s*- \[x\] BLOCKING (R\d+)\b", text, re.M))
    tags = Counter(c for rid, c in re.findall(r"^\s*- \[x\] (R\d+) (?:resolved|removed)-by .*\bcause: (\w+)",
                                             text, re.M) if rid in blocking)
    return f"cause: context {tags['context']}, logic {tags['logic']}, spec {tags['spec']}"

def cmd_packet(ctx, a):
    if a.approval:
        return approval_page(ctx)
    rows, tree = done_rows(ctx, mid := milestone_arg(ctx, a.milestone))
    approved, plan = ctx.tag("approved"), ctx.plan_at("HEAD")
    stat = git(ctx.root, "diff", "--stat", f"{approved}..HEAD", check=False)
    widen = [c for c in git(ctx.root, "log", "--format=%h %s", f"{approved}..HEAD", "--", ctx.plan_rel,
                            check=False).splitlines() if c.split(" ", 1)[1].startswith(f"{ctx.goal}:")]
    fields = [f"{c[:10]} {w}" for c in git(ctx.root, "rev-list", "--reverse", f"{approved}..HEAD", "--",
                                           ctx.plan_rel, check=False).split()
              if file_at(ctx.root, f"{c}^", ctx.plan_rel) for w in widenings(ctx.plan_at(f"{c}^"), ctx.plan_at(c))]
    receipts = sorted(p.name for p in (ctx.runs / "receipts").glob(f"{tree}-*.json"))
    retried = []  # every module receipt of the goal that spent its retry, with both runs' load readings
    for p in sorted((ctx.runs / "receipts").glob("*.json")):
        r = json.loads(p.read_text())
        if isinstance(r, dict) and r.get("module") and isinstance(f := r.get("retry_of"), dict):
            sup = r.get("superseded")  # a retry's PASS that a later failing check superseded
            run = sup if isinstance(sup, dict) and isinstance(sup.get("retry_of"), dict) else r
            retried.append(f"{r['module']}: failed {f.get('started_at')} (load {f.get('load_before')}/"
                           f"{f.get('load_peak')} on {f.get('cpus')} cpus), retry {run.get('verdict')} "
                           f"(load {run.get('load_before')}/{run.get('load_peak')})"
                           + (f", later check {r.get('verdict')} (load {r.get('load_before')}/"
                              f"{r.get('load_peak')})" if run is not r else ""))
    reran = []  # every receipt on HEAD's tree completed by rerunning only its failed tests
    for p in sorted((ctx.runs / "receipts").glob(f"{tree}-*.json")):
        r = json.loads(p.read_text())
        rf = r.get("rerun_failed") if isinstance(r, dict) else None
        if isinstance(rf, dict) and rf.get("attempts"):
            reran.append(f"{r.get('name')}: {r.get('verdict')}, full run {r.get('executed')} run / {r.get('failed')} "
                         f"failed (load {r.get('load_before')}/{r.get('load_peak')} on {r.get('cpus')} cpus); "
                         f"failed tests {', '.join(rf.get('failures', []))}")
            reran += [f"  attempt {i}: {a.get('verdict')} · {a.get('command')} · cause: {a.get('cause')} "
                      f"(load {a.get('load_before')}/{a.get('load_peak')})" for i, a in enumerate(rf["attempts"], 1)]
    review = ctx.runs / "review.md"
    found = [l.strip() for l in (review.read_text().splitlines() if review.is_file() else [])
             if re.match(r"^\s*- \[[ x]\] ", l)]
    reviewed = merge_reviewed(ctx, review.read_text()) if review.is_file() else None
    fixes = [line for path, verdict in (fix_reviews(ctx, reviewed) if reviewed else [])
             for line in (f"{path.name}: {verdict}", *(l.strip() for l in path.read_text(errors="replace").splitlines()
                                                       if re.match(r"^\s*- \[[ x]\] ", l)))]
    out = [f"{ctx.goal}: {'DONE' if not any(rows.values()) else 'NOT DONE'} {mid} on tree {tree}", "",
           "Outcome:", *[l for l in plan["sections"].get("Outcome", []) if l.strip()], "",
           f"Diff {approved}..HEAD:", stat, "", "Done:",
           *[f"row {n} ok" if not w else f"row {n}: {'; '.join(w[:3])}" for n, w in rows.items()], "",
           "Receipts:", *(receipts or ["none"]), "", "Retried modules:", *(retried or ["none"]), "",
           "Reran failed tests:", *(reran or ["none"]), "",
           "Test migrations:", *migration_lines(ctx, tree), "",
           "Review findings:", *(found or ["none"]),
           cause_counts(review.read_text() if review.is_file() else ""), "",
           "Fix reviews:", *(fixes or ["none"]), "",
           "Decisions:", *plan["decisions"], "", "Parked:", *(plan["parked"] or ["none"]), "",
           "Reads:", *([f"{t['id']} reads: {', '.join(t['reads'])}" for t in plan["tasks"].values() if t["reads"]]
                       or ["none"]), "",
           "Widenings (writes, tests-may-change and reads):", *(fields or ["none"]), "",
           "Plan-only commits (widenings, ticks, decisions):", *(widen or ["none"]), "",
           "Cost:", *cost_lines(ctx)]
    ctx.runs.mkdir(parents=True, exist_ok=True)
    (ctx.runs / "packet.md").write_text("\n".join(out) + "\n")
    print("\n".join(out))
    return 0

def cost_summary(ctx, since=None):
    ref = since or f"refs/tags/{ctx.tag('approved')}"
    start = usage.when(git(ctx.root, "log", "-1", "--format=%cI", "--end-of-options", ref, "--", check=False))
    return usage.summary(ctx.root, start)

def cost_lines(ctx, since=None):
    """One line per harness: tokens in this repository's transcripts since the ref's commit time."""
    return [f"{name}: input {got['input_tokens']} output {got['output_tokens']} ({got['transcripts']} transcripts)"
            if got["transcripts"] is not None else f"{name}: unknown"
            for name, got in cost_summary(ctx, since).items()]

def cmd_cost(ctx, a):
    if a.json:
        print(json.dumps(cost_summary(ctx, a.since)))
    else:
        print("\n".join(cost_lines(ctx, a.since)))
    return 0

def git_try(cwd, *args, **kw):
    """git whose non-zero exit is a decision, not an error: the CompletedProcess (bytes unless text=True)."""
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, **kw)

def last_line(text):
    lines = [l.strip() for l in (text or "").splitlines() if l.strip()]
    return lines[-1] if lines else ""

def now():
    return datetime.now().astimezone().isoformat(timespec="seconds")

def contains(path, cwd):
    return cwd == Path(path) or Path(path) in cwd.parents

def worktree_record(ctx):
    """<main>/.runs/<id>/worktrees.jsonl: one record for every checkout of the repository (Interface 3)."""
    common = git(ctx.root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(os.path.realpath(common)).parent / ".runs" / ctx.goal / "worktrees.jsonl"

def append_record(path, row):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row) + "\n")

def file_type(path):
    try:
        return stat.S_IFMT(path.lstat().st_mode)
    except FileNotFoundError:
        return None

def worktree_admin(common, path):
    """Find the one Git registration that points back to the requested checkout."""
    registrations = common / "worktrees"
    if file_type(registrations) != stat.S_IFDIR:
        return None
    matches = []
    for admin in registrations.iterdir():
        pointer = admin / "gitdir"
        if file_type(admin) == stat.S_IFDIR and file_type(pointer) == stat.S_IFREG:
            dest = Path(os.fsdecode(pointer.read_bytes().removesuffix(b"\n")))
            if (admin / dest).resolve() == path / ".git":
                matches.append(admin)
    return matches[0] if len(matches) == 1 else None

def ownership_marker(admin, goal, row):
    """Git discards this private marker with the registration. Bind it to the goal and full own row."""
    digest = cmd_hash(json.dumps([goal, row], sort_keys=True))
    return admin / f"factory-own-{digest}"

def cmd_own(ctx, a):
    path, cwd = os.path.realpath(a.path), Path(os.path.realpath(os.getcwd()))
    wt = next((w for w in worktrees(ctx.root)[1:] if w["path"] == path and not contains(path, cwd)), None)
    if wt is None:
        raise PlanError(f"{path} is not a linked worktree of this repository")
    record = worktree_record(ctx)
    if not any(r.get("path") == path and "at" in r for r in records(record)):  # a path keeps its first entry
        common = Path(git(ctx.root, "rev-parse", "--path-format=absolute", "--git-common-dir")).resolve()
        admin = worktree_admin(common, Path(path))
        if admin is None:
            raise PlanError("missing or ambiguous worktree registration")
        row = {"path": path, "branch": wt["branch"], "head": wt["head"], "at": now()}
        ownership_marker(admin, ctx.goal, row).touch(mode=0o600, exist_ok=False)
        append_record(record, row)
    print(f"own: {path} ({wt['branch'] or 'detached'})")
    return 0

def worktree_verdict(w, here, base, inner=False):
    """(reason, remove) by the first of Interface 5's nine rules that holds for listed worktree w, with
    a tenth after `locked`: inner, another listed worktree inside w, which a forced removal would delete."""
    wt = w["path"]
    if here:
        return "in use here", False
    if w["locked"]:
        return "locked", False
    if inner:
        return "holds another worktree", False
    if git_try(wt, "merge-base", "--is-ancestor", w["head"], base).returncode:
        n = git(wt, "rev-list", "--count", f"{base}..{w['head']}")
        return f"{n} commit(s) not in origin/main", False
    if any(l.startswith("160000 ") for l in git(wt, "ls-files", "-s").splitlines()):
        return "submodules", False
    if any(l.startswith("?? ") for l in git(wt, "status", "--porcelain", "--untracked-files=all").splitlines()):
        return "untracked files", False
    if git_try(wt, "diff", "--quiet", "--no-ext-diff", "--no-textconv").returncode:
        return "unstaged changes", False
    return staged_verdict(lambda *args, **kw: git_try(wt, *args, **kw), base)

def staged_verdict(run, base):
    """(reason, remove) for an index, by plumbing, which no textconv or external diff can hide a change
    from; any failed git call keeps the worktree."""
    if run("diff-index", "--cached", "--quiet", "HEAD").returncode == 0:
        return "merged", True
    staged = run("diff-index", "--cached", "-p", "--binary", "HEAD")  # bytes, fed to apply unchanged
    held = False
    if staged.returncode == 0 and staged.stdout:
        tmp = tempfile.mkdtemp()
        try:
            env = {**os.environ, "GIT_INDEX_FILE": os.path.join(tmp, "index")}
            held = (run("read-tree", base, env=env).returncode == 0
                    and run("apply", "--cached", "--check", "-R", input=staged.stdout, env=env).returncode == 0)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    return ("changes already in origin/main", True) if held else ("staged changes not in origin/main", False)

def gone_verdict(root, w, base):
    """(reason, remove) for listed worktree w whose directory is gone. Nothing is left to check but its
    HEAD and its index, which git keeps in the worktree's administrative directory; both must be in B."""
    if not w["head"] or git_try(root, "merge-base", "--is-ancestor", w["head"], base).returncode:
        n = git(root, "rev-list", "--count", f"{base}..{w['head']}", check=False) if w["head"] else ""
        return f"{n or 'unknown'} commit(s) not in origin/main", False
    common = Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"))
    want = os.path.join(w["path"], ".git")
    admin = None
    for d in (common / "worktrees").iterdir() if (common / "worktrees").is_dir() else ():
        text = (d / "gitdir").read_text() if (d / "gitdir").is_file() else ""
        if os.path.realpath(text[:-1] if text.endswith("\n") else text) == want:
            admin = d
    if admin is None:
        return "staged changes not in origin/main", False
    reason, remove = staged_verdict(lambda *args, **kw: git_try(root, "--git-dir", str(admin), *args, **kw), base)
    return ("directory gone", True) if remove else (reason, False)

def cmd_cleanup(ctx, a):
    try:
        proc = subprocess.run(["git", "fetch", "--no-tags", "--refmap=", "origin",
                               "refs/heads/main:refs/remotes/origin/main"],
                              cwd=ctx.root, capture_output=True, text=True, timeout=120)
        fatal = next((l.strip() for l in proc.stderr.splitlines() if l.startswith("fatal:")), None)
        why = (fatal or last_line(proc.stderr)) if proc.returncode else None
    except subprocess.TimeoutExpired:
        why = "timed out"
    if why is not None:
        raise PlanError(f"cleanup needs origin/main: {why}")
    base = "refs/remotes/origin/main"
    print(f"cleanup: {'apply' if a.apply else 'dry run'} for {ctx.goal} against origin/main at "
          f"{git(ctx.root, 'rev-parse', base)[:10]}")
    record, cwd = worktree_record(ctx), Path(os.path.realpath(os.getcwd()))
    entries = {}  # path -> its first own line and whether removed / branch_removed lines follow
    for r in records(record):
        if isinstance(r.get("path"), str):
            e = entries.setdefault(r["path"], {})
            if "at" in r:
                e.setdefault("own", r)
            e.update({k: True for k in ("removed", "branch_removed") if k in r})
    listed = worktrees(ctx.root)
    main_wt, listed = listed[0]["path"], {w["path"]: w for w in listed}
    current = git(ctx.root, "symbolic-ref", "-q", "--short", "HEAD", check=False)
    shown = lambda p: (Path(p).relative_to(ctx.root).as_posix()  # noqa: E731
                       if Path(p) != ctx.root and Path(p).is_relative_to(ctx.root) else p)
    did = "removed" if a.apply else "remove"
    removed, kept, failed, gone = 0, 0, False, set()  # gone: worktrees removed, or to be, in this run
    for path, e in entries.items():
        if "own" not in e or (e.get("removed") and e.get("branch_removed")):
            continue
        if not e.get("removed"):
            if path not in listed:
                print(f"gone worktree {shown(path)}")
            else:
                w, here = listed[path], path == main_wt or contains(path, cwd)
                inner = any(Path(path) in Path(p).parents for p in listed)
                reason, remove = (gone_verdict(ctx.root, w, base) if not (here or w["locked"] or inner)
                                  and (w["prunable"] or not Path(path).is_dir()) else worktree_verdict(w, here, base, inner))
                if not remove:
                    print(f"keep worktree {shown(path)}: {reason}")
                    kept += 1
                    continue
                if a.apply and (proc := git_try(ctx.root, "worktree", "remove", "--force", path, text=True)).returncode:
                    print(f"cleanup: could not remove worktree {shown(path)}: {last_line(proc.stderr)}")
                    failed = True
                    continue
                print(f"{did} worktree {shown(path)} ({reason})")
                removed += 1
            gone.add(path)
            if a.apply:
                append_record(record, {"path": path, "removed": now()})
        name = e["own"].get("branch")
        ref = f"refs/heads/{name}"
        if not name or not git(ctx.root, "rev-parse", "-q", "--verify", ref, check=False):
            if a.apply:
                append_record(record, {"path": path, "branch_removed": now()})
            continue
        if name == current:
            why = "current branch"
        elif any(w["branch"] == name for p, w in listed.items() if p not in gone):
            why = "checked out"
        elif git_try(ctx.root, "merge-base", "--is-ancestor", ref, base).returncode:
            why = f"{git(ctx.root, 'rev-list', '--count', f'{base}..{ref}')} commit(s) not in origin/main"
        else:
            why = None
        if why:
            print(f"keep branch {name}: {why}")
            kept += 1
        elif a.apply and (proc := git_try(ctx.root, "branch", "-D", name, text=True)).returncode:
            print(f"cleanup: could not remove branch {name}: {last_line(proc.stderr)}")
            failed = True
        else:
            print(f"{did} branch {name} (merged)")
            removed += 1
            if a.apply:
                append_record(record, {"path": path, "branch_removed": now()})
    print(f"cleanup: {removed} {'removed' if a.apply else 'to remove'}, {kept} kept")
    return 1 if failed else 0

def review_argv(chief, prompt, root, out):
    """The other vendor's read-only review call, with REVIEWERS' exact model and effort."""
    cli, model, effort = REVIEWERS[chief]
    if cli == "codex":  # --ignore flags keep user servers, hooks and rules out of the judge
        return ["codex", "exec", "-s", "read-only", "--ignore-user-config", "--ignore-rules", "-m", model,
                "-c", f"model_reasoning_effort={effort}", "--json", "-C", str(root), "-o", str(out), prompt]
    return ["claude", "-p", "--model", model, "--effort", effort, "--tools", "Read,Grep,Glob",
            "--permission-mode", "dontAsk", "--strict-mcp-config", "--no-session-persistence",
            "--output-format", "text", prompt]

def fix_question(ctx):
    """(reviewed, head, key): what a fix review judges now; ValueError when there is nothing to judge."""
    review = ctx.runs / "review.md"
    text = review.read_text() if review.is_file() else ""
    reviewed = merge_reviewed(ctx, text)
    if not reviewed:
        raise ValueError("the fix stage needs a merge review.md whose reviewed: is HEAD or its ancestor")
    if not pinned_reviewer(text, "merge"):
        raise ValueError("review.md lacks its one pinned merge reviewer; the fix stage follows a merge review from goal.py review")
    head = git(ctx.root, "rev-parse", "HEAD")
    if any(not l[3:].startswith(".runs/") for l in
           git(ctx.root, "status", "--porcelain", "--untracked-files=all").splitlines()):
        raise ValueError("uncommitted changes; the fix stage reviews commits")
    key, read = (content_key(ctx.root, ctx.plan_rel, reviewed, c) for c in (head, reviewed))
    if key == read:
        raise ValueError("nothing to review: HEAD holds the content the merge review read")
    return reviewed, head, key

def fix_prompt(ctx, reviewed, head, out, context):
    """Write the whole difference beside the review and name it, and what came before it, by path."""
    diff, tmp = out.with_suffix(".diff"), out.with_suffix(f".{os.getpid()}.diff")
    with open(tmp, "wb") as fh:  # the options after --full-index keep local Git settings from hiding a change
        subprocess.run(["git", "diff", "--binary", "--full-index", "--no-ext-diff", "--no-textconv", "--no-color",
                        "--ignore-submodules=none", reviewed, head], cwd=ctx.root, stdout=fh).check_returncode()
    os.replace(tmp, diff)
    commits = out.with_suffix(".commits")  # a path, like the diff: a long history cannot stop the call
    tmp.write_text(git(ctx.root, "log", "--format=%h %s", f"{reviewed}..{head}") + "\n", encoding="utf-8")
    os.replace(tmp, commits)
    touches = ctx.plan["meta"].get("touches") or []
    checklist = out.with_suffix(".checklist.md")  # a copy inside the checkout, which every reviewer may read
    if any(t in touches for t in ("data", "auth", "external")):
        shutil.copyfile(Path(__file__).resolve().parent.parent / "references" / "security-checklist.md", tmp)
        os.replace(tmp, checklist)  # whole, as the diff and the commits are: a reader never sees a partial copy
    return "\n".join([
        f"Stage: fix. Review everything that changed since the merge review, {reviewed}..{head}.", "",
        "Read each of these in full:", f"- the difference: {diff}", f"- its commits: {commits}", f"- the merge review: {ctx.runs / 'review.md'}",
        *(f"- an earlier fix review ({verdict}): {path}" for path, verdict in fix_reviews(ctx, reviewed)),
        *([f"- the security checklist; answer each of its lines: {checklist}"]
          if any(t in touches for t in ("data", "auth", "external")) else []), "",
        f"End the reviewer: line with `fix` and write exactly `reviewed: {head}`.",
        *(["", "Context from the chief, which does not change what is reviewed:", "", context] if context else [])])

def fix_report(ctx, reviewed, out, kept):
    """Print the verdict `out` holds and this merge review's blocks; exit 1 when it was there before this call."""
    verdict = fix_review(ctx, reviewed, out)[0]
    if kept:
        print(f"review: {out.name} already says {verdict} on this content; it stays", file=sys.stderr)
    else:
        print(f"review: {verdict} in {out.relative_to(ctx.root)}")
    print(f"review: {[v for _p, v in fix_reviews(ctx, reviewed)].count('BLOCK')} BLOCK on this merge review")
    return int(kept)

def publish_fix_review(ctx, reviewed, head, key, out, text):
    """Seal text and put it at `out`, unless it is not valid, HEAD moved or a valid verdict is there first."""
    import fcntl  # POSIX only, like gate.py's lock
    body = (text.rstrip("\n") + "\n").encode()
    data = body + f"sha256: {hashlib.sha256(body).hexdigest()}\n".encode()
    with open(ctx.runs / "fix-review.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        moved = git(ctx.root, "rev-parse", "HEAD") != head
        why = "HEAD moved during the review" if moved else fix_verdict(ctx, reviewed, key, data)[1]
        if why:
            print(f"review: result refused: {why}", file=sys.stderr)
            return 1
        verdict, damaged = fix_review(ctx, reviewed, out)
        if not verdict:
            tmp = out.with_name(f"{out.name}.{os.getpid()}.tmp")
            tmp.write_bytes(data)
            if damaged:
                n = 1
                while (aside := out.with_name(f"{out.name}.damaged-{n}")).exists():
                    n += 1
                out.rename(aside)
            os.replace(tmp, out)
        return fix_report(ctx, reviewed, out, kept=bool(verdict))

def cmd_review(ctx, a):
    identity = reviewer_identity(a.chief)
    fix = a.stage == "fix"
    packet = Path(a.packet) if a.packet else ctx.runs / f"{a.stage}-review-packet.md"
    out = ctx.runs / ("review.md" if a.stage == "merge" else f"{a.stage}-review.md")
    name = f"{a.stage}-review"
    if fix:  # one file per content; raw output and log are this process's own
        reviewed, head, key = fix_question(ctx)
        out = ctx.runs / f"fix-review-{key}.md"
        name = f"{out.stem}.{os.getpid()}"
    raw, log = ctx.runs / f"{name}.raw.md", ctx.runs / f"{name}.log"
    if not packet.is_file() and (a.packet or not fix):
        raise ValueError(f"no review packet {packet}")
    if fix and fix_review(ctx, reviewed, out)[0]:
        return fix_report(ctx, reviewed, out, kept=True)
    if not fix and out.exists():
        print(f"{out.relative_to(ctx.root)} exists; move it aside before a new review", file=sys.stderr)
        return 1
    reviewer = (Path(__file__).resolve().parent.parent / "agents" / "reviewer.md").read_text(encoding="utf-8")
    asked = packet.read_text(encoding="utf-8") if packet.is_file() else ""
    asked = fix_prompt(ctx, reviewed, head, out, asked) if fix else asked
    prompt = reviewer.split("---\n", 2)[2].lstrip("\n") + "\n" + asked
    argv = review_argv(a.chief, prompt, ctx.root, raw)
    print(f"review: {identity}, read-only; {argv[0]} output in {log.relative_to(ctx.root)}")
    raw.unlink(missing_ok=True)
    with open(log, "w") as fh:
        proc = subprocess.run(argv, cwd=ctx.root, stdin=subprocess.DEVNULL, stdout=fh, stderr=subprocess.STDOUT)
    if argv[0] == "claude":
        shutil.copyfile(log, raw)
    text = raw.read_text(encoding="utf-8") if raw.is_file() else ""
    fenced = re.fullmatch(r"\s*```[\w-]*\n(.*?)\n```\s*", text, re.S)  # a reviewer may wrap the review in a fence
    text = fenced.group(1) + "\n" if fenced else text
    if proc.returncode or not re.search(r"^verdict: (PASS|BLOCK)\s*$", text, re.M):
        print(f"review: {argv[0]} exited {proc.returncode} without a verdict: line; see {log.relative_to(ctx.root)}",
              file=sys.stderr)
        return 1
    line = f"reviewer: {identity} (read-only), {datetime.now().date()}, {a.stage}"
    text, count = re.subn(r"^[ \t]*reviewer:.*$", line, text, flags=re.M)
    if count > 1:
        print(f"review: multiple reviewer lines; see {log.relative_to(ctx.root)}", file=sys.stderr)
        return 1
    if not count:
        text = f"{line}\n{text}"
    if fix:
        span = f"range: {reviewed}..{head}"
        text = text if span in text.splitlines() else text.replace(line, f"{line}\n{span}", 1)
        return publish_fix_review(ctx, reviewed, head, key, out, text)
    out.write_text(text, encoding="utf-8")
    verdict = re.search(r"^verdict: (\w+)", text, re.M).group(1)
    print(f"review: {verdict} in {out.relative_to(ctx.root)}")
    return 0

def main(argv=None):
    common = argparse.ArgumentParser(add_help=False)
    [common.add_argument(opt, default=argparse.SUPPRESS) for opt in ("--plan", "--goal")]
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0], parents=[common])
    sub = ap.add_subparsers(dest="action", required=True)
    for name in ("lint", "status", "next", "resume", "packet", "done", "migration-proofs", "cost", "own", "cleanup", "review", "launch"):
        p = sub.add_parser(name, parents=[common])
        if name == "own":
            p.add_argument("path", help="a linked worktree to record in .runs/<id>/worktrees.jsonl")
        if name == "cleanup":
            p.add_argument("--apply", action="store_true", help="remove what the dry run lists")
        if name in ("done", "packet", "launch"):
            p.add_argument("--milestone")
        if name == "packet":
            p.add_argument("--approval", action="store_true", help="write .runs/<id>/approval.html instead")
        if name == "review":
            p.add_argument("--chief", required=True, choices=sorted(REVIEWERS), help="this session's harness")
            p.add_argument("--stage", required=True, choices=REVIEW_STAGES)
            p.add_argument("--packet", help="default .runs/<id>/<stage>-review-packet.md, optional for fix")
        if name == "cost":
            p.add_argument("--json", action="store_true", help="emit repository usage as JSON")
            p.add_argument("--since", help="git ref whose commit time starts the sum (default goal/<id>/approved)")
    p = sub.add_parser("portfolio")
    p.add_argument("roots", nargs="+", metavar="ROOT", help="explicit trusted checkout roots")
    a = ap.parse_args(argv)
    if a.action == "portfolio":
        return cmd_portfolio(a)
    if a.action == "launch":
        return cmd_launch(a)
    try:
        ctx = find_ctx(getattr(a, "plan", None), getattr(a, "goal", None))
        return globals()["cmd_" + a.action.replace("-", "_")](ctx, a)
    except (PlanError, MapError, RuntimeError, OSError, ValueError) as exc:
        message = "unreadable cost context" if a.action == "cost" else str(exc)
        print(f"goal.py: {message}", file=sys.stderr)
        return 2

if __name__ == "__main__":
    sys.exit(main())
