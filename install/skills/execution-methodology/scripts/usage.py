"""Read local harness transcripts and publish only repository-wide token totals."""
from __future__ import annotations

import json
import os
import re
from datetime import datetime
from functools import lru_cache
from pathlib import Path

from gate import git

INPUT, CACHED, OUTPUT, REASONING = METRICS = (
    "input_tokens", "cached_input_tokens", "output_tokens", "reasoning_output_tokens")
SUBSETS = {CACHED: INPUT, REASONING: OUTPUT}


def when(stamp):
    """An ISO-8601 time (git %cI, or a transcript's `...Z`) as an aware datetime; None when unreadable."""
    if not isinstance(stamp, str):
        return None
    try:
        t = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else None

def records(path):
    """The JSON objects of one .jsonl transcript; unreadable lines and files are skipped."""
    try:
        if not Path(path).is_file():
            return
        with open(path, "rb") as f:
            for line in f:
                try:
                    r = json.loads(line)
                except (ValueError, RecursionError):
                    continue
                if isinstance(r, dict):
                    yield r
    except OSError:
        return

def worktrees(root):
    """[{path, head, branch, locked, prunable}] from `git worktree list --porcelain -z`, the main worktree
    first; NUL-separated, so a path holding a newline stays whole."""
    out = []
    for line in git(root, "worktree", "list", "--porcelain", "-z").split("\0"):
        key, _, val = line.partition(" ")
        if key == "worktree":
            out.append({"path": os.path.realpath(val), "head": None, "branch": None, "locked": False,
                        "prunable": False})
        elif out and key == "prunable":
            out[-1]["prunable"] = True
        elif out and key == "HEAD":
            out[-1]["head"] = val
        elif out and key == "branch":
            out[-1]["branch"] = val.removeprefix("refs/heads/")
        elif out and key == "locked":
            out[-1]["locked"] = True
    return out

def obj(value):
    return value if isinstance(value, dict) else {}


def token(value):
    return value if type(value) is int and value >= 0 else None


def token_values(raw):
    """Validate Codex usage, including optional cached and reasoning subsets."""
    values = {key: token(raw.get(key)) for key in METRICS}
    if values[INPUT] is None or values[OUTPUT] is None:
        return None
    for subset, parent in SUBSETS.items():
        if values[parent] == 0:
            values[subset] = 0
        elif values[subset] is not None and values[subset] > values[parent]:
            values[subset] = None
    return values


def add_tokens(total, values):
    for key, value in values.items():
        total[key] = None if total[key] is None or value is None else total[key] + value


def token_report(values, files):
    """Null means unavailable. Cached input and reasoning are subsets of input and output."""
    i, c, o = (values[key] for key in (INPUT, CACHED, OUTPUT))
    return {
        **(values if files else dict.fromkeys(METRICS)),
        "gross_tokens": i + o if files else None,
        "uncached_tokens": i - c + o if files and c is not None else None,
        "transcripts": files or None,
    }


def claude_usage(home, roots, owns, start):
    def slug(path):
        return re.sub(r"[^A-Za-z0-9]", "-", str(path))

    projects = home / ".claude" / "projects"
    slugs = {slug(root) for root in roots}
    prefixes = tuple(name + "-" for name in slugs)
    # A sibling like app-tools shares the slug of app/tools. Without cwd, neither
    # that slug nor its descendants can identify which repository owns the row.
    siblings = set()
    for parent in {root.parent for root in roots}:
        for sibling in parent.glob("*"):
            if sibling in roots:
                continue
            name = slug(sibling)
            if name.startswith(prefixes) and os.path.lexists(sibling / ".git"):
                siblings.add(name)
    total, messages, files = dict.fromkeys(METRICS, 0), {}, 0
    for directory in sorted(projects.glob("*")):
        if directory.name not in slugs and not directory.name.startswith(prefixes):
            continue
        ambiguous = any(directory.name == name or directory.name.startswith(name + "-") for name in siblings)
        for path in directory.rglob("*.jsonl"):
            hit = False
            for row in records(path):
                stamp = when(row.get("timestamp"))
                if row.get("type") != "assistant" or stamp is None or stamp < start:
                    continue
                if "cwd" in row:
                    if not owns(row["cwd"]):
                        continue
                elif ambiguous:
                    continue
                message = obj(row.get("message"))
                raw = obj(message.get("usage"))
                base, output = token(raw.get(INPUT)), token(raw.get(OUTPUT))
                created = token(raw.get("cache_creation_input_tokens", 0))
                cached = token(raw.get("cache_read_input_tokens", 0))
                ident = message.get("id")
                if None in (base, output, created, cached) or (ident is not None and not isinstance(ident, str)):
                    continue
                values = {INPUT: base + created + cached, CACHED: cached, OUTPUT: output, REASONING: None}
                if ident:
                    if ident not in messages or stamp >= messages[ident][0]:
                        messages[ident] = stamp, values
                else:
                    add_tokens(total, values)
                hit = True
            files += hit
    for _, values in messages.values():
        add_tokens(total, values)
    return token_report(total, files)


def codex_response(event, payload, info):
    """Read explicitly identified completions, including a token event carrying its response ID."""
    if event == "token_usage_record":
        ident = payload.get("response_id")
        values = payload.get("usage")
    elif event == "token_count":
        ident = payload.get("response_id", info.get("response_id"))
        values = info.get("last_token_usage")
    else:
        return None, None
    if not isinstance(ident, str) or not ident:
        return None, None
    return ident, token_values(obj(values))


def residual(total, previous, covered):
    """Keep positive counter growth left after responses observed in this counter interval."""
    growth = {}
    for key in (INPUT, OUTPUT):
        growth[key] = max(0, total[key] - previous[key] - covered[key])
    for key, parent in SUBSETS.items():
        if not growth[parent]:
            growth[key] = 0
        elif None in (total[key], previous[key], covered[key]):
            growth[key] = None
        else:
            value = max(0, total[key] - previous[key] - covered[key])
            growth[key] = value if value <= growth[parent] else None
    return growth


def auto_review(*sources):
    return any(source.get(key) == "codex-auto-review" for source in sources for key in ("originator", "source"))


def codex_usage(home, owns, start):
    total, reviews = dict.fromkeys(METRICS, 0), dict.fromkeys(METRICS, 0)
    files = review_files = 0
    responses = {}
    for path in sorted((home / "sessions").rglob("*.jsonl")):
        # Reopen after finding metadata so rows before it can count without buffering the transcript.
        meta = next((p for row in records(path) if row.get("type") == "session_meta"
                     and isinstance((p := obj(row.get("payload"))).get("cwd"), str)
                     and os.path.isabs(p["cwd"]) and "\0" not in p["cwd"]), {})
        if not owns(meta.get("cwd")):
            continue
        is_review = auto_review(meta)
        previous, covered = dict.fromkeys(METRICS, 0), dict.fromkeys(METRICS, 0)
        legacy = dict.fromkeys(METRICS, 0)
        pending = None
        # Each transcript has its own counters. A copied response can cover growth
        # once in each file, even though its usage is summed just once across files.
        file_ids = set()
        hit = review_hit = False
        for row in records(path):
            stamp = when(row.get("timestamp"))
            if stamp is None:
                continue
            inside = stamp >= start
            payload = obj(row.get("payload"))
            event = payload.get("type") if row.get("type") == "event_msg" else row.get("type")
            info = obj(payload.get("info"))
            current = token_values(obj(info.get("total_token_usage"))) if event == "token_count" else None
            repeated = current is not None and current == previous
            ident, values = codex_response(event, payload, info)
            if values is not None:
                review = is_review or payload.get("model") == "codex-auto-review"
                prior = responses.get(ident)
                if prior is None or stamp < prior[0]:
                    responses[ident] = stamp, values, review or bool(prior and prior[2])
                elif review and not prior[2]:
                    responses[ident] = prior[0], prior[1], True
                hit |= inside
                review_hit |= inside and review
            if current is not None:
                hit |= inside
                review_hit |= inside and is_review
            new_response = values is not None and ident not in file_ids
            if repeated or (current is None and not new_response):
                continue
            if new_response:
                file_ids.add(ident)
                # A matching response can be written just after its counter. Only
                # compare the next response, using the fields known on both rows.
                if current is None and pending is not None and all(
                        pending[k] is None or values[k] is None or pending[k] == values[k] for k in METRICS):
                    pending = None
                else:
                    add_tokens(covered, values)
            if pending is not None:
                add_tokens(legacy, pending)
                pending = None
            if current is None:
                continue
            pending = residual(current, previous, covered) if inside else None
            previous = current
            covered = dict.fromkeys(METRICS, 0)
        if pending is not None:
            add_tokens(legacy, pending)
        add_tokens(total, legacy)
        if is_review:
            add_tokens(reviews, legacy)
        files += hit
        review_files += review_hit
    for stamp, values, review in responses.values():
        if stamp >= start:
            add_tokens(total, values)
            if review:
                add_tokens(reviews, values)
    return {**token_report(total, files), "auto_review": token_report(reviews, review_files) if review_files else None}


def summary(root: Path, start: datetime | None) -> dict:
    """Return Claude and Codex token counts from the inclusive, timezone-aware start.

    Each harness includes its transcript count and an auto_review subset when identified.
    Gross is input plus output. Uncached removes cached input from gross.
    """
    empty = {**token_report(dict.fromkeys(METRICS, 0), 0), "auto_review": None}
    if start is None:
        return {"claude": empty, "codex": empty.copy()}
    try:
        roots = {Path(worktree["path"]) for worktree in worktrees(root)}
    except (RuntimeError, OSError):
        return {"claude": empty, "codex": empty.copy()}

    @lru_cache(maxsize=1024)
    def matches_cwd(cwd):
        path = Path(os.path.realpath(cwd))
        for parent in (path, *path.parents):
            if parent in roots:
                return True
            if os.path.lexists(parent / ".git"):
                return False  # A nested independent repository has its own transcripts.
        return False

    def owns(cwd):
        if not isinstance(cwd, str) or not os.path.isabs(cwd) or "\0" in cwd:
            return False
        try:
            return matches_cwd(cwd)
        except (OSError, ValueError):
            return False

    home = Path.home()
    codex = Path(os.environ.get("CODEX_HOME") or home / ".codex")
    return {"claude": {**claude_usage(home, roots, owns, start), "auto_review": None},
            "codex": codex_usage(codex, owns, start)}
