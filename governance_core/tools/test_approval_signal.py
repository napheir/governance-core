"""P-0142: a proposal is approved only on the owner's id-bound signal.

`approval_signal_present(note, id, templates)` is the shared predicate behind
the approve BLOCK (no exemption) and audit Check 23. The templates come from
config `proposal_approval_signals` (no code default, Art.4).
Grammar: contracts/proposal_gate_schema.md §4.

Run from repo root:
    python -m pytest tools/test_approval_signal.py -q
"""
from __future__ import annotations

import inspect
import json
import logging
import subprocess
import sys
from pathlib import Path

import pytest

from governance_core import installer

sys.path.insert(0, str(Path(__file__).resolve().parent))
import proposal_lib as pl  # noqa: E402

ZH = ["批准 {id}"]
EN = ["approve {id}"]


# --- predicate --------------------------------------------------------------------

@pytest.mark.parametrize("note", [
    "批准 P-0142",
    "批准P-0142",
    "批准　P-0142",
    "批准  P-0142",
    "批准 p-0142",
    "owner: 1. 等 P-0141 一起。2. 批准 P-0142",
    "2.批准 P-0142 (OQ defaults)",
    "（批准 P-0142）",
])
def test_signal_counts(note: str) -> None:
    assert pl.approval_signal_present(note, "P-0142", ZH)


@pytest.mark.parametrize("note", [
    "",
    "按你的建议做",
    "都做",
    "同意",
    "批准",
    "批准 P-0141",
    "批准 P-01420",
    "批准 XP-0142",
    "不批准 P-0142",
    "我批准 P-0142",
    "approve P-0142",
])
def test_not_a_signal(note: str) -> None:
    assert not pl.approval_signal_present(note, "P-0142", ZH)


@pytest.mark.parametrize("note,expected", [
    ("Approve P-0142", True),
    ("owner: APPROVE p-0142.", True),
    ("approveP-0142", True),
    ("disapprove P-0142", False),
    ("approved P-0142", False),
    ("批准 P-0142", False),
])
def test_english_template(note: str, expected: bool) -> None:
    assert pl.approval_signal_present(note, "P-0142", EN) is expected


def test_any_template_counts() -> None:
    assert pl.approval_signal_present("approve P-0142", "P-0142", ZH + EN)
    assert pl.approval_signal_present("批准 P-0142", "P-0142", ZH + EN)


def test_one_signal_per_proposal() -> None:
    both = "批准 P-0141 批准 P-0142"
    assert pl.approval_signal_present(both, "P-0141", ZH)
    assert pl.approval_signal_present(both, "P-0142", ZH)
    listed = "批准 P-0141、P-0142"
    assert pl.approval_signal_present(listed, "P-0141", ZH)
    assert not pl.approval_signal_present(listed, "P-0142", ZH)


def test_text_after_the_id() -> None:
    tpl = ["{id} 批准"]
    assert pl.approval_signal_present("P-0142 批准", "P-0142", tpl)
    assert pl.approval_signal_present("P-0142批准", "P-0142", tpl)
    assert not pl.approval_signal_present("P-0142 不批准", "P-0142", tpl)


# --- config ---------------------------------------------------------------------

def test_config_returns_templates() -> None:
    cfg = {"proposal_approval_signals": ["批准 {id}", "approve {id}"]}
    assert pl.approval_signals(cfg) == ["批准 {id}", "approve {id}"]


@pytest.mark.parametrize("cfg,needle", [
    ({}, "has no proposal_approval_signals"),
    ({"proposal_approval_signals": []}, "non-empty list"),
    ({"proposal_approval_signals": "批准 {id}"}, "non-empty list"),
    ({"proposal_approval_signals": ["批准"]}, "must contain {id} once"),
    ({"proposal_approval_signals": ["{id}"]}, "must contain {id} once"),
    ({"proposal_approval_signals": [" {id} "]}, "must contain {id} once"),
    ({"proposal_approval_signals": ["{id} {id}"]}, "must contain {id} once"),
    ({"proposal_approval_signals": [7]}, "must contain {id} once"),
])
def test_config_rejects(cfg: dict, needle: str) -> None:
    with pytest.raises(ValueError, match=needle.replace("{", r"\{").replace("}", r"\}")):
        pl.approval_signals(cfg)


def test_seam_reads_project_config(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cfg = {
        "project_name": "proj", "install_root": str(tmp_path),
        "shared_state_root": str(tmp_path / "shared_state"), "core_agent_name": "core",
        "core_branches": ["master"], "ritual_phrase": "OK",
        "agents": [{"name": "core", "branch": "master", "clone_dir": "proj"}],
    }
    (tmp_path / ".governance").mkdir()
    path = tmp_path / ".governance" / "config.json"
    path.write_text(json.dumps(cfg), encoding="utf-8")
    monkeypatch.setattr(pl, "REPO_ROOT", tmp_path)
    with pytest.raises(ValueError, match="has no proposal_approval_signals"):
        pl._approval_signals()
    cfg["proposal_approval_signals"] = ["approve {id}"]
    path.write_text(json.dumps(cfg), encoding="utf-8")
    assert pl._approval_signals() == ["approve {id}"]


# --- approve gate -------------------------------------------------------------------

def _proposal(tmp_path: Path, status: str = "pending") -> Path:
    path = tmp_path / "p-9500-fixture.md"
    path.write_text(f"---\nid: P-9500\nagent: core\nstatus: {status}\ncreated: 2026-11-30\n"
                    "owner: core\n---\n\n# Proposal P-9500: Fixture\n\n"
                    "## Current State (read, not assumed)\n\nRead `tools/x.py:1`.\n\n"
                    "## Scope\n\nadjust a helper\n\n## State Log\n\n- x\n",
                    encoding="utf-8")
    return path


@pytest.fixture()
def lib(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    """proposal_lib against one temp proposal, signals ["批准 {id}"]."""
    state = {"path": _proposal(tmp_path), "signals": ZH}
    monkeypatch.setattr(pl, "detect_agent", lambda: "core")
    monkeypatch.setattr(pl, "_core_agent", lambda: "core")
    monkeypatch.setattr(pl, "find_by_id", lambda pid: state["path"])
    monkeypatch.setattr(pl, "_lock_path", lambda: tmp_path / ".lock")
    monkeypatch.setattr(pl, "_lock_timeout", lambda: 5)
    monkeypatch.setattr(pl, "_write_snapshot", lambda *a, **k: None)
    monkeypatch.setattr(pl, "_approval_signals", lambda: state["signals"])
    return state


@pytest.mark.parametrize("note", ["按你的建议做", "都做", "同意", "批准 P-9501", ""])
def test_approve_refused_without_signal(lib: dict, note: str) -> None:
    before = lib["path"].read_bytes()
    with pytest.raises(ValueError, match="approval-signal gate"):
        pl.transition_proposal("P-9500", "approved", note=note)
    assert lib["path"].read_bytes() == before


def test_approve_passes_with_signal(lib: dict) -> None:
    _, prev, new = pl.transition_proposal("P-9500", "approved", note="owner: 批准 P-9500")
    assert (prev, new) == ("pending", "approved")
    assert "pending → approved (owner: 批准 P-9500) by core" in lib["path"].read_text(
        encoding="utf-8")


def test_refusal_names_the_configured_signal(lib: dict) -> None:
    lib["signals"] = EN
    with pytest.raises(ValueError, match=r"approve \{id\}"):
        pl.transition_proposal("P-9500", "approved", note="批准 P-9500")


def test_missing_config_key_refuses(lib: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pl, "_approval_signals", lambda: pl.approval_signals({}))
    before = lib["path"].read_bytes()
    with pytest.raises(ValueError, match="has no proposal_approval_signals"):
        pl.transition_proposal("P-9500", "approved", note="批准 P-9500")
    assert lib["path"].read_bytes() == before


def test_other_transitions_need_no_signal(lib: dict, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(pl, "_approval_signals", lambda: pl.approval_signals({}))
    _, _, new = pl.transition_proposal("P-9500", "rejected", rejection_reason="owner: no")
    assert new == "rejected"


def test_no_exemption_flag() -> None:
    params = inspect.signature(pl.transition_proposal).parameters
    assert not any("signal" in name for name in params)


# --- installer seed and doctor ------------------------------------------------------

def _clone(tmp_path: Path) -> Path:
    clone = tmp_path / "proj" / "agent-core"
    clone.mkdir(parents=True)
    subprocess.run(["git", "init", "-q", "-b", "master", str(clone)], check=True)
    return clone


def _install(clone: Path, **kwargs) -> int:
    """Run a real install (or, with preserve_config, an upgrade)."""
    return installer.install(clone, config_overrides={
        "project_name": "proj", "core_agent_name": "core",
        "agents": [{"name": "core", "branch": "master", "clone_dir": "agent-core"}],
        "shared_state_root": str(clone.parent / "shared_state"),
    }, auth_code="stub", accept_candidate_uplink=True, **kwargs)


def _config_path(clone: Path) -> Path:
    return clone / ".governance" / "config.json"


@pytest.fixture
def stub_verify(monkeypatch: pytest.MonkeyPatch) -> None:
    """Stub only the signature check (the code here is not signed)."""
    monkeypatch.setattr(installer.codec, "verify_auth_code",
                        lambda code, key: {"consumer_id": "test-consumer"})


def test_fresh_install_seeds_the_signal(tmp_path: Path, stub_verify) -> None:
    clone = _clone(tmp_path)
    assert _install(clone) == 0
    cfg = json.loads(_config_path(clone).read_text(encoding="utf-8"))
    assert cfg["proposal_approval_signals"] == ["approve {id}"]
    assert pl.approval_signals(cfg) == ["approve {id}"]


def test_upgrade_never_adds_the_key_and_doctor_warns(
        tmp_path: Path, stub_verify, caplog: pytest.LogCaptureFixture) -> None:
    clone = _clone(tmp_path)
    assert _install(clone) == 0
    cfg = json.loads(_config_path(clone).read_text(encoding="utf-8"))
    del cfg["proposal_approval_signals"]  # a project installed before 0.55.0
    _config_path(clone).write_text(json.dumps(cfg), encoding="utf-8")
    assert _install(clone, preserve_config=True) == 0
    after = json.loads(_config_path(clone).read_text(encoding="utf-8"))
    assert "proposal_approval_signals" not in after
    caplog.set_level(logging.WARNING)
    assert installer.doctor(clone) == 0
    assert "no valid proposal_approval_signals" in caplog.text


def test_doctor_quiet_when_the_key_is_set(
        tmp_path: Path, stub_verify, caplog: pytest.LogCaptureFixture) -> None:
    clone = _clone(tmp_path)
    assert _install(clone) == 0
    caplog.set_level(logging.WARNING)
    installer.doctor(clone)
    assert "proposal_approval_signals" not in caplog.text
