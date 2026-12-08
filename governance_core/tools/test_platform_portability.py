"""P-0144 Phase 1: case handling on macOS, relative config paths.

macOS volumes are case-insensitive by default, but on POSIX os.path.normcase
does nothing and realpath keeps the given case. A check that leads to a BLOCK
must therefore compare case-insensitively on every OS; a check that leads to
an ALLOW keeps the OS's own compare, so a case variant never widens access.
These tests simulate macOS on any host by patching os.path.normcase to
posixpath.normcase and os.path.realpath to a non-canonicalizing abspath.

A relative shared_state_root / install_root in .governance/config.json joins
the project root (governance_core.config.project_path), the same rule as the
hooks' _guard_common.shared_state_root, so one tracked config serves clones
on several machines and nothing depends on the current working directory.

Phase 2: every gc hook command names `python` (installer.HOOK_PYTHON); doctor
WARNs when it is not on PATH or cannot import governance_core. The user-level
guard may run under macOS's python3 3.9, so its two files keep 3.9 grammar.

Run from repo root:
    python -m pytest tools/test_platform_portability.py -q
"""
from __future__ import annotations

import ast
import importlib.util
import json
import logging
import os
import posixpath
import subprocess
import sys
from pathlib import Path

import pytest

from governance_core import config as gc_config
from governance_core import installer

_HERE = Path(__file__).resolve().parent
_GUARD_COMMON = next(p for p in (_HERE.parent / "hooks" / "_guard_common.py",
                                 _HERE.parent / ".claude" / "hooks" / "_guard_common.py")
                     if p.is_file())


def _load_gc():
    spec = importlib.util.spec_from_file_location("_gc_portability_test", _GUARD_COMMON)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gc = _load_gc()
AGENTS = [{"name": "core", "branch": "master", "clone_dir": "agent-core"},
          {"name": "platform", "branch": "feature/platform", "clone_dir": "agent-platform"},
          {"name": "content", "branch": "feature/content", "clone_dir": "agent-content"}]


@pytest.fixture()
def macos(monkeypatch: pytest.MonkeyPatch) -> None:
    """POSIX path semantics: normcase keeps case, realpath does not canonicalize."""
    monkeypatch.setattr(os.path, "normcase", posixpath.normcase)
    monkeypatch.setattr(os.path, "realpath",
                        lambda p, strict=False: os.path.normpath(os.path.abspath(p)))


def _project(tmp_path: Path, shared_value: str | None = None) -> dict:
    proj = tmp_path / "proj"
    clone = proj / "agent-content"
    (clone / ".governance").mkdir(parents=True)
    shared = proj / "shared_state"
    cfg = {"project_name": "proj", "install_root": str(tmp_path),
           "shared_state_root": shared_value or str(shared),
           "core_agent_name": "core", "core_branches": ["master"],
           "ritual_phrase": "OK", "agents": AGENTS,
           "shared_state_partitions": ["todos/{agent}/**"],
           "shared_state_lib_only": ["todos/_id_ledger.json*"]}
    (clone / ".governance" / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
    return {"proj": proj, "clone": clone, "shared": shared}


def _swapcase_root(path: Path, root: Path) -> str:
    """`path` with the case of `root`'s last component swapped."""
    s = str(path)
    flipped = str(root.parent / root.name.swapcase())
    return flipped + s[len(str(root)):]


# --- shared_state classification ---------------------------------------------------

def test_exact_own_partition_is_own(tmp_path: Path, macos: None) -> None:
    p = _project(tmp_path)
    kind, _ = gc.shared_state_access(str(p["shared"] / "proposals" / "content" / "x.md"),
                                     "content", str(p["clone"]))
    assert kind == "own"


@pytest.mark.parametrize("rel,kind", [
    ("NOTICES/x.json", "lib-only"),
    ("_JOURNAL.jsonl", "lib-only"),
    ("todos/_ID_LEDGER.json", "lib-only"),
    ("proposals/PLATFORM/x.md", "foreign"),
    ("todos/Platform/t.md", "foreign"),
])
def test_case_variant_inside_shared_state_is_classified_for_a_block(
        tmp_path: Path, macos: None, rel: str, kind: str) -> None:
    p = _project(tmp_path)
    got, _ = gc.shared_state_access(str(p["shared"] / rel), "content", str(p["clone"]))
    assert got == kind


def test_case_variant_of_own_partition_is_not_own(tmp_path: Path, macos: None) -> None:
    p = _project(tmp_path)
    got, _ = gc.shared_state_access(str(p["shared"] / "proposals" / "Content" / "x.md"),
                                    "content", str(p["clone"]))
    assert got == "other"  # the allow side stays exact on POSIX


@pytest.mark.parametrize("rel,kind", [
    ("notices/x.json", "lib-only"),
    ("proposals/platform/x.md", "foreign"),
    ("proposals/content/x.md", "other"),  # never "own" through a case-variant root
    ("misc/x.md", "other"),
])
def test_case_variant_of_the_root_is_still_shared_state(
        tmp_path: Path, macos: None, rel: str, kind: str) -> None:
    p = _project(tmp_path)
    target = _swapcase_root(p["shared"] / rel, p["shared"])
    got, got_rel = gc.shared_state_access(target, "content", str(p["clone"]))
    assert (got, got_rel) == (kind, rel)


def test_unrelated_path_is_outside(tmp_path: Path, macos: None) -> None:
    p = _project(tmp_path)
    got, _ = gc.shared_state_access(str(tmp_path / "elsewhere" / "x.md"), "content",
                                    str(p["clone"]))
    assert got == "outside"


# --- execution-file targets -------------------------------------------------------

def test_case_variant_clone_path_is_still_an_execution_file(
        tmp_path: Path, macos: None) -> None:
    p = _project(tmp_path)
    target = _swapcase_root(p["clone"] / ".claude" / "agents" / "x.md", p["clone"])
    assert gc.execution_target_kind(target, str(p["clone"]), str(tmp_path / "home")) == "agent"


def test_case_variant_home_path_is_still_a_user_execution_file(
        tmp_path: Path, macos: None) -> None:
    p = _project(tmp_path)
    home = tmp_path / "home"
    home.mkdir()
    target = _swapcase_root(home / ".claude" / "hooks" / "x.py", home)
    assert gc.execution_target_kind(target, str(p["clone"]), str(home)) == "guard"


# --- relative config paths --------------------------------------------------------

def test_project_path_joins_relative_and_keeps_absolute(tmp_path: Path) -> None:
    root = tmp_path / "proj" / "agent-core"
    assert gc_config.project_path(root, "../shared_state") == tmp_path / "proj" / "shared_state"
    absolute = str(tmp_path / "x")
    assert gc_config.project_path(root, absolute) == Path(absolute)


def test_relative_shared_state_root_ignores_the_cwd(tmp_path: Path,
                                                    monkeypatch: pytest.MonkeyPatch) -> None:
    p = _project(tmp_path, shared_value="../shared_state")
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    monkeypatch.chdir(elsewhere)
    cfg = gc_config.load_config(p["clone"])
    assert cfg.shared_state_root == p["shared"]
    paths = gc_config.load_proposals_config(p["clone"])
    assert Path(paths["shared_state_proposals_dir"]) == p["shared"] / "proposals"
    assert Path(paths["id_ledger_path"]) == p["shared"] / "proposals" / "_id_ledger.json"


def test_hooks_and_config_agree_on_a_relative_root(tmp_path: Path,
                                                   monkeypatch: pytest.MonkeyPatch) -> None:
    p = _project(tmp_path, shared_value="../shared_state")
    monkeypatch.chdir(tmp_path)
    assert Path(gc.shared_state_root(str(p["clone"]))) == gc_config.load_config(
        p["clone"]).shared_state_root


def test_boundary_anchor_wanted_with_a_relative_root(tmp_path: Path,
                                                     monkeypatch: pytest.MonkeyPatch) -> None:
    p = _project(tmp_path, shared_value="../shared_state")
    monkeypatch.chdir(tmp_path)  # a CWD where "../shared_state" points elsewhere
    cfg = json.loads((p["clone"] / ".governance" / "config.json").read_text(encoding="utf-8"))
    assert installer._boundary_anchor_wanted(p["clone"], cfg) is True


# --- Phase 2: the hook interpreter ------------------------------------------------

def _which_without_hook_python(monkeypatch: pytest.MonkeyPatch) -> None:
    real_which = installer.shutil.which
    monkeypatch.setattr(installer.shutil, "which",
                        lambda name, *a, **k: None if name == installer.HOOK_PYTHON
                        else real_which(name, *a, **k))


def _which_hook_python_is(monkeypatch: pytest.MonkeyPatch, path: str) -> None:
    real_which = installer.shutil.which
    monkeypatch.setattr(installer.shutil, "which",
                        lambda name, *a, **k: path if name == installer.HOOK_PYTHON
                        else real_which(name, *a, **k))


def test_missing_hook_python_warns(monkeypatch: pytest.MonkeyPatch) -> None:
    _which_without_hook_python(monkeypatch)
    ok, text = installer.hook_python_finding()
    assert not ok
    assert f"no `{installer.HOOK_PYTHON}` on PATH" in text
    assert installer.NEW_MACHINE_DOC in text


def test_hook_python_with_the_package_reports_its_version(
        monkeypatch: pytest.MonkeyPatch) -> None:
    import governance_core
    _which_hook_python_is(monkeypatch, sys.executable)
    ok, text = installer.hook_python_finding()
    assert ok, text
    assert sys.executable in text and governance_core.__version__ in text


def test_hook_python_without_the_package_warns(monkeypatch: pytest.MonkeyPatch) -> None:
    _which_hook_python_is(monkeypatch, sys.executable)
    monkeypatch.setattr(installer, "HOOK_PYTHON_PROBE",
                        installer.HOOK_PYTHON_PROBE.replace(
                            "import governance_core;",
                            "import governance_core_absent_p0144 as governance_core;"))
    ok, text = installer.hook_python_finding()
    assert not ok
    assert "cannot import governance_core" in text


def test_probe_ignores_a_package_copy_in_the_cwd(tmp_path: Path,
                                                 monkeypatch: pytest.MonkeyPatch) -> None:
    """A hook does not see the cwd, so a cwd copy must not decide the result."""
    fake = tmp_path / "governance_core"
    fake.mkdir()
    (fake / "__init__.py").write_text("raise ImportError('cwd copy')\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    _which_hook_python_is(monkeypatch, sys.executable)
    ok, text = installer.hook_python_finding()
    assert ok, text


@pytest.fixture
def stub_verify(monkeypatch: pytest.MonkeyPatch) -> None:
    """Stub only the signature check (the code here is not signed)."""
    monkeypatch.setattr(installer.codec, "verify_auth_code",
                        lambda code, key: {"consumer_id": "test-consumer"})


def test_installed_hooks_use_hook_python_and_doctor_warns_without_it(
        tmp_path: Path, stub_verify, monkeypatch: pytest.MonkeyPatch,
        caplog: pytest.LogCaptureFixture) -> None:
    clone = tmp_path / "proj" / "agent-core"
    clone.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "master", str(clone)], check=True)
    assert installer.install(clone, config_overrides={
        "project_name": "proj", "core_agent_name": "core",
        "agents": [{"name": "core", "branch": "master", "clone_dir": "agent-core"}],
        "shared_state_root": "../shared_state",
    }, auth_code="stub", accept_candidate_uplink=True) == 0
    settings = json.loads((clone / ".claude" / "settings.local.json").read_text(
        encoding="utf-8"))
    commands = [h["command"] for groups in settings["hooks"].values()
                for g in groups for h in g["hooks"]]
    assert commands and all(c.startswith(installer.HOOK_PYTHON + " ") for c in commands)
    _which_without_hook_python(monkeypatch)
    caplog.set_level(logging.WARNING)
    assert installer.doctor(clone) == 0  # WARN only
    assert f"no `{installer.HOOK_PYTHON}` on PATH" in caplog.text


# --- Phase 2: the user-level guard under an older python3 -------------------------

@pytest.mark.parametrize("name", ["session-boundary-guard.py", "derive_session_boundary.py"])
def test_user_level_guard_parses_under_python_39(name: str) -> None:
    """macOS ships python3 3.9; a guard that fails to parse there exits non-2
    and blocks nothing, so the user-level guard files keep 3.9 grammar.

    feature_version is best effort: it rejects `match` but not every 3.10+
    form (parenthesized context managers pass), so it is a tripwire, not a
    3.9 run."""
    source = (_HERE / name).read_text(encoding="utf-8")
    ast.parse(source, filename=name, feature_version=(3, 9))
