"""P-0143: core pins a business agent's own execution files by content.

A business agent's role file lives only on its own branch, so P-0140's rule
("an execution file passes only as core content") failed every such file.
Core now lists approved files per agent in config `execution_file_pins`
({agent: {path: git blob id}}). The pre-commit gate and the branch audit
read the pins from the core ref, never the branch, and pass a file whose
blob equals the pin for that agent and path. Hooks, settings and nested
.claude/ are never pinnable. sync_infra's side is in test_sync_infra_check.py.
Contract: contracts/execution_files.md §2, §6.

Run from repo root:
    python -m pytest tools/test_execution_file_pins.py -q
"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

_HERE = Path(__file__).resolve().parent
_TOOL = _HERE / "check_scope.py"
_GUARD_COMMON = next(p for p in (_HERE.parent / "hooks" / "_guard_common.py",
                                 _HERE.parent / ".claude" / "hooks" / "_guard_common.py")
                     if p.is_file())
_ROLE = ".claude/agents/platform-specialist.md"
_ROLE_TEXT = "---\nname: platform-specialist\nmcpServers:\n  - playwright\n---\nv1\n"
_CFG = {
    "project_name": "proj", "core_agent_name": "core", "core_branches": ["master"],
    "upstream_branch": "origin/master", "ritual_phrase": "OK",
    "agents": [
        {"name": "core", "branch": "master", "clone_dir": "agent-core"},
        {"name": "platform", "branch": "feature/platform", "clone_dir": "agent-platform"},
        {"name": "content", "branch": "feature/content", "clone_dir": "agent-content"},
    ],
}


def _load_gc():
    spec = importlib.util.spec_from_file_location("_gc_pins_test", _GUARD_COMMON)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gc = _load_gc()
BLOB = "0123456789abcdef0123456789abcdef01234567"


# --- predicate (_guard_common) ---------------------------------------------------

def test_pins_absent_means_none() -> None:
    assert gc.execution_file_pins(dict(_CFG)) == {}


def test_pinned_blob_per_agent_and_case_insensitive() -> None:
    pins = gc.execution_file_pins(dict(_CFG, execution_file_pins={
        "platform": {".claude/agents/Platform-Specialist.md": BLOB}}))
    assert gc.pinned_blob(pins, "platform", ".CLAUDE/agents/platform-specialist.md") == BLOB
    assert gc.pinned_blob(pins, "content", _ROLE) is None
    assert gc.pinned_blob(pins, "platform", ".claude/agents/other.md") is None


@pytest.mark.parametrize("kind_path", [
    ".claude/agents/x.md", ".claude/commands/x.md", ".claude/skills/d/SKILL.md",
    ".claude/workflows/w.js", ".mcp.json",
])
def test_pinnable_kinds(kind_path: str) -> None:
    pins = gc.execution_file_pins(dict(_CFG, execution_file_pins={"platform": {kind_path: BLOB}}))
    assert gc.pinned_blob(pins, "platform", kind_path) == BLOB


@pytest.mark.parametrize("value,needle", [
    ([_ROLE], "must be an object"),
    ({"core": {_ROLE: BLOB}}, "not a business agent"),
    ({"nobody": {_ROLE: BLOB}}, "not a business agent"),
    ({"platform": [_ROLE]}, "must be an object"),
    ({"platform": {".claude/hooks/guard.py": BLOB}}, "not a pinnable"),
    ({"platform": {".claude/settings.json": BLOB}}, "not a pinnable"),
    ({"platform": {".claude": BLOB}}, "not a pinnable"),
    ({"platform": {"docs/.claude/x.md": BLOB}}, "not a pinnable"),
    ({"platform": {"services/platform/app.py": BLOB}}, "not a pinnable"),
    ({"platform": {_ROLE: "short"}}, "git blob id"),
    ({"platform": {_ROLE: BLOB.upper()}}, "git blob id"),
    ({"platform": {_ROLE: BLOB, _ROLE.upper(): BLOB}}, "listed twice"),
])
def test_malformed_pins_raise(value: object, needle: str) -> None:
    with pytest.raises(gc.PinError, match=needle):
        gc.execution_file_pins(dict(_CFG, execution_file_pins=value))


# --- check_scope fixture ----------------------------------------------------------

def _git(repo: Path, *args: str) -> str:
    """Run a fixture git command with a throwaway identity and no hooks."""
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com",
         "-c", "core.hooksPath=.no-hooks", "-C", str(repo), *args],
        check=True, capture_output=True, encoding="utf-8").stdout


def _write(repo: Path, rel: str, text: str) -> None:
    path = repo / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def _commit(repo: Path, files: dict, msg: str) -> None:
    for rel, text in files.items():
        _write(repo, rel, text)
        _git(repo, "add", rel)
    _git(repo, "commit", "-q", "-n", "-m", msg)


@pytest.fixture()
def project(tmp_path: Path) -> dict:
    """core (master) plus a platform clone on feature/platform."""
    proj = tmp_path / "proj"
    core = proj / "agent-core"
    core.mkdir(parents=True)
    _git(core, "init", "-q", "-b", "master")
    cfg = dict(_CFG, install_root=str(tmp_path), shared_state_root=str(proj / "shared_state"))
    _write(core, ".governance/config.json", json.dumps(cfg))
    _write(core, "agent_rules/platform.allow.txt", f"services/platform/\n{_ROLE}\n")
    _write(core, "agent_rules/content.allow.txt", "content/\n")
    _write(core, "agent_rules/shared.deny.txt", ".governance/auth_code\n")
    _write(core, "services/platform/app.py", "a\n")
    (core / "tools").mkdir(exist_ok=True)
    shutil.copy2(_TOOL, core / "tools" / "check_scope.py")
    (core / ".claude" / "hooks").mkdir(parents=True)
    shutil.copy2(_GUARD_COMMON, core / ".claude" / "hooks" / "_guard_common.py")
    _git(core, "add", "-A")
    _git(core, "commit", "-q", "-m", "core: bootstrap")
    platform = proj / "agent-platform"
    subprocess.run(["git", "clone", "-q", str(core), str(platform)], check=True,
                   capture_output=True)
    _git(platform, "checkout", "-q", "-b", "feature/platform")
    return {"core": core, "platform": platform, "cfg": cfg}


def _check(cwd: Path, *args: str) -> tuple:
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    res = subprocess.run([sys.executable, str(cwd / "tools" / "check_scope.py"), *args],
                         cwd=cwd, capture_output=True, encoding="utf-8",
                         errors="replace", env=env, timeout=120)
    if "--json" in args and res.returncode in (0, 1):
        return res.returncode, json.loads(res.stdout)
    return res.returncode, res.stdout + res.stderr


def _audit(p: dict, agent: str = "platform") -> tuple:
    return _check(p["core"], "--audit-branch", "--agent", agent,
                  "--repo", str(p["platform"]), "--json")


def _pin_on_master(p: dict, pins: dict) -> None:
    """Core commits `pins` into its config on master; platform fetches."""
    _commit(p["core"], {".governance/config.json":
                        json.dumps(dict(p["cfg"], execution_file_pins=pins))}, "core: pins")
    _git(p["platform"], "fetch", "-q", "origin")


def _branch_role(p: dict, text: str = _ROLE_TEXT) -> str:
    """The role file exists only on platform's branch (the deva-vani case)."""
    _commit(p["platform"], {_ROLE: text}, "platform: role file")
    return _git(p["platform"], "rev-parse", f"HEAD:{_ROLE}").strip()


# --- branch audit -----------------------------------------------------------------

def test_branch_only_role_file_fails_without_pin(project: dict) -> None:
    _branch_role(project)
    rc, report = _audit(project)
    assert rc == 1
    (v,) = report["violations"]
    assert v["path"] == _ROLE and v["kind"] == "agent"


def test_matching_pin_passes(project: dict) -> None:
    blob = _branch_role(project)
    _pin_on_master(project, {"platform": {_ROLE: blob}})
    rc, report = _audit(project)
    assert rc == 0, report


def test_stale_pin_fails(project: dict) -> None:
    blob = _branch_role(project)
    _pin_on_master(project, {"platform": {_ROLE: blob}})
    _commit(project["platform"], {_ROLE: _ROLE_TEXT + "edited\n"}, "platform: edit role")
    rc, report = _audit(project)
    assert rc == 1 and report["violations"][0]["kind"] == "agent"


def test_pin_for_another_agent_does_not_help(project: dict) -> None:
    blob = _branch_role(project)
    _pin_on_master(project, {"content": {_ROLE: blob}})
    rc, report = _audit(project)
    assert rc == 1


def test_pin_on_the_business_branch_does_not_count(project: dict) -> None:
    blob = _branch_role(project)
    cfg = dict(project["cfg"], execution_file_pins={"platform": {_ROLE: blob}})
    _commit(project["platform"], {".governance/config.json": json.dumps(cfg)},
            "platform: pin myself")
    rc, report = _audit(project)
    assert rc == 1
    assert {v["path"] for v in report["violations"]} == {_ROLE, ".governance/config.json"}


def test_malformed_core_pins_stop_the_audit(project: dict) -> None:
    _branch_role(project)
    _pin_on_master(project, {"platform": {".claude/hooks/guard.py": BLOB}})
    rc, out = _audit(project)
    assert rc == 2 and "not a pinnable" in out


# --- pre-commit gate --------------------------------------------------------------

def test_gate_passes_staged_pinned_content(project: dict) -> None:
    _write(project["platform"], _ROLE, _ROLE_TEXT)
    blob = _git(project["platform"], "hash-object", "--", _ROLE).strip()
    _pin_on_master(project, {"platform": {_ROLE: blob}})
    _git(project["platform"], "add", _ROLE)
    rc, out = _check(project["platform"], "--staged-only")
    assert rc == 0, out


def test_gate_refuses_other_content(project: dict) -> None:
    _write(project["platform"], _ROLE, _ROLE_TEXT)
    blob = _git(project["platform"], "hash-object", "--", _ROLE).strip()
    _pin_on_master(project, {"platform": {_ROLE: blob}})
    _write(project["platform"], _ROLE, _ROLE_TEXT + "edited\n")
    _git(project["platform"], "add", _ROLE)
    rc, out = _check(project["platform"], "--staged-only")
    assert rc == 1 and "EXECUTION_FILE(agent)" in out, out


def test_gate_ignores_pins_before_they_reach_the_core_ref(project: dict) -> None:
    _write(project["platform"], _ROLE, _ROLE_TEXT)
    blob = _git(project["platform"], "hash-object", "--", _ROLE).strip()
    _commit(project["core"], {".governance/config.json": json.dumps(
        dict(project["cfg"], execution_file_pins={"platform": {_ROLE: blob}}))}, "core: pins")
    _git(project["platform"], "add", _ROLE)  # not fetched: origin/master has no pin yet
    rc, out = _check(project["platform"], "--staged-only")
    assert rc == 1 and "EXECUTION_FILE(agent)" in out, out


def test_gate_stops_on_malformed_core_pins(project: dict) -> None:
    _pin_on_master(project, {"platform": {_ROLE: "nope"}})
    _write(project["platform"], _ROLE, _ROLE_TEXT)
    _git(project["platform"], "add", _ROLE)
    rc, out = _check(project["platform"], "--staged-only")
    assert rc == 1 and "[FATAL]" in out and "git blob id" in out, out
