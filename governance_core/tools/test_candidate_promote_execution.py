"""The hub never promotes a candidate that carries execution content (P-0140).

A skill or command `.md` whose frontmatter sets hooks / mcpServers /
permissionMode / allowed-tools, or whose body runs shell through `!`, would
execute on the consumers that install it (contracts/execution_files.md §5).
`candidate.py promote --decision promoted` refuses such an envelope, whatever
its kind, and copies and records nothing; a reject is still recorded.

Run from repo root:
    python -m pytest tools/test_candidate_promote_execution.py -q
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from governance_core.candidates import envelope as _envelope

_TOOL = Path(__file__).resolve().parent / "candidate.py"


def _root(tmp_path: Path) -> Path:
    root = tmp_path / "hub"
    (root / "governance_core" / "skills").mkdir(parents=True)
    (root / "maintainer").mkdir()
    return root


def _envelope_with(tmp_path: Path, kind: str, name: str, text: str) -> Path:
    src = tmp_path / "src" / name
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_bytes(text.encode("utf-8"))  # exact line endings (write_text adds CR on Windows)
    return _envelope.build_envelope(tmp_path / "incoming", kind, "consumer-x",
                                    f"t {name}", "r", [src])


def _promote(root: Path, env: Path, *args: str) -> subprocess.CompletedProcess:
    env_vars = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable, str(_TOOL), "promote", str(env),
                           "--project-root", str(root), *args],
                          capture_output=True, encoding="utf-8", env=env_vars, timeout=60)


def _registry(root: Path) -> list:
    path = root / "maintainer" / "consumer_registry.json"
    return json.loads(path.read_text(encoding="utf-8"))["candidates"] if path.is_file() else []


@pytest.mark.parametrize("kind,text", [
    ("skill", "---\nname: s\nhooks:\n  PreToolUse: []\n---\nbody\n"),
    ("skill", "---\nname: s\nallowed-tools: Bash\n---\nbody\n"),
    ("skill", "---\nname: s\n---\nNow: !`git status`\n"),
    ("mechanism", "---\ndescription: c\n---\n```!\nnpm test\n```\n"),
    ("skill", "---\r\nname: s\r\nmcpServers:\r\n  - x\r\n---\r\n"),
])
def test_promote_refuses_execution_content(tmp_path: Path, kind: str, text: str) -> None:
    root = _root(tmp_path)
    env = _envelope_with(tmp_path, kind, "s.md", text)
    res = _promote(root, env)
    assert res.returncode == 1, res.stdout + res.stderr
    assert "promotion refused" in res.stderr and "payload/s.md" in res.stderr
    assert not (root / "governance_core" / "skills" / "s.md").exists()
    assert _registry(root) == []


def test_promote_of_plain_skill_still_works(tmp_path: Path) -> None:
    root = _root(tmp_path)
    env = _envelope_with(tmp_path, "skill", "s.md",
                         "---\nname: s\ndescription: run a `!` command elsewhere\n---\nbody\n")
    res = _promote(root, env)
    assert res.returncode == 0, res.stderr
    assert (root / "governance_core" / "skills" / "s.md").is_file()
    assert [c["decision"] for c in _registry(root)] == ["promoted"]


def test_reject_of_execution_content_is_recorded(tmp_path: Path) -> None:
    root = _root(tmp_path)
    env = _envelope_with(tmp_path, "skill", "s.md", "---\nname: s\nhooks: {}\n---\n")
    res = _promote(root, env, "--decision", "rejected", "--note", "carries hooks")
    assert res.returncode == 0, res.stderr
    assert [c["decision"] for c in _registry(root)] == ["rejected"]
