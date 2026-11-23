"""session-context's cross-clone drift warning uses the project's own clones.

The clone list was hardcoded to one project's directory names, so a core
session in any other multi-agent project never saw the warning (deva-vani
report, 2026-11-23). It also kept one machine-wide cache file, so a core
session could show another project's cached warning. The clones now come
from config agents[].clone_dir (minus core) and the cache is per project.

Each test copies the hook into a temp clone's .claude/hooks/ (the installed
layout) and runs it as a child process with HOME pointed at a temp dir
(the hook rewraps sys.stdout at import, see memory
hook-stdout-rebind-breaks-inprocess-import).

Run from repo root:
    python -m pytest tools/test_session_context_drift.py -q
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

_HERE = Path(__file__).resolve().parent
_GIT = ["git", "-c", "user.name=t", "-c", "user.email=t@example.com",
        "-c", "init.defaultBranch=master", "-c", "core.autocrlf=false"]
_OLD = 5 * 86400  # merge-base age past the 3-day threshold


def _hook_dir() -> Path:
    """The hooks dir in the package-source or the installed layout."""
    for candidate in (_HERE.parent / "hooks", _HERE.parent / ".claude" / "hooks"):
        if (candidate / "session-context.py").is_file():
            return candidate
    pytest.skip("session-context.py not found next to tools/")


def _git(cwd: Path, *args: str, when: float = 0.0) -> None:
    """Run git in cwd; `when` backdates the commit (epoch seconds)."""
    env = dict(os.environ)
    if when:
        stamp = f"{int(when)} +0000"
        env["GIT_AUTHOR_DATE"] = stamp
        env["GIT_COMMITTER_DATE"] = stamp
    subprocess.run(_GIT + list(args), cwd=cwd, env=env, check=True,
                   capture_output=True, timeout=30)


def _clone(proj: Path, name: str, agents: list, core: str) -> Path:
    """Create proj/<name> as a git repo with the config and the hook."""
    root = proj / name
    (root / ".governance").mkdir(parents=True)
    (root / ".governance" / "config.json").write_text(
        json.dumps({"agents": agents, "core_agent_name": core}), encoding="utf-8")
    hooks = root / ".claude" / "hooks"
    hooks.mkdir(parents=True)
    for fn in ("session-context.py", "_guard_common.py"):
        shutil.copy(_hook_dir() / fn, hooks / fn)
    _git(root, "init", "-q")
    return root


def _set_drift(root: Path, behind: bool) -> None:
    """Commit, then point origin/master ahead of HEAD (behind) or at it."""
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base", when=time.time() - _OLD)
    if behind:
        _git(root, "commit", "-q", "--allow-empty", "-m", "ahead")
        _git(root, "update-ref", "refs/remotes/origin/master", "HEAD")
        _git(root, "reset", "-q", "--hard", "HEAD~1")
    else:
        _git(root, "update-ref", "refs/remotes/origin/master", "HEAD")


def _project(tmp_path: Path, label: str, behind: bool) -> Path:
    """A three-agent project whose platform clone is (or is not) behind."""
    proj = tmp_path / label
    agents = [{"name": "core", "branch": "master", "clone_dir": "agent-core"},
              {"name": "platform", "branch": "feature/platform",
               "clone_dir": "agent-platform"},
              {"name": "content", "branch": "feature/content",
               "clone_dir": "agent-content"}]
    core = None
    for agent in agents:
        root = _clone(proj, agent["clone_dir"], agents, "core")
        _set_drift(root, behind and agent["name"] == "platform")
        if agent["name"] == "core":
            core = root
    return core


def _run(clone: Path, home: Path) -> str:
    """Run the clone's own session-context hook; return its stdout."""
    env = dict(os.environ)
    env["HOME"] = str(home)
    env["USERPROFILE"] = str(home)
    res = subprocess.run([sys.executable, str(clone / ".claude" / "hooks" / "session-context.py")],
                         cwd=clone, env=env, input="{}", capture_output=True,
                         encoding="utf-8", timeout=60)
    assert res.returncode == 0, res.stderr
    return res.stdout


@pytest.fixture()
def home(tmp_path: Path) -> Path:
    """An empty HOME with ~/.claude/cache, so no real cache is read."""
    path = tmp_path / "home"
    (path / ".claude" / "cache").mkdir(parents=True)
    return path


def test_core_warns_for_config_clones(tmp_path: Path, home: Path) -> None:
    core = _project(tmp_path, "proj", behind=True)
    out = _run(core, home)
    assert "[DRIFT WARN]" in out
    warn = out[out.index("[DRIFT WARN]"):]
    assert "agent-platform" in warn
    assert "agent-content" not in warn
    assert len(list((home / ".claude" / "cache").glob("drift_check_*.json"))) == 1


def test_business_clone_runs_no_drift_check(tmp_path: Path, home: Path) -> None:
    core = _project(tmp_path, "proj", behind=True)
    out = _run(core.parent / "agent-platform", home)
    assert "[DRIFT WARN]" not in out


def test_single_agent_project_ignores_old_shared_cache(tmp_path: Path,
                                                       home: Path) -> None:
    (home / ".claude" / "cache" / "drift_check.json").write_text(json.dumps(
        {"ts": time.time(), "output": "[DRIFT WARN] stale agent-trade"}),
        encoding="utf-8")
    hub = _clone(tmp_path / "hub", "governance-core",
                 [{"name": "core", "branch": "master", "clone_dir": "governance-core"}],
                 "core")
    _set_drift(hub, behind=False)
    out = _run(hub, home)
    assert "DRIFT WARN" not in out
    assert not list((home / ".claude" / "cache").glob("drift_check_*.json"))


def test_cache_is_per_project(tmp_path: Path, home: Path) -> None:
    drifted = _project(tmp_path, "a", behind=True)
    assert "[DRIFT WARN]" in _run(drifted, home)
    in_sync = _project(tmp_path, "b", behind=False)
    assert "[DRIFT WARN]" not in _run(in_sync, home)
    assert len(list((home / ".claude" / "cache").glob("drift_check_*.json"))) == 2
