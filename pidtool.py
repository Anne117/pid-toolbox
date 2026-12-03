#!/usr/bin/env python3
"""pidtool — small utilities for P&ID CSV graphs.

Commands:
  graph  render a DOT file (and SVG/PNG when Graphviz is installed)
  mock   generate a synthetic P&ID for tests and demos
  stats  counts by kind, components, degrees, isolated nodes
  check  structural findings with a non-zero exit code on problems

CSV format: tag,kind,src,dst
"""
from __future__ import annotations

import argparse
import csv
import random
import shutil
import subprocess
import sys
from collections import Counter, defaultdict, deque
from pathlib import Path

KINDS = {"sensor", "controller", "valve", "pump", "pipe", "other"}
COLORS = {
    "pump": "#3b5bdb", "valve": "#2b8a3e", "sensor": "#d9480f",
    "controller": "#7048e8", "pipe": "#868e96", "other": "#495057",
}


def norm(v: str) -> str:
    return " ".join((v or "").split())


def read_pid(path: Path) -> tuple[dict[str, str], list[tuple[str, str]]]:
    nodes: dict[str, str] = {}
    edges: list[tuple[str, str]] = []
    with path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        need = {"tag", "kind", "src", "dst"}
        missing = need - set(reader.fieldnames or [])
        if missing:
            raise ValueError(f"no columns: {', '.join(sorted(missing))}")
        for line, row in enumerate(reader, 2):
            tag, kind = norm(row["tag"]), norm(row["kind"]).lower()
            if tag:
                if kind not in KINDS:
                    raise ValueError(f"line {line}: bad kind {kind!r}")
                nodes[tag] = kind
            src, dst = norm(row["src"]), norm(row["dst"])
            if src or dst:
                if not (src and dst):
                    raise ValueError(f"line {line}: edge needs src and dst")
                edges.append((src, dst))
    return nodes, edges


def to_dot(nodes: dict[str, str], edges: list[tuple[str, str]], title: str) -> str:
    out = [f'digraph "{title}" {{', '  rankdir=LR;', '  node [shape=box, style="rounded,filled",',
           '        fontname="Helvetica", fillcolor="#f1f3f5", color="#adb5bd"];',
           '  edge [color="#868e96"];']
    for tag, kind in nodes.items():
        out.append(f'  "{tag}" [label="{tag}\\n({kind})", color="{COLORS[kind]}"];')
    for s, d in edges:
        out.append(f'  "{s}" -> "{d}";')
    out.append("}")
    return "\n".join(out)


def cmd_graph(args) -> int:
    nodes, edges = read_pid(args.pid)
    dot = to_dot(nodes, edges, args.pid.stem)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(dot, encoding="utf-8")
    print(f"wrote {args.out}")
    if args.format in {"svg", "png"}:
        if not shutil.which("dot"):
            print("warning: graphviz not installed; DOT written, image skipped", file=sys.stderr)
            return 0
        img = args.out.with_suffix("." + args.format)
        subprocess.run(["dot", f"-T{args.format}", str(args.out), "-o", str(img)], check=True)
        print(f"wrote {img}")
    return 0


def cmd_mock(args) -> int:
    rnd = random.Random(args.seed)
    nodes: dict[str, str] = {}
    edges: list[tuple[str, str]] = []
    for i in range(1, args.loops + 1):
        p, v, t, c = f"P-{100+i}", f"V-{100+i}", f"TT-{100+i}", f"FIC-{100+i}"
        nodes[p], nodes[v], nodes[t], nodes[c] = "pump", "valve", "sensor", "controller"
        edges += [(p, v), (v, t), (t, c), (c, v)]
        if i > 1 and rnd.random() < 0.7:
            prev = f"P-{99+i}"
            edges.append((prev, p))
    if args.add_orphan:
        nodes[f"TT-{900+args.seed % 10}"] = "sensor"
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["tag", "kind", "src", "dst"])
        for tag, kind in nodes.items():
            w.writerow([tag, kind, "", ""])
        for s, d in edges:
            w.writerow(["", "", s, d])
    print(f"wrote {args.out}: {len(nodes)} nodes, {len(edges)} edges")
    return 0


def cmd_stats(args) -> int:
    nodes, edges = read_pid(args.pid)
    adj = defaultdict(set)
    for s, d in edges:
        adj[s].add(d)
        adj[d].add(s)
    comps, seen = 0, set()
    for tag in nodes:
        if tag in seen:
            continue
        comps += 1
        q = deque([tag]); seen.add(tag)
        while q:
            cur = q.popleft()
            for nb in adj[cur]:
                if nb not in seen:
                    seen.add(nb); q.append(nb)
    isolated = [t for t in nodes if not adj[t]]
    by_kind = Counter(nodes.values())
    print(f"nodes: {len(nodes)}  edges: {len(edges)}  components: {comps}")
    print("kinds: " + ", ".join(f"{k}={v}" for k, v in sorted(by_kind.items())))
    top = sorted(((len(adj[t]), t) for t in nodes), reverse=True)[:5]
    print("top degree: " + ", ".join(f"{t}({d})" for d, t in top if d))
    if isolated:
        print("isolated: " + ", ".join(isolated))
    return 0


def cmd_check(args) -> int:
    nodes, edges = read_pid(args.pid)
    problems = []
    for s, d in edges:
        if s not in nodes or d not in nodes:
            problems.append(f"dangling edge: {s} -> {d}")
        if s == d:
            problems.append(f"self-loop: {s}")
    adj = defaultdict(list)
    for s, d in edges:
        adj[s].append(d)
    for t, kind in nodes.items():
        if kind != "controller":
            continue
        q, seen, reach = deque(adj[t]), set(), set()
        while q:
            cur = q.popleft()
            if cur in seen:
                continue
            seen.add(cur); reach.add(cur); q.extend(adj[cur])
        if not any(nodes.get(x) == "sensor" for x in reach):
            problems.append(f"loop without sensor: {t}")
        if not any(nodes.get(x) in {"valve", "pump"} for x in reach):
            problems.append(f"loop without actuator: {t}")
    for p in problems:
        print(f"FAIL {p}")
    if not problems:
        print(f"OK {len(nodes)} nodes, {len(edges)} edges")
    return 0 if not problems else 1


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="pidtool", description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("graph", help="render DOT (and SVG/PNG with Graphviz)")
    g.add_argument("pid", type=Path)
    g.add_argument("-o", "--out", type=Path, default=Path("graph.dot"))
    g.add_argument("--format", choices=["dot", "svg", "png"], default="dot")
    g.set_defaults(fn=cmd_graph)

    m = sub.add_parser("mock", help="generate a synthetic P&ID")
    m.add_argument("-o", "--out", type=Path, default=Path("mock.csv"))
    m.add_argument("--loops", type=int, default=4)
    m.add_argument("--seed", type=int, default=1)
    m.add_argument("--add-orphan", action="store_true")
    m.set_defaults(fn=cmd_mock)

    s = sub.add_parser("stats", help="graph statistics")
    s.add_argument("pid", type=Path)
    s.set_defaults(fn=cmd_stats)

    c = sub.add_parser("check", help="structural checks")
    c.add_argument("pid", type=Path)
    c.set_defaults(fn=cmd_check)
    return ap


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.fn(args)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
