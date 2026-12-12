#!/usr/bin/env python3
"""Validate a master-plan manifest (plan.json).

Checks: schema basics, unique ids, unknown references, dependency cycles,
wave ordering, wave verification gates, write-ownership overlaps within a wave
(globs expanded against the real repositories when available), acceptance-criteria
coverage, missing verification commands, missing briefs, and hotspot files
owned by mid-plan WPs.

Usage: python3 validate_plan.py path/to/plan.json [--json]
Exit code: 0 = no errors, 1 = errors found, 2 = could not load.
Standard library only.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from functools import lru_cache

GLOB_CHARS = set("*?[")
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist",
             "build", "target", ".next", ".tox", ".mypy_cache", ".pytest_cache"}
HOTSPOT_PATTERNS = [
    r"(^|/)package\.json$", r"\.lock$", r"(^|/)package-lock\.json$",
    r"(^|/)pnpm-lock\.yaml$", r"(^|/)go\.(mod|sum)$", r"(^|/)Cargo\.toml$",
    r"(^|/)pyproject\.toml$", r"(^|/)requirements[^/]*\.txt$",
    r"(^|/)CHANGELOG[^/]*$", r"(^|/)\.github/workflows/", r"(^|/)Makefile$",
    r"(^|/)(index\.[jt]sx?|__init__\.py|mod\.rs|lib\.rs)$",
    r"(^|/)(routes?|urls|router)\.[a-z]+$", r"(^|/)migrations?/",
    r"(^|/)\.env(\.[a-z]+)?$",
]


class Report:
    def __init__(self):
        self.items = []  # (level, msg)

    def error(self, msg):
        self.items.append(("ERROR", msg))

    def warn(self, msg):
        self.items.append(("WARN", msg))

    def info(self, msg):
        self.items.append(("INFO", msg))

    @property
    def errors(self):
        return [m for lvl, m in self.items if lvl == "ERROR"]


ABS_CD = re.compile(r"(?m)(?:^\s*|[;&|(]\s*|\$\s*)cd\s+[~/][^\s;&|)]*")


def has_glob(p: str) -> bool:
    return any(c in GLOB_CHARS for c in p)


def normalize(p: str) -> str:
    p = p.strip().replace("\\", "/")
    while p.startswith("./"):
        p = p[2:]
    if p.endswith("/"):
        p += "**"
    return p


@lru_cache(maxsize=None)
def glob_regex(pattern: str) -> re.Pattern:
    i, out = 0, []
    while i < len(pattern):
        c = pattern[i]
        if pattern.startswith("**/", i):
            out.append("(?:.*/)?")
            i += 3
        elif pattern.startswith("**", i):
            out.append(".*")
            i += 2
        elif c == "*":
            out.append("[^/]*")
            i += 1
        elif c == "?":
            out.append("[^/]")
            i += 1
        elif c == "[":
            j = pattern.find("]", i)
            if j == -1:
                out.append(re.escape(c))
                i += 1
            else:
                out.append(pattern[i:j + 1])
                i = j + 1
        else:
            out.append(re.escape(c))
            i += 1
    return re.compile("^" + "".join(out) + "$")


def matches(pattern: str, path: str) -> bool:
    if not has_glob(pattern):
        return pattern == path or path.startswith(pattern.rstrip("/") + "/")
    return bool(glob_regex(pattern).match(path))


@lru_cache(maxsize=None)
def repo_files(root: str) -> tuple:
    if not os.path.isdir(root):
        return tuple()
    try:
        out = subprocess.run(["git", "-C", root, "ls-files", "-co", "--exclude-standard"],
                             capture_output=True, text=True, timeout=60)
        if out.returncode == 0 and out.stdout.strip():
            return tuple(sorted(set(out.stdout.splitlines())))
    except (OSError, subprocess.SubprocessError):
        pass
    files = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        rel = os.path.relpath(dirpath, root)
        for f in filenames:
            files.append(f if rel == "." else f"{rel}/{f}".replace(os.sep, "/"))
    return tuple(sorted(files))


def expand(pattern: str, root: str | None) -> set:
    if not root:
        return set()
    return {f for f in repo_files(root) if matches(pattern, f)}


def patterns_overlap(a: str, b: str):
    """Return 'definite', 'possible', or None, ignoring the filesystem."""
    if a == b:
        return "definite"
    if not has_glob(a) and matches(b, a):
        return "definite"
    if not has_glob(b) and matches(a, b):
        return "definite"
    if has_glob(a) and has_glob(b) and segments_compatible(a.split("/"), b.split("/")):
        return "possible"
    return None


def _seg_ok(x: str, y: str) -> bool:
    if has_glob(x) and has_glob(y):
        return True
    if has_glob(x):
        return bool(glob_regex(x).match(y))
    if has_glob(y):
        return bool(glob_regex(y).match(x))
    return x == y


def segments_compatible(sa: list, sb: list) -> bool:
    """Conservative check whether two glob patterns could match a common path."""
    if not sa and not sb:
        return True
    if not sa or not sb:
        rest = sa or sb
        return all(s == "**" for s in rest)
    if sa[0] == "**":
        return segments_compatible(sa[1:], sb) or segments_compatible(sa, sb[1:])
    if sb[0] == "**":
        return segments_compatible(sa, sb[1:]) or segments_compatible(sa[1:], sb)
    return _seg_ok(sa[0], sb[0]) and segments_compatible(sa[1:], sb[1:])


def owned_entries(pkg: dict, repo_names: set):
    """Yield (repo, pattern) for every owned path."""
    default_repo = pkg.get("repo")
    for raw in pkg.get("owns", []) or []:
        repo, path = default_repo, raw
        if ":" in raw and raw.split(":", 1)[0] in repo_names:
            repo, path = raw.split(":", 1)
        yield repo, normalize(path)


def find_cycle(graph: dict):
    WHITE, GREY, BLACK = 0, 1, 2
    color = {n: WHITE for n in graph}
    stack = []

    def dfs(n):
        color[n] = GREY
        stack.append(n)
        for m in graph.get(n, []):
            if m not in color:
                continue
            if color[m] == GREY:
                return stack[stack.index(m):] + [m]
            if color[m] == WHITE:
                cyc = dfs(m)
                if cyc:
                    return cyc
        stack.pop()
        color[n] = BLACK
        return None

    for n in graph:
        if color[n] == WHITE:
            cyc = dfs(n)
            if cyc:
                return cyc
    return None


def _validate_waves(plan: dict, waves: dict, r: Report) -> dict[int, dict]:
    """Validate top-level wave verification gates and cross-check against package waves."""
    raw_waves = plan.get("waves")
    if "waves" not in plan or not isinstance(raw_waves, list) or not raw_waves:
        r.error("plan is missing top-level field 'waves' (each wave must have a focused set of tests)")
    if not isinstance(raw_waves, list):
        return {}

    wave_specs: dict[int, dict] = {}
    for idx, spec in enumerate(raw_waves):
        if not isinstance(spec, dict):
            r.error(f"waves[{idx}] must be an object")
            continue
        w = spec.get("wave")
        if not isinstance(w, int) or isinstance(w, bool) or w < 0:
            r.error(f"waves[{idx}]: 'wave' must be a non-negative integer")
            continue
        if w in wave_specs:
            r.error(f"duplicate wave entry for wave {w} in 'waves'")
            continue
        wave_specs[w] = spec

        outcome = spec.get("outcome") or spec.get("summary")
        if not isinstance(outcome, str) or not outcome.strip():
            r.warn(f"wave {w}: missing or empty 'outcome'")

        verify = spec.get("verify")
        if (not isinstance(verify, list) or not verify
                or any(not isinstance(cmd, str) or not cmd.strip() for cmd in verify)):
            r.error(f"wave {w}: missing or empty 'verify' (each wave must have a focused set of tests to verify its outcome)")

        on_pass = spec.get("on_pass")
        if on_pass is not None and on_pass != "next_wave":
            r.error(f"wave {w}: 'on_pass' must be 'next_wave' (got {on_pass!r})")
        on_fail = spec.get("on_fail")
        if on_fail is not None and on_fail not in ("raise_and_stop", "stop"):
            r.error(f"wave {w}: 'on_fail' must be 'raise_and_stop' or 'stop' (got {on_fail!r})")

    for w in sorted(waves):
        if w not in wave_specs:
            r.error(f"wave {w} (packages: {', '.join(sorted(waves[w]))}) has no entry in 'waves'")
    for w in sorted(wave_specs):
        if w not in waves:
            r.error(f"wave {w} in 'waves' has no packages assigned to it")

    return wave_specs


def validate(plan: dict, plan_dir: str) -> tuple[Report, dict]:
    r = Report()
    stats = {}
    for key in ("title", "goal", "packages"):
        if key not in plan:
            r.error(f"plan is missing top-level field '{key}'")
    pkgs = plan.get("packages") or []
    if not isinstance(pkgs, list) or not pkgs:
        r.error("'packages' must be a non-empty list")
        return r, stats

    repos = {}
    for repo in plan.get("repos") or []:
        name, path = repo.get("name"), repo.get("path")
        if not name:
            r.error(f"repo entry without name: {repo}")
            continue
        root = os.path.normpath(os.path.join(plan_dir, path)) if path else None
        if root and not os.path.isdir(root):
            r.warn(f"repo '{name}' path not found: {root} (glob expansion disabled for it)")
            root = None
        repos[name] = root
    repo_names = set(repos)

    by_id = {}
    for p in pkgs:
        pid = p.get("id")
        if not pid:
            r.error(f"package without id: {p.get('title')!r}")
            continue
        if pid in by_id:
            r.error(f"duplicate package id {pid}")
        by_id[pid] = p

    acs = {a.get("id") for a in plan.get("acceptance_criteria") or [] if a.get("id")}
    covered = set()

    # Ticket source.
    src = plan.get("source")
    key_re = re.compile(r"^[A-Z][A-Z0-9_]+-\d+$")
    if not src:
        r.warn("no 'source' object; record the Jira/Linear ticket (or type 'none')")
    else:
        stype = src.get("type")
        if stype not in ("jira", "linear", "none"):
            r.error(f"source.type must be 'jira', 'linear', or 'none' (got {stype!r})")
        elif stype != "none":
            if not key_re.match(str(src.get("key", ""))):
                r.error(f"source.key {src.get('key')!r} is not a valid ticket key (e.g. ABC-123)")
            if not src.get("url"):
                r.warn("source.url is missing")
            snap = src.get("snapshot")
            if not snap:
                r.warn("source.snapshot is missing (expected ticket.md)")
            elif not os.path.isfile(os.path.join(plan_dir, snap)):
                r.error(f"ticket snapshot not found: {snap}")
            if not any(a.get("origin") == "ticket" for a in plan.get("acceptance_criteria") or []):
                r.warn("no acceptance criteria with origin 'ticket'; quote the ticket's criteria verbatim")
    for a in plan.get("acceptance_criteria") or []:
        if a.get("origin") == "proposed":
            r.info(f"{a.get('id')} is proposed (not from ticket); confirm with the user")

    for pid, p in by_id.items():
        for f in ("title", "wave", "owns", "verify"):
            if f not in p or p[f] in (None, "", []):
                (r.error if f in ("wave", "verify") else r.warn)(f"{pid}: missing or empty '{f}'")
        if not isinstance(p.get("wave", 0), int) or p.get("wave", 0) < 0:
            r.error(f"{pid}: 'wave' must be a non-negative integer")
        repo = p.get("repo")
        if repo and repo != "*" and repo_names and repo not in repo_names:
            r.error(f"{pid}: unknown repo '{repo}'")
        for d in p.get("depends_on") or []:
            if d not in by_id:
                r.error(f"{pid}: depends on unknown package '{d}'")
            elif d == pid:
                r.error(f"{pid}: depends on itself")
        for ac in p.get("covers") or []:
            covered.add(ac)
            if acs and ac not in acs:
                r.warn(f"{pid}: covers unknown acceptance criterion '{ac}'")
        brief = p.get("brief")
        if not brief:
            r.warn(f"{pid}: no 'brief' path")
        elif not os.path.isfile(os.path.join(plan_dir, brief)):
            r.error(f"{pid}: brief file not found: {brief}")
        else:
            with open(os.path.join(plan_dir, brief), encoding="utf-8") as fh:
                abs_cd = ABS_CD.search(fh.read())
            if abs_cd:
                r.warn(f"{pid}: brief runs '{abs_cd.group(0).strip()}'; run commands from the WP worktree root, not an absolute checkout path")

    for ac in sorted(acs - covered):
        r.error(f"acceptance criterion {ac} is not covered by any package")
    if not acs:
        r.warn("no acceptance_criteria defined; traceability cannot be checked")

    graph = {pid: list(p.get("depends_on") or []) for pid, p in by_id.items()}
    cyc = find_cycle(graph)
    if cyc:
        r.error("dependency cycle: " + " -> ".join(cyc))
    else:
        for pid, p in by_id.items():
            w = p.get("wave")
            for d in graph[pid]:
                dw = by_id.get(d, {}).get("wave")
                if isinstance(w, int) and isinstance(dw, int) and dw >= w:
                    r.error(f"{pid} (wave {w}) depends on {d} (wave {dw}); dependency must be in an earlier wave")

    # Ownership overlap within a wave.
    waves = defaultdict(list)
    for pid, p in by_id.items():
        if isinstance(p.get("wave"), int):
            waves[p["wave"]].append(pid)

    wave_specs = _validate_waves(plan, waves, r)

    entries = {pid: list(owned_entries(p, repo_names)) for pid, p in by_id.items()}
    expanded = {}
    for pid, ents in entries.items():
        for repo, pat in ents:
            expanded[(pid, repo, pat)] = expand(pat, repos.get(repo))

    for w, ids in sorted(waves.items()):
        ids = sorted(ids)
        for i, a in enumerate(ids):
            for b in ids[i + 1:]:
                for ra, pa in entries[a]:
                    for rb, pb in entries[b]:
                        if ra != rb and "*" not in (ra, rb):
                            continue
                        shared = expanded[(a, ra, pa)] & expanded[(b, rb, pb)]
                        kind = patterns_overlap(pa, pb)
                        if shared:
                            sample = ", ".join(sorted(shared)[:3])
                            more = f" (+{len(shared) - 3} more)" if len(shared) > 3 else ""
                            r.error(f"wave {w}: {a} '{pa}' and {b} '{pb}' both own existing files: {sample}{more}")
                        elif kind == "definite":
                            r.error(f"wave {w}: {a} '{pa}' and {b} '{pb}' own the same path")
                        elif kind == "possible":
                            r.warn(f"wave {w}: {a} '{pa}' and {b} '{pb}' may overlap for new files; tighten globs")

    # Hotspots owned by middle-wave packages.
    if waves:
        first, last = min(waves), max(waves)
        hot = [re.compile(h) for h in HOTSPOT_PATTERNS]
        for pid, ents in entries.items():
            w = by_id[pid].get("wave")
            if w in (first, last):
                continue
            for repo, pat in ents:
                if any(h.search(pat) for h in hot):
                    r.warn(f"{pid} (wave {w}) owns hotspot '{pat}'; consider moving it to the foundation or integration WP")

    # Stats.
    depth = {}

    def longest(pid, seen=()):
        if pid in depth:
            return depth[pid]
        if pid in seen:
            return 0
        d = 1 + max((longest(x, seen + (pid,)) for x in graph.get(pid, []) if x in by_id), default=0)
        depth[pid] = d
        return d

    if not cyc:
        for pid in by_id:
            longest(pid)
    wave_gates = {}
    for w, ids in sorted(waves.items()):
        spec = wave_specs.get(w, {})
        outcome = spec.get("outcome") or spec.get("summary") or ""
        verify = spec.get("verify") if isinstance(spec.get("verify"), list) else []
        wave_gates[str(w)] = {
            "packages": sorted(ids),
            "outcome": outcome.strip() if isinstance(outcome, str) else "",
            "verify": [v for v in verify if isinstance(v, str) and v.strip()],
            "on_pass": spec.get("on_pass") or "next_wave",
            "on_fail": spec.get("on_fail") or "raise_and_stop",
        }

    stats = {
        "packages": len(by_id),
        "waves": {str(w): sorted(ids) for w, ids in sorted(waves.items())},
        "wave_gates": wave_gates,
        "max_width": max((len(v) for v in waves.values()), default=0),
        "critical_path_length": max(depth.values(), default=0),
    }
    if stats["max_width"] <= 1 and len(by_id) > 1:
        r.warn("no wave has more than one package; the plan is fully serial")
    return r, stats


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan", help="path to plan.json")
    ap.add_argument("--json", action="store_true", help="emit machine-readable output")
    args = ap.parse_args()
    try:
        with open(args.plan, encoding="utf-8") as fh:
            plan = json.load(fh)
    except (OSError, json.JSONDecodeError) as e:
        print(f"ERROR: cannot load {args.plan}: {e}", file=sys.stderr)
        sys.exit(2)
    report, stats = validate(plan, os.path.dirname(os.path.abspath(args.plan)))
    if args.json:
        print(json.dumps({"items": [{"level": l, "message": m} for l, m in report.items],
                          "stats": stats, "ok": not report.errors}, indent=2))
    else:
        for lvl, msg in report.items:
            print(f"{lvl:5} {msg}")
        if stats:
            print("\nWaves:")
            gates = stats.get("wave_gates") or {}
            for w, ids in stats["waves"].items():
                print(f"  W{w}: {len(ids)} -> {', '.join(ids)}")
                gate = gates.get(w) or {}
                if gate.get("outcome"):
                    print(f"      outcome: {gate['outcome']}")
                verify_cmds = gate.get("verify") or []
                verify_str = "; ".join(verify_cmds) if verify_cmds else "(missing)"
                print(f"      verify:  {verify_str}")
                print("      gate:    pass -> next wave; fail -> raise & stop build")
            print(f"Max parallel width: {stats['max_width']}  "
                  f"Critical path length: {stats['critical_path_length']}  "
                  f"Packages: {stats['packages']}")
        n_err = len(report.errors)
        n_warn = sum(1 for l, _ in report.items if l == "WARN")
        print(f"\nResult: {'FAIL' if n_err else 'PASS'} ({n_err} errors, {n_warn} warnings)")
    sys.exit(1 if report.errors else 0)


if __name__ == "__main__":
    main()
