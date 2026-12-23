#!/usr/bin/env python3
"""Report heavy-slot waits, check runtimes, possible repeats and repository usage."""
from __future__ import annotations

import argparse
import html
import json
import math
import os
import re
import stat
import sys
from collections import Counter
from datetime import datetime, timedelta, timezone

import gate
import usage

IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
TREE = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})")
CHECK_VERDICTS = ("PASS", "FAIL")
HISTORY_VERDICTS = (*CHECK_VERDICTS, "REFUSED", "RECORDED")
LABEL_VERDICTS = {"check": CHECK_VERDICTS, "receipt": (*CHECK_VERDICTS, "REFUSED"),
                  "rerun-failed": CHECK_VERDICTS, "baseline": ("RECORDED",), "wait": ("ADMITTED",)}


def identifier(value):
    if not IDENTIFIER.fullmatch(value):
        raise argparse.ArgumentTypeError("expected 1–64 letters, digits, underscores or hyphens, starting alphanumeric")
    return value


def open_private(path, flags):
    """Open a stable regular file without following links or blocking on special files."""
    fd = os.open(path, flags | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
    try:
        info = os.fstat(fd)
        if (not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid()
                or info.st_nlink != 1 or info.st_mode & 0o022):
            raise RuntimeError("unsafe check history")
        return fd
    except BaseException:
        os.close(fd)
        raise


def timing(values):
    known, unknown = [], 0
    for value in values:
        try:
            measured = type(value) in (int, float) and value >= 0 and math.isfinite(value)
        except OverflowError:
            measured = False
        if measured:
            known.append(value)
        else:
            unknown += 1
    known.sort()
    count = len(known)
    median = p95 = None
    if count:
        low, high = known[(count - 1) // 2], known[count // 2]
        median = low + (high - low) / 2 if low != high else low
        p95 = known[(95 * count + 99) // 100 - 1]
    return {"known": count, "unknown": unknown, "median": median, "p95": p95}


def repeats(rows, field):
    counts = Counter((row["tree"], row[field]) for row in rows if row["tree"] and row[field])
    return [{"tree": tree, "digest": digest, "count": count}
            for (tree, digest), count in sorted(counts.items()) if count > 1]


def check_records(path, start):
    """Read only this checkout's history. Missing history has no timing coverage."""
    try:
        if path.resolve(strict=True) != path:
            raise RuntimeError("check history must be inside the checkout without symlinks")
        fd = open_private(path, os.O_RDONLY)
    except FileNotFoundError:
        return False, []
    rows = []
    with os.fdopen(fd, "rb") as stream:
        for line in stream:
            try:
                row = json.loads(line)
                if not isinstance(row, dict):
                    continue
                label, verdict = row.get("label"), row.get("verdict")
                if not isinstance(label, str) or verdict not in LABEL_VERDICTS.get(label, ()):
                    continue
                stamp = usage.when(row.get("started_at")) or usage.when(row.get("finished_at"))
                if stamp is None or stamp < start:
                    continue
                tree, command = row.get("tree"), row.get("command")
                rows.append({
                    "tree": tree if isinstance(tree, str) and TREE.fullmatch(tree) else None,
                    "command_hash": gate.cmd_hash(command) if isinstance(command, str) and command.strip() else None,
                    "verdict": verdict, "run_s": row.get("duration_s"), "wait_s": row.get("wait_s"),
                })
            except (ValueError, RecursionError, OverflowError):
                continue
    return True, rows


def summarize(goal, days):
    start = datetime.now(timezone.utc) - timedelta(days=days)
    root = gate.repo_root().resolve()
    available, checks = check_records(gate.runs_dir(root) / goal / "checks.jsonl", start)
    verdicts = Counter(row["verdict"] for row in checks)
    completed_checks = [row for row in checks if row["verdict"] in CHECK_VERDICTS]
    # Only a --heavy-lock run records its wait, as its own row; other checks have no wait to count.
    return {
        "window": {"days": days, "since": start.isoformat()},
        "checkout_checks": {
            "available": available,
            "verdicts": {verdict: verdicts[verdict] for verdict in HISTORY_VERDICTS},
            "wait_s": timing(row["wait_s"] for row in checks if row["verdict"] == "ADMITTED"),
            "run_s": timing(row["run_s"] for row in completed_checks),
            "possible_duplicates": {"command": repeats(completed_checks, "command_hash")},
        },
        "repository_usage": usage.summary(root, start),
    }


def html_table(headers, rows):
    def cell(value):
        if value is None:
            return "Unknown"
        return html.escape(format(value, ",") if type(value) in (int, float) else str(value))

    head = "".join(f'<th scope="col">{cell(label)}</th>' for label in headers)
    body = []
    for label, *values in rows:
        body.append(f'<tr><th scope="row">{cell(label)}</th>'
                    + "".join(f"<td>{cell(value)}</td>" for value in values) + "</tr>")
    return ('<div class="table"><table><thead><tr>' + head + "</tr></thead><tbody>"
            + "\n".join(body) + "</tbody></table></div>")


def html_report(data):
    checks = data["checkout_checks"]
    since = datetime.fromisoformat(data["window"]["since"]).strftime("%Y-%m-%d %H:%M:%S UTC")
    verdicts = checks["verdicts"]
    check_summary = (f"{sum(verdicts.values()):,} checkout history records" if checks["available"]
                     else "checkout history unavailable")
    out = ["<!doctype html>", '<html lang="en"><head><meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width, initial-scale=1">',
           "<style>body{font:15px/1.5 system-ui,sans-serif;max-width:70rem;margin:2rem auto;padding:0 1rem}"
           "h2{margin:1.65rem 0 .3rem}p{margin:.4rem 0 .8rem}.table{overflow-x:auto}"
           "table{border-collapse:collapse;width:100%}th,td{padding:.35rem .6rem;text-align:left;"
           "vertical-align:top;border-bottom:1px solid #94a3b8;overflow-wrap:anywhere}"
           "thead{border-bottom:2px solid #64748b}</style>",
           "<title>Private verification report</title></head><body>",
           "<h1>Private verification report</h1>",
           f"<p>Since {html.escape(since)} · {data['window']['days']}-day window</p>",
           f"<p>{check_summary}</p>",
           "<p>Timing columns count observations; a wait is recorded only by a run under --heavy-lock.</p>"]
    labels = {"PASS": "passed", "FAIL": "failed", "REFUSED": "refused", "RECORDED": "baselines recorded"}
    out.append("<h2>Checks recorded in this checkout</h2>")
    if checks["available"]:
        out.append("<p>" + " · ".join(f"{count:,} {labels.get(key, key)}"
                                    for key, count in verdicts.items()) + "</p>")
    out.append(html_table(
        ("Timing", "Measured", "Unknown", "Median (s)", "95th percentile (s)"),
        ((label, *(checks[field][key] for key in ("known", "unknown", "median", "p95")))
         for label, field in (("Heavy-slot wait", "wait_s"), ("Completed check runtime", "run_s")))))

    matches = [(match["tree"], match["digest"], match["count"])
               for match in checks["possible_duplicates"]["command"]]
    out += ["<h2>Possible duplicate checks</h2>",
            "<p>Use these same-tree matches of an exact command for inspection. Keep the required check evidence.</p>",
            html_table(("Git tree", "Digest", "Runs"), matches) if matches
            else "<p>No repeated matches.</p>"]

    tokens = data["repository_usage"]
    claude, codex = tokens["claude"], tokens["codex"]
    review = codex["auto_review"] or {}
    metrics = (("Input tokens", "input_tokens"), ("Cached input tokens", "cached_input_tokens"),
               ("Output tokens", "output_tokens"), ("Reasoning output tokens", "reasoning_output_tokens"),
               ("Gross tokens", "gross_tokens"), ("Uncached input plus output tokens", "uncached_tokens"),
               ("Transcripts", "transcripts"))
    out += ["<h2>Repository usage</h2>",
            "<p>Counts cover all goals and worktrees. Codex totals include identified automatic review usage. "
            "Cached input and reasoning are subsets of input and output.</p>",
            html_table(("Measure", "Claude", "Codex", "Codex automatic review"),
                       ((label, claude[key], codex[key], review.get(key)) for label, key in metrics)),
            "</body></html>"]
    return "\n".join(out)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--goal", type=identifier, required=True)
    ap.add_argument("--days", type=int, default=7)
    ap.add_argument("--html", action="store_true", help="emit self-contained HTML instead of JSON")
    args = ap.parse_args(argv)
    if not 1 <= args.days <= 365:
        ap.error("--days must be an integer from 1 to 365")
    try:
        data = summarize(args.goal, args.days)
        print(html_report(data) if args.html else json.dumps(data, separators=(",", ":"), allow_nan=False))
    except (OSError, RuntimeError, ValueError, OverflowError):
        print("report: unable to read the checkout or check history", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
