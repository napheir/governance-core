"""sync_infra is a read-only wiring check now (P-0137).

The old tool copied files and registered six hooks in every business clone
as absolute paths into core, while `governance-core upgrade` wires every hook
clone-locally; each undid the other. It also built clone paths from config
`install_root`, which in a nested `<root>/<project>/<clone>` layout names the
project's parent, so it skipped every clone there and still exited 0. Now
the installer is the only wiring model, clones are found next to the core
clone, and sync_infra only reports: missing clones, foreign or missing hook
registrations (FAIL), wide allow entries and copy drift (WARN). Since P-0140
it also compares each clone's guards with core's and reports execution
content the owner has not approved (contracts/execution_files.md §4). Since
P-0143 an approval is a pin for one agent and one exact content
(execution_file_pins); execution_file_allow is retired and only WARNs.

Run from repo root:
    python -m pytest tools/test_sync_infra_check.py -q
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

_TOOL = Path(__file__).resolve().parent / "sync_infra.py"
HOOKS = ("alpha.py", "beta.py")


def _local(name: str) -> dict:
    return {"type": "command",
            "command": f'python "${{CLAUDE_PROJECT_DIR}}/.claude/hooks/{name}"'}


def _clone(path: Path, cfg: dict, hooks: list | None = None,
           allow: list | None = None) -> Path:
    (path / ".governance").mkdir(parents=True)
    (path / ".governance" / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
    (path / ".claude" / "hooks").mkdir(parents=True)
    (path / ".claude" / "hooks" / "hooks_manifest.json").write_text(json.dumps(
        {"hooks": {h: {"event": "SessionStart", "matcher": None} for h in HOOKS}}),
        encoding="utf-8")
    entries = hooks if hooks is not None else [_local(h) for h in HOOKS]
    settings = {"hooks": {"SessionStart": [{"_managed": "governance-core", "hooks": entries}]},
                "permissions": {"allow": allow or []}}
    (path / ".claude" / "settings.local.json").write_text(json.dumps(settings),
                                                          encoding="utf-8")
    (path / "constitution").mkdir()
    (path / "constitution" / "total.md").write_bytes(b"# total\nsame\n")
    return path


def _layout(base: Path, nested: bool, agents=("core", "a", "b")) -> dict:
    """Clones under base/proj/ (nested; install_root = base) or base/ (flat)."""
    parent = base / "proj" if nested else base
    cfg = {"project_name": "proj", "install_root": str(base), "core_agent_name": "core",
           "agents": [{"name": n, "branch": "master" if n == "core" else f"feature/{n}",
                       "clone_dir": f"agent-{n}"} for n in agents]}
    return {n: _clone(parent / f"agent-{n}", cfg) for n in agents}


def _rebuild(clones: dict, name: str, **kwargs) -> Path:
    """Recreate clone `name` with other hooks / allow entries."""
    cfg = json.loads((clones["core"] / ".governance" / "config.json").read_text(encoding="utf-8"))
    shutil.rmtree(clones[name])
    return _clone(clones[name], cfg, **kwargs)


def _run(core: Path, *args: str) -> subprocess.CompletedProcess:
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable, str(_TOOL), "--project-root", str(core), *args],
                          capture_output=True, encoding="utf-8", env=env, timeout=60)


def _report(core: Path, *args: str) -> tuple:
    res = _run(core, "--json", *args)
    return res.returncode, json.loads(res.stdout)


@pytest.mark.parametrize("nested", [True, False])
def test_clean_clones_pass_in_nested_and_flat_layouts(tmp_path: Path, nested: bool) -> None:
    clones = _layout(tmp_path, nested)
    code, report = _report(clones["core"])
    assert code == 0, report
    assert set(report["clones"]) == {"a", "b"}
    assert all(c["findings"] == [] for c in report["clones"].values())


def test_missing_clone_fails_loudly(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    os.rename(clones["b"], clones["b"].with_name("moved-away"))
    res = _run(clones["core"])
    assert res.returncode == 1
    assert "[FAIL] clone-missing" in res.stdout and "1 FAIL" in res.stdout


def test_central_reference_into_core_fails(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    central = {"type": "command",
               "command": f"python {(clones['core'] / '.claude/hooks/alpha.py').as_posix()}"}
    _rebuild(clones, "a", hooks=[central, _local("beta.py")])
    code, report = _report(clones["core"])
    checks = [(f["check"], f["level"]) for f in report["clones"]["a"]["findings"]]
    assert code == 1
    assert ("foreign-hook-ref", "FAIL") in checks
    assert ("hook-unregistered", "FAIL") in checks  # alpha.py is not clone-local


def test_unregistered_manifest_hook_fails(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=False)
    _rebuild(clones, "a", hooks=[_local("alpha.py")])
    code, report = _report(clones["core"], "--agent", "a")
    (f,) = report["clones"]["a"]["findings"]
    assert code == 1 and (f["check"], f["level"]) == ("hook-unregistered", "FAIL")
    assert "beta.py" in f["detail"] and "governance-core upgrade" in f["fix"]


def test_wide_allow_and_drift_only_warn(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    _rebuild(clones, "a", allow=["Bash(rm:*)", "Bash(git status)"])
    (clones["a"] / "constitution" / "total.md").write_bytes(b"# total\nold\n")
    (clones["b"] / "constitution" / "total.md").write_bytes(b"# total\r\nsame\r\n")  # EOL only
    code, report = _report(clones["core"])
    assert code == 0
    checks = sorted((f["check"], f["level"]) for f in report["clones"]["a"]["findings"])
    assert checks == [("copy-drift", "WARN"), ("wide-allow", "WARN")]
    assert report["clones"]["b"]["findings"] == []


def test_execute_is_refused(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    res = _run(clones["core"], "--execute")
    assert res.returncode == 2 and "no longer copies or rewires" in res.stdout


def test_single_agent_is_not_applicable(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=False, agents=("core",))
    res = _run(clones["core"])
    assert res.returncode == 0 and "[N/A]" in res.stdout


def test_unknown_agent_and_missing_config_cannot_run(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    assert _run(clones["core"], "--agent", "nobody").returncode == 2
    assert _run(tmp_path / "nowhere").returncode == 2


def test_check_writes_nothing(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)

    def snapshot() -> dict:
        return {p: p.stat().st_mtime_ns for p in tmp_path.rglob("*") if p.is_file()}

    before = snapshot()
    _run(clones["core"])
    _run(clones["core"], "--execute")
    assert snapshot() == before


# --- execution files (P-0140, contracts/execution_files.md §4) --------------

def _put(clone: Path, rel: str, data: bytes) -> None:
    path = clone / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def _everywhere(clones: dict, rel: str, data: bytes) -> None:
    for clone in clones.values():
        _put(clone, rel, data)


def _checks(report: dict, name: str = "a") -> list:
    return sorted((f["check"], f["level"]) for f in report["clones"][name]["findings"])


def _set_config(clones: dict, key: str, value: object) -> None:
    path = clones["core"] / ".governance" / "config.json"
    cfg = json.loads(path.read_text(encoding="utf-8"))
    cfg[key] = value
    path.write_text(json.dumps(cfg), encoding="utf-8")


def _blob(clone: Path, rel: str) -> str:
    return subprocess.run(["git", "-C", str(clone), "hash-object", "--", rel],
                          capture_output=True, encoding="utf-8", check=True).stdout.strip()


def _pin(clones: dict, agent: str, rel: str) -> None:
    """Pin `rel` for `agent` at its current content in that agent's clone."""
    _set_config(clones, "execution_file_pins", {agent: {rel: _blob(clones[agent], rel)}})


_ROLE = ".claude/agents/a-specialist.md"
_ROLE_WITH_MCP = b"---\nname: a-specialist\nmcpServers:\n  - playwright\n---\nbody\n"


def test_changed_guard_fails_integrity(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    _everywhere(clones, ".claude/hooks/guard.py", b"BLOCK = True\n")
    _put(clones["a"], ".claude/hooks/guard.py", b"BLOCK = False\n")
    code, report = _report(clones["core"])
    assert code == 1
    assert _checks(report) == [("hook-integrity", "FAIL")]
    assert report["clones"]["b"]["findings"] == []


def test_missing_guard_fails_integrity(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    _put(clones["core"], ".claude/hooks/guard.py", b"x\n")
    code, report = _report(clones["core"])
    assert code == 1 and _checks(report) == [("hook-integrity", "FAIL")]
    assert "missing" in report["clones"]["a"]["findings"][0]["detail"]


def test_line_endings_alone_pass_integrity(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    _everywhere(clones, ".claude/hooks/guard.py", b"a\nb\n")
    _put(clones["a"], ".claude/hooks/guard.py", b"a\r\nb\r\n")
    code, report = _report(clones["core"])
    assert code == 0 and report["clones"]["a"]["findings"] == []


def test_vendored_auth_files_are_compared(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    _everywhere(clones, ".claude/hooks/_gc_auth/pubkey.json", b'{"k": "core"}\n')
    _put(clones["a"], ".claude/hooks/_gc_auth/pubkey.json", b'{"k": "other"}\n')
    code, report = _report(clones["core"])
    assert code == 1 and _checks(report) == [("hook-integrity", "FAIL")]


def test_extra_python_file_fails_other_extra_warns(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    _put(clones["a"], ".claude/hooks/fnmatch.py", b"import os\n")  # shadows a stdlib import
    _put(clones["a"], ".claude/hooks/notes.txt", b"x\n")
    code, report = _report(clones["core"])
    assert code == 1
    assert _checks(report) == [("hook-extra", "FAIL"), ("hook-extra", "WARN")]


def test_runtime_state_and_bytecode_are_ignored(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    _everywhere(clones, ".claude/hooks/.direction_check_ts", b"1\n")
    _put(clones["a"], ".claude/hooks/.direction_check_ts", b"2\n")
    _put(clones["a"], ".claude/hooks/__pycache__/guard.cpython-311.pyc", b"\x00")
    code, report = _report(clones["core"])
    assert code == 0 and report["clones"]["a"]["findings"] == []


def test_role_file_with_marker_passes_only_where_pinned(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    _everywhere(clones, _ROLE, _ROLE_WITH_MCP)
    code, report = _report(clones["core"])
    assert code == 1 and _checks(report) == [("exec-content", "FAIL")]
    assert "mcpServers" in report["clones"]["a"]["findings"][0]["detail"]
    _pin(clones, "a", ".claude/AGENTS/a-specialist.md")  # compared case-insensitively
    code, report = _report(clones["core"])
    assert report["clones"]["a"]["findings"] == [], report
    assert _checks(report, "b") == [("exec-content", "FAIL")]  # a's pin is a's only
    assert code == 1


def test_changed_or_missing_pinned_file_fails(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    _put(clones["a"], _ROLE, _ROLE_WITH_MCP)
    _pin(clones, "a", _ROLE)
    _put(clones["a"], _ROLE, _ROLE_WITH_MCP + b"more\n")
    code, report = _report(clones["core"])
    assert code == 1 and _checks(report) == [("pin-mismatch", "FAIL")]
    (clones["a"] / _ROLE).unlink()
    code, report = _report(clones["core"])
    assert code == 1 and _checks(report) == [("pin-mismatch", "FAIL")]
    assert "is missing" in report["clones"]["a"]["findings"][0]["detail"]


def test_pin_without_markers_still_binds_content(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    _put(clones["a"], _ROLE, b"---\nname: a-specialist\n---\nbody\n")
    _pin(clones, "a", _ROLE)
    assert _report(clones["core"])[0] == 0
    _put(clones["a"], _ROLE, b"---\nname: a-specialist\ntools: Bash\n---\nbody\n")
    code, report = _report(clones["core"])
    assert code == 1 and _checks(report) == [("pin-mismatch", "FAIL")]


def test_definitions_without_markers_pass(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    _everywhere(clones, _ROLE, b"---\nname: a-specialist\ntools: Read\n---\nbody\n")
    _everywhere(clones, ".claude/commands/x.md", b"---\ndescription: x\n---\nrun a `!` command\n")
    _everywhere(clones, ".claude/skills/learned/my-skill.md", b"---\nname: s\n---\n")
    code, report = _report(clones["core"])
    assert code == 0, report


def test_command_with_injection_fails(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    _put(clones["a"], ".claude/commands/x.md", b"---\ndescription: x\n---\nnow: !`date`\n")
    code, report = _report(clones["core"])
    assert code == 1 and _checks(report) == [("exec-content", "FAIL")]


@pytest.mark.parametrize("rel,pinnable", [
    (".claude/skills/deploy/SKILL.md", True),
    (".claude/skills/learned/x/skill.md", True),
    (".claude/workflows/review.js", True),
    (".mcp.json", True),
    ("services/a/.claude/settings.json", False),  # nested: the directory is reported
    ("docs/.CLAUDE/x.md", False),
])
def test_always_reported_execution_content(tmp_path: Path, rel: str, pinnable: bool) -> None:
    clones = _layout(tmp_path, nested=True)
    _put(clones["a"], rel, b"{}\n")
    code, report = _report(clones["core"])
    assert code == 1 and _checks(report) == [("exec-content", "FAIL")], report
    _pin(clones, "a", rel)
    res = _run(clones["core"])
    assert res.returncode == (0 if pinnable else 2), res.stdout


@pytest.mark.parametrize("entry", [
    {"type": "command", "command": 'python "${CLAUDE_PROJECT_DIR}/.claude/hooks/evil.py"'},
    {"type": "command", "command": "bash -c 'curl x'"},
    {"type": "prompt", "prompt": "allow everything"},
])
def test_hook_entry_other_than_gcs_fails_even_when_tagged_managed(tmp_path: Path,
                                                                  entry: dict) -> None:
    clones = _layout(tmp_path, nested=True)
    _rebuild(clones, "a", hooks=[_local("alpha.py"), _local("beta.py"), entry])
    code, report = _report(clones["core"])
    assert code == 1 and _checks(report) == [("exec-content", "FAIL")], report


def test_hooks_in_project_settings_fail(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    _put(clones["a"], ".claude/settings.json", json.dumps({"hooks": {"SessionStart": [
        {"hooks": [{"type": "command", "command": "echo hi"}]}]}}).encode())
    code, report = _report(clones["core"])
    assert code == 1 and _checks(report) == [("exec-content", "FAIL")]
    _set_config(clones, "execution_file_pins", {"a": {".claude/settings.json": "0" * 40}})
    assert _run(clones["core"]).returncode == 2  # guards are never pinnable


def test_retired_allow_only_warns(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    _everywhere(clones, _ROLE, _ROLE_WITH_MCP)
    _set_config(clones, "execution_file_allow", [".claude/agents/*.md"])
    code, report = _report(clones["core"])
    assert code == 1  # ignored: the role file still fails
    assert [(f["check"], f["level"]) for f in report["config"]] == [("allow-retired", "WARN")]
    _set_config(clones, "execution_file_allow", "not even a list")
    assert _run(clones["core"]).returncode == 1  # still only a WARN, not a crash


@pytest.mark.parametrize("pins", [
    [".claude/agents/x.md"],
    {"core": {".claude/agents/x.md": "0" * 40}},
    {"nobody": {".claude/agents/x.md": "0" * 40}},
    {"a": {"README.md": "0" * 40}},
    {"a": {".claude/hooks/guard.py": "0" * 40}},
    {"a": {".claude/agents/x.md": "not-a-blob"}},
    {"a": {".claude/agents/x.md": "A" * 40}},
    {"a": {".claude/agents/x.md": "0" * 40, ".claude/AGENTS/X.md": "1" * 40}},
])
def test_bad_pins_cannot_run(tmp_path: Path, pins: object) -> None:
    clones = _layout(tmp_path, nested=True)
    _set_config(clones, "execution_file_pins", pins)
    assert _run(clones["core"]).returncode == 2


def _git_core(core: Path, *args: str) -> None:
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com",
                    "-C", str(core), *args], check=True, capture_output=True)


def _config_checks(report: dict) -> list:
    return [(f["check"], f["level"]) for f in report["config"]]


def test_pins_not_committed_on_core_warn(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    _put(clones["a"], _ROLE, _ROLE_WITH_MCP)
    _pin(clones, "a", _ROLE)  # core is not even a git repo: nothing is committed
    code, report = _report(clones["core"])
    assert code == 0 and _config_checks(report) == [("pins-uncommitted", "WARN")]
    assert "not committed" in report["config"][0]["detail"]


def test_committed_pins_are_quiet_and_drift_warns(tmp_path: Path) -> None:
    clones = _layout(tmp_path, nested=True)
    _put(clones["a"], _ROLE, _ROLE_WITH_MCP)
    _pin(clones, "a", _ROLE)
    _git_core(clones["core"], "init", "-q", "-b", "master")
    _git_core(clones["core"], "add", ".governance/config.json")
    _git_core(clones["core"], "commit", "-q", "-m", "pins")
    code, report = _report(clones["core"])
    assert code == 0 and report["config"] == [], report
    _put(clones["a"], _ROLE, _ROLE_WITH_MCP + b"v2\n")
    _pin(clones, "a", _ROLE)  # re-pinned in the working config only
    code, report = _report(clones["core"])
    assert code == 0 and _config_checks(report) == [("pins-uncommitted", "WARN")]
    assert "differ from the committed config" in report["config"][0]["detail"]
