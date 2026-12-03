"""Tests for pidtool."""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "pidtool.py"
EX = ROOT / "examples/pid.csv"


def run(*args, check=True):
    return subprocess.run([sys.executable, str(TOOL), *map(str, args)],
                          capture_output=True, text=True, check=check)


def test_check_ok():
    res = run("check", EX)
    assert res.returncode == 0
    assert "OK 4 nodes" in res.stdout


def test_check_broken(tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("tag,kind,src,dst\nP-1,pump,,\nV-1,valve,,\n,,V-1,V-1\n,,P-1,X-9\n",
                   encoding="utf-8")
    res = run("check", bad, check=False)
    assert res.returncode == 1
    assert "self-loop" in res.stdout
    assert "dangling edge" in res.stdout


def test_stats():
    res = run("stats", EX)
    assert "components: 1" in res.stdout
    assert "pump=1" in res.stdout


def test_graph(tmp_path):
    out = tmp_path / "g.dot"
    run("graph", EX, "-o", out)
    text = out.read_text(encoding="utf-8")
    assert "digraph" in text
    assert '"P-101"' in text
    assert "->" in text


def test_mock_roundtrip(tmp_path):
    out = tmp_path / "m.csv"
    run("mock", "--loops", "2", "--seed", "7", "-o", out)
    res = run("check", out)
    assert res.returncode == 0
    lines = out.read_text(encoding="utf-8").strip().splitlines()
    assert lines[0] == "tag,kind,src,dst"
    assert len(lines) > 8
