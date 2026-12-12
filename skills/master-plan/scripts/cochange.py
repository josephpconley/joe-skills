#!/usr/bin/env python3
"""Find hidden coupling: files that frequently change in the same commit.

Usage:
  python3 cochange.py <repo> [--path SUBDIR] [--commits 500] [--top 30]
                      [--max-files 25] [--min-count 3] [--focus GLOB ...]

Prints churn hotspots (most frequently changed files) and the strongest
co-change pairs. `confidence` = together / min(changes(a), changes(b)).
Use --focus to only show pairs touching the files you plan to change.
Standard library only; requires git.
"""
from __future__ import annotations

import argparse
import fnmatch
import subprocess
import sys
from collections import Counter
from itertools import combinations


def commits(repo, n, path):
    cmd = ["git", "-C", repo, "log", f"-n{n}", "--no-merges", "--name-only",
           "--pretty=format:@@%H"]
    if path:
        cmd += ["--", path]
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0:
        sys.exit(f"git log failed: {out.stderr.strip()}")
    cur = None
    for line in out.stdout.splitlines():
        if line.startswith("@@"):
            if cur:
                yield cur
            cur = []
        elif line.strip() and cur is not None:
            cur.append(line.strip())
    if cur:
        yield cur


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo")
    ap.add_argument("--path", help="limit history to this subdirectory")
    ap.add_argument("--commits", type=int, default=500)
    ap.add_argument("--top", type=int, default=30)
    ap.add_argument("--max-files", type=int, default=25,
                    help="ignore commits touching more files than this (bulk changes)")
    ap.add_argument("--min-count", type=int, default=3)
    ap.add_argument("--focus", nargs="*", default=[], help="glob(s); only show pairs touching these")
    a = ap.parse_args()

    churn, pairs = Counter(), Counter()
    n = 0
    for files in commits(a.repo, a.commits, a.path):
        files = sorted(set(files))
        churn.update(files)
        n += 1
        if len(files) > a.max_files:
            continue
        pairs.update(combinations(files, 2))

    print(f"Analyzed {n} commits in {a.repo}" + (f" (path: {a.path})" if a.path else ""))
    print(f"\nTop churn files:")
    for f, c in churn.most_common(min(a.top, 20)):
        print(f"  {c:5}  {f}")

    def focused(x, y):
        return not a.focus or any(fnmatch.fnmatch(x, g) or fnmatch.fnmatch(y, g) for g in a.focus)

    rows = []
    for (x, y), c in pairs.items():
        if c >= a.min_count and focused(x, y):
            rows.append((c / min(churn[x], churn[y]), c, x, y))
    rows.sort(reverse=True)
    print(f"\nStrongest co-change pairs (count >= {a.min_count}):")
    print("  conf  count  file A  <->  file B")
    for conf, c, x, y in rows[:a.top]:
        print(f"  {conf:4.2f}  {c:5}  {x}  <->  {y}")
    if not rows:
        print("  (none)")


if __name__ == "__main__":
    main()
