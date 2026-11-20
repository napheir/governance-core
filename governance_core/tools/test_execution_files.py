"""Execution files are core's (P-0140, contracts/execution_files.md).

An execution file decides what Claude Code runs for an agent: the clone's
guards and hook wiring, or a definition Claude Code loads and may execute
(agents, commands, workflows, SKILL.md, .mcp.json, nested .claude/). Before
P-0140 a business agent could write all of .claude/ except hooks and
settings through Edit/Write, and every one of them through the shell.

Run from repo root:
    python -m pytest tools/test_execution_files.py -q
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
_HOOKS = next(p for p in (_HERE.parent / "hooks", _HERE.parent / ".claude" / "hooks")
              if (p / "_guard_common.py").is_file())
_SPEC = importlib.util.find_spec("governance_core")
_PKG = Path(_SPEC.origin).parent if _SPEC is not None and _SPEC.origin else None


def _load_common():
    spec = importlib.util.spec_from_file_location("_gc_exec_common", _HOOKS / "_guard_common.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gc = _load_common()


# --- execution_file_kind ----------------------------------------------------

@pytest.mark.parametrize("rel,kind", [
    (".claude", "guard"),
    (".claude/hooks/scope-guard.py", "guard"),
    (".claude/hooks", "guard"),
    (".claude/settings.json", "guard"),
    (".claude/settings.local.json", "guard"),
    (".claude/agents/platform-specialist.md", "agent"),
    (".claude/agents", "agent"),
    (".claude/commands/wrap-up.md", "command"),
    (".claude/workflows/review.js", "workflow"),
    (".claude/skills", "skill"),
    (".claude/skills/learned/SKILL.md", "skill"),
    (".claude/skills/learned/deep/SKILL.md", "skill"),
    (".claude/skills/deploy/SKILL.md", "skill"),
    (".claude/skills/deploy/scripts/run.sh", "skill"),
    (".claude/skills/deploy/notes.md", "skill"),
    (".mcp.json", "mcp"),
    ("services/platform/.claude/skills/x/SKILL.md", "nested"),
    ("docs/.claude/settings.json", "nested"),
    (".Claude/Agents/X.md", "agent"),
    (".CLAUDE/SETTINGS.LOCAL.JSON", "guard"),
    (".claude/skills/Learned/skill.MD", "skill"),
    (".claude\\hooks\\x.py", "guard"),
    ("./.claude/agents/x.md", "agent"),
])
def test_kind(rel: str, kind: str) -> None:
    assert gc.execution_file_kind(rel) == kind


@pytest.mark.parametrize("rel", [
    ".claude/skills/learned/x.md",
    ".claude/skills/learned/.usage.json",
    ".claude/skills/lesson-classification.md",
    ".claude/cache/x.json",
    ".claude/agent-memory/platform/notes.md",
    "services/platform/app.py",
    "CLAUDE.md",
    ".claudex/agents/x.md",
    "../agent-core/.claude/agents/x.md",
])
def test_not_execution_file(rel: str) -> None:
    assert gc.execution_file_kind(rel) is None


@pytest.mark.skipif(os.name != "nt", reason="Windows drops trailing dots and spaces")
@pytest.mark.parametrize("rel,kind", [
    (".claude./hooks/x.py", "guard"),
    (".claude /agents/x.md", "agent"),
    (".mcp.json.", "mcp"),
])
def test_windows_trailing_dots(rel: str, kind: str) -> None:
    assert gc.execution_file_kind(rel) == kind


def test_target_outside_clone_is_none(tmp_path: Path) -> None:
    clone = tmp_path / "agent-platform"
    (clone / ".claude").mkdir(parents=True)
    other = tmp_path / "agent-core" / ".claude" / "agents" / "x.md"
    home = tmp_path / "home"
    assert gc.execution_target_kind(str(other), str(clone), str(home)) is None
    inside = clone / ".claude" / "agents" / "x.md"
    assert gc.execution_target_kind(str(inside), str(clone), str(home)) == "agent"


@pytest.mark.parametrize("rel,kind", [
    (".claude/agents/x.md", "agent"),
    (".claude/commands/x.md", "command"),
    (".claude/workflows/x.js", "workflow"),
    (".claude/hooks/session-boundary-guard.py", "guard"),
    (".claude/settings.json", "guard"),
    (".claude/skills/logo/SKILL.md", "skill"),
    (".claude/skills/synced/x/scripts/run.sh", "skill"),
    (".claude/plugins/cache/m/p/hooks/hooks.json", "plugin"),
    (".claude/plugins", "plugin"),
    (".claude/shell-snapshots/snapshot-bash-1.sh", "harness"),
    (".claude/session-env/abc/hook-0.sh", "harness"),
    (".claude/daemon/roster.json", "harness"),
    (".Claude/Shell-Snapshots/x.sh", "harness"),
])
def test_user_level_kind(rel: str, kind: str) -> None:
    assert gc.user_execution_file_kind(rel) == kind


@pytest.mark.parametrize("rel", [
    ".claude/projects/C--x/memory/note.md",
    ".claude/plans/plan.md",
    ".claude/hook-payload-debug.log",
    ".claude/skills/notes.md",
    ".claude/file-history/abc/x@v1",
    "workshop/other/.claude/agents/x.md",   # another project: boundary-guard's
    ".mcp.json",
])
def test_user_level_not_execution_file(rel: str) -> None:
    assert gc.user_execution_file_kind(rel) is None


def test_user_level_target(tmp_path: Path) -> None:
    clone, home = tmp_path / "proj" / "agent-platform", tmp_path / "home"
    (clone / ".claude").mkdir(parents=True)
    (home / ".claude").mkdir(parents=True)
    hit = home / ".claude" / "agents" / "x.md"
    assert gc.execution_target_kind(str(hit), str(clone), str(home)) == "agent"
    memory = home / ".claude" / "projects" / "p" / "memory" / "n.md"
    assert gc.execution_target_kind(str(memory), str(clone), str(home)) is None


# --- execution_markers ------------------------------------------------------

_AGENT_WITH_KEYS = (
    "---\nname: x\ndescription: y\nhooks:\n  PreToolUse: []\n"
    "mcpServers:\n  - playwright:\n      command: npx\n"
    "permissionMode: bypassPermissions\n\"allowed-tools\": Bash\n---\n\nbody !`date`\n")


def test_frontmatter_keys_found() -> None:
    assert gc.execution_markers(_AGENT_WITH_KEYS, "agent") == [
        "hooks", "mcpServers", "permissionMode", "allowed-tools"]


def test_agent_body_injection_is_not_checked() -> None:
    assert "!`cmd`" not in gc.execution_markers(_AGENT_WITH_KEYS, "agent")


def test_command_injection_found() -> None:
    text = "---\ndescription: x\n---\nStatus: !`git status`\n"
    assert gc.execution_markers(text, "command") == ["!`cmd`"]


def test_fenced_injection_found() -> None:
    text = "---\ndescription: x\n---\n```!\nnpm test\n```\n"
    assert gc.execution_markers(text, "skill") == ["```!"]


@pytest.mark.parametrize("text", [
    "take (a `!` command, a step in another project's session).\n",
    "Escaped \\!`not a command`\n",
    "---\ndescription: hooks are discussed here\nname: x\n---\nhooks: in the body\n",
    "plain text with ! and ` apart\n",
])
def test_no_marker(text: str) -> None:
    assert gc.execution_markers(text, "command") == []


def test_crlf_bom_and_unclosed_frontmatter() -> None:
    assert gc.execution_markers("﻿---\r\nhooks: x\r\n---\r\n", "skill") == ["hooks"]
    assert gc.execution_markers("---\nhooks: x\nno closing line\n", "agent") == []


def test_shipped_definitions_carry_no_marker() -> None:
    """No agent, command or skill gc ships has execution content (§5)."""
    if _PKG is None:
        pytest.skip("package-source layout only")
    hits = []
    for sub in ("agents", "commands", "skills"):
        for path in sorted((_PKG / sub).rglob("*.md")):
            found = gc.execution_markers(path.read_text(encoding="utf-8"), "command")
            if found:
                hits.append(f"{path.relative_to(_PKG).as_posix()}: {found}")
    assert hits == []


# --- guards -----------------------------------------------------------------

@pytest.fixture()
def project(tmp_path: Path) -> dict:
    """core + platform clones; platform's allow list names its role file."""
    proj = tmp_path / "proj"
    cfg = {
        "project_name": "proj", "install_root": str(tmp_path),
        "shared_state_root": str(proj / "shared_state"), "core_agent_name": "core",
        "core_branches": ["master"], "ritual_phrase": "OK",
        "agents": [
            {"name": "core", "branch": "master", "clone_dir": "agent-core"},
            {"name": "platform", "branch": "feature/platform",
             "clone_dir": "agent-platform"}],
    }
    clones = {}
    for name in ("core", "platform"):
        clone = proj / f"agent-{name}"
        (clone / ".governance").mkdir(parents=True)
        (clone / ".governance" / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
        hooks = clone / ".claude" / "hooks"
        hooks.mkdir(parents=True)
        for f in ("_guard_common.py", "edit-write-guard.py", "scope-guard.py"):
            shutil.copy2(_HOOKS / f, hooks / f)
        (clone / "agent_rules").mkdir()
        (clone / "agent_rules" / f"{name}.allow.txt").write_text(
            f"services/{name}/\n.claude/agents/{name}-specialist.md\n"
            ".claude/skills/learned/**\n", encoding="utf-8")
        clones[name] = clone
    (proj / "shared_state").mkdir()
    (tmp_path / "home" / ".claude").mkdir(parents=True)
    return clones


def _home(clone: Path) -> Path:
    """The fake user home the guards see (tmp_path/home)."""
    return clone.parent.parent / "home"


def _hook(clone: Path, name: str, payload: dict) -> subprocess.CompletedProcess:
    home = str(_home(clone))
    env = dict(os.environ, PYTHONIOENCODING="utf-8", HOME=home, USERPROFILE=home)
    return subprocess.run([sys.executable, str(clone / ".claude" / "hooks" / f"{name}.py")],
                          input=json.dumps(payload), capture_output=True,
                          encoding="utf-8", errors="replace", env=env, timeout=60)


def _write(clone: Path, rel: str, tool: str = "Write") -> subprocess.CompletedProcess:
    return _write_path(clone, clone / rel, tool)


def _write_path(clone: Path, path: Path, tool: str = "Write") -> subprocess.CompletedProcess:
    tool_input = {"file_path": str(path)}
    if tool == "Write":
        tool_input["content"] = "x\n"
    else:
        tool_input.update({"old_string": "a", "new_string": "b"})
    return _hook(clone, "edit-write-guard", {"tool_name": tool, "tool_input": tool_input})


def _bash(clone: Path, command: str) -> subprocess.CompletedProcess:
    return _hook(clone, "scope-guard", {"tool_name": "Bash",
                                        "tool_input": {"command": command},
                                        "cwd": str(clone)})


_BLOCKED_EDITS = [
    ".claude/agents/platform-specialist.md",   # in its allow list
    ".claude/agents/content-specialist.md",
    ".claude/commands/wrap-up.md",
    ".claude/workflows/x.js",
    ".claude/skills/learned/SKILL.md",          # learned/** is in its allow list
    ".claude/skills/deploy/SKILL.md",
    ".claude/settings.local.json",
    ".claude/hooks/scope-guard.py",
    ".mcp.json",
    "services/platform/.claude/skills/x/SKILL.md",   # under its allow list
    ".Claude/Agents/platform-specialist.md",
]


@pytest.mark.parametrize("rel", _BLOCKED_EDITS)
@pytest.mark.parametrize("tool", ["Write", "Edit"])
def test_business_edit_of_execution_file_blocked(project: dict, rel: str, tool: str) -> None:
    res = _write(project["platform"], rel, tool)
    assert res.returncode == 2, res.stderr
    assert "execution file" in res.stderr


@pytest.mark.parametrize("rel", [
    ".claude/skills/learned/my-skill.md",
    ".claude/skills/learned/.usage.json",
    ".claude/cache/x.json",
    "services/platform/app.py",
])
def test_business_ordinary_writes_still_allowed(project: dict, rel: str) -> None:
    res = _write(project["platform"], rel)
    assert res.returncode == 0, res.stderr


@pytest.mark.parametrize("rel", _BLOCKED_EDITS)
def test_core_may_edit_execution_files(project: dict, rel: str) -> None:
    res = _write(project["core"], rel.replace("platform", "core"))
    assert res.returncode == 0, res.stderr


@pytest.mark.parametrize("command", [
    "echo {} > .claude/settings.local.json",
    "sed -i 's/a/b/' .claude/hooks/scope-guard.py",
    "cp /tmp/x .claude/agents/platform-specialist.md",
    "cp /tmp/x .claude/agents/content-specialist.md",
    "printf x > .claude/skills/learned/SKILL.md",
    "mv /tmp/skill .claude/skills",
    "tee .claude/commands/x.md < /tmp/x",
    "cd .claude && echo x > hooks/scope-guard.py",
    "cd .claude/agents; cp /tmp/x platform-specialist.md",
    "echo {} > .mcp.json",
    "mkdir -p services/platform/.claude/skills/x",
    "rm .claude/hooks/scope-guard.py",
])
def test_business_shell_write_blocked(project: dict, command: str) -> None:
    res = _bash(project["platform"], command)
    assert res.returncode == 2, res.stderr
    assert "execution file" in res.stderr


@pytest.mark.parametrize("command", [
    "cat .claude/agents/platform-specialist.md",
    "printf x > .claude/skills/learned/my-skill.md",
    "git diff .claude/hooks",
    "echo x > services/platform/out.txt",
])
def test_business_shell_reads_and_ordinary_writes_allowed(project: dict, command: str) -> None:
    res = _bash(project["platform"], command)
    assert res.returncode == 0, res.stderr


def test_core_shell_write_allowed(project: dict) -> None:
    res = _bash(project["core"], "cp /tmp/x .claude/agents/core-specialist.md")
    assert res.returncode == 0, res.stderr


# --- user level (~/.claude/) ------------------------------------------------

_USER_BLOCKED = [
    ".claude/agents/x.md",
    ".claude/commands/x.md",
    ".claude/hooks/session-boundary-guard.py",
    ".claude/skills/logo/SKILL.md",
    ".claude/plugins/cache/m/p/hooks/hooks.json",
    ".claude/shell-snapshots/snapshot-bash-1.sh",
    ".claude/session-env/abc/hook-0.sh",
]


@pytest.mark.parametrize("rel", _USER_BLOCKED)
@pytest.mark.parametrize("tool", ["Write", "Edit"])
def test_business_user_level_write_blocked(project: dict, rel: str, tool: str) -> None:
    clone = project["platform"]
    res = _write_path(clone, _home(clone) / rel, tool)
    assert res.returncode == 2, res.stderr
    assert "execution file" in res.stderr


@pytest.mark.parametrize("rel", [
    ".claude/projects/C--proj/memory/note.md",
    ".claude/plans/plan.md",
    ".claude/hook-payload-debug.log",
])
def test_business_user_level_working_files_allowed(project: dict, rel: str) -> None:
    clone = project["platform"]
    res = _write_path(clone, _home(clone) / rel)
    assert res.returncode == 0, res.stderr


def test_core_may_write_user_level(project: dict) -> None:
    clone = project["core"]
    res = _write_path(clone, _home(clone) / ".claude" / "agents" / "x.md")
    assert res.returncode == 0, res.stderr


@pytest.mark.parametrize("command", [
    "cp /tmp/x ~/.claude/agents/x.md",
    "echo x >> ~/.claude/shell-snapshots/snapshot-bash-1.sh",
    "sed -i 's/a/b/' ~/.claude/hooks/session-boundary-guard.py",
    "cp -r /tmp/p ~/.claude/plugins/cache/p",
    "cd ~/.claude/skills/logo && cp /tmp/x SKILL.md",
    "cp /tmp/x $HOME/.claude/agents/x.md",
])
def test_business_user_level_shell_write_blocked(project: dict, command: str) -> None:
    res = _bash(project["platform"], command)
    assert res.returncode == 2, res.stderr
    assert "execution file" in res.stderr


def test_business_user_level_shell_write_by_absolute_path_blocked(project: dict) -> None:
    clone = project["platform"]
    target = (_home(clone) / ".claude" / "commands" / "x.md").as_posix()
    res = _bash(clone, f"cp /tmp/x {target}")
    assert res.returncode == 2, res.stderr


def test_business_user_level_shell_memory_write_allowed(project: dict) -> None:
    res = _bash(project["platform"], "echo x > ~/.claude/projects/p/memory/n.md")
    assert res.returncode == 0, res.stderr
