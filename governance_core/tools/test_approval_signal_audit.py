"""P-0142 Phase 2: audit Check 23 re-checks approvals after the fact.

(a) Every in-flight or archived `pending → approved` State Log line on or
after APPROVAL_SIGNAL_CUTOVER must quote the owner's id-bound signal (the
same `approval_signal_present` predicate as the approve BLOCK).
(b) Multi-agent only: a journal pending->approved less than
SAME_TURN_APPROVAL_SEC after the same file's draft->pending is flagged as a
likely same-turn approval. WARN only.

Run from repo root:
    python -m pytest tools/test_approval_signal_audit.py -q
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from governance_core import ownership

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_proposals as ap  # noqa: E402

CUT = ap.APPROVAL_SIGNAL_CUTOVER
BEFORE = "2026-11-29"
assert BEFORE < CUT


def _config(root: Path, signals: list | None = ["批准 {id}"]) -> None:
    cfg = {
        "project_name": "proj", "install_root": str(root.parent),
        "shared_state_root": str(root / "shared_state"), "core_agent_name": "core",
        "core_branches": ["master"], "ritual_phrase": "OK",
        "agents": [{"name": "core", "branch": "master", "clone_dir": root.name}],
    }
    if signals is not None:
        cfg["proposal_approval_signals"] = signals
    (root / ".governance").mkdir(parents=True, exist_ok=True)
    (root / ".governance" / "config.json").write_text(json.dumps(cfg), encoding="utf-8")


def _proposal(path: Path, pid: str, log: list) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\nid: {pid}\nagent: core\nstatus: approved\ncreated: {BEFORE}\n"
                    f"approved_at: {CUT}\n---\n\n# Proposal {pid}: Fixture\n\n"
                    "## State Log\n\n" + "\n".join(log) + "\n", encoding="utf-8")
    return path


@pytest.fixture()
def root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A project root with config; no journal unless a test writes one."""
    proj = tmp_path / "proj"
    _config(proj)
    journal_dir = tmp_path / "journal"
    journal_dir.mkdir()
    monkeypatch.setattr(ownership, "shared_root", lambda project_root: journal_dir)
    return proj


def _regions(in_flight: list = (), archive: list = ()) -> dict:
    return {"in-flight": list(in_flight), "archive": list(archive), "legacy": []}


def _inflight(root: Path, name: str) -> Path:
    return root / "shared_state" / "proposals" / "core" / name


# --- (a) State Log signal ------------------------------------------------------

def test_approval_without_signal_warns(root: Path) -> None:
    p = _proposal(_inflight(root, "p-9600-x.md"), "P-9600",
                  [f"- {CUT}: pending → approved (owner: 按你的建议做) by core"])
    warns = ap._check_approval_signals(_regions([p]), root)
    assert len(warns) == 1
    assert "p-9600-x.md" in warns[0] and "without the owner's signal for P-9600" in warns[0]


def test_approval_with_signal_is_quiet(root: Path) -> None:
    p = _proposal(_inflight(root, "p-9601-x.md"), "P-9601",
                  [f"- {CUT}: pending → approved (owner: 批准 P-9601 (defaults)) by core"])
    assert ap._check_approval_signals(_regions([p]), root) == []


def test_signal_for_another_id_warns(root: Path) -> None:
    p = _proposal(_inflight(root, "p-9602-x.md"), "P-9602",
                  [f"- {CUT}: pending → approved (owner: 批准 P-9601) by core"])
    assert len(ap._check_approval_signals(_regions([p]), root)) == 1


def test_pre_cutover_approval_is_grandfathered(root: Path) -> None:
    p = _proposal(_inflight(root, "p-9603-x.md"), "P-9603",
                  [f"- {BEFORE}: pending → approved (owner: 都做) by core"])
    assert ap._check_approval_signals(_regions([p]), root) == []


def test_archive_is_checked(root: Path) -> None:
    p = _proposal(root / "proposals" / "_archive" / "2026" / "p-9604-x.md", "P-9604",
                  [f"- {CUT}: pending → approved (同意) by core"])
    warns = ap._check_approval_signals(_regions(archive=[p]), root)
    assert len(warns) == 1 and "p-9604-x.md" in warns[0]


def test_ascii_arrow_counts(root: Path) -> None:
    p = _proposal(_inflight(root, "p-9605-x.md"), "P-9605",
                  [f"- {CUT}: pending -> approved (ok) by core"])
    assert len(ap._check_approval_signals(_regions([p]), root)) == 1


def test_other_transitions_are_ignored(root: Path) -> None:
    p = _proposal(_inflight(root, "p-9606-x.md"), "P-9606",
                  [f"- {CUT}: draft → pending (submit for review) by core",
                   f"- {CUT}: approved → in-progress (Phase 1 start) by core"])
    assert ap._check_approval_signals(_regions([p]), root) == []


def test_missing_config_key_warns_once(tmp_path: Path, root: Path) -> None:
    _config(root, signals=None)
    p = _proposal(_inflight(root, "p-9607-x.md"), "P-9607",
                  [f"- {CUT}: pending → approved (ok) by core"])
    warns = ap._check_approval_signals(_regions([p]), root)
    assert len(warns) == 1
    assert "approvals cannot be checked" in warns[0]
    assert "proposal_approval_signals" in warns[0]


# --- (b) same-turn timing from the journal --------------------------------------

def _journal(root: Path, records: list) -> None:
    path = ownership.shared_root(root) / ownership.JOURNAL_NAME
    path.write_text("\n".join(json.dumps(r) for r in records) + "\n", encoding="utf-8")


def _rec(ts: str, op: str, rel: str = "proposals/content/p-0077-x.md") -> dict:
    return {"ts": ts, "actor": "content", "op": op, "path": rel,
            "sha_before": "a", "sha_after": "b", "via": "lib"}


def test_fast_approval_warns(root: Path) -> None:
    _journal(root, [_rec(f"{CUT}T08:00:00Z", "create"),
                    _rec(f"{CUT}T08:00:10Z", "transition draft->pending"),
                    _rec(f"{CUT}T08:00:11Z", "transition pending->approved")])
    warns = ap._check_approval_signals(_regions(), root)
    assert len(warns) == 1
    assert "p-0077-x.md approved 1 s after submit" in warns[0]
    assert "a quick genuine reply is possible" in warns[0]


def test_gate_landing_day_is_grandfathered(root: Path) -> None:
    """The gate shipped during 2026-11-30; deva-vani approved P-0072 to P-0077
    that day before upgrading, so that day is not re-checked."""
    day = "2026-11-30"
    assert ap.APPROVAL_SIGNAL_CUTOVER > day
    p = _proposal(_inflight(root, "p-9608-x.md"), "P-9608",
                  [f"- {day}: pending → approved (owner: 都做) by core"])
    _journal(root, [_rec(f"{day}T08:00:10Z", "transition draft->pending"),
                    _rec(f"{day}T08:00:11Z", "transition pending->approved")])
    assert ap._check_approval_signals(_regions([p]), root) == []


def test_later_approval_is_quiet(root: Path) -> None:
    _journal(root, [_rec(f"{CUT}T08:00:10Z", "transition draft->pending"),
                    _rec(f"{CUT}T08:10:10Z", "transition pending->approved")])
    assert ap._check_approval_signals(_regions(), root) == []


def test_threshold_boundary(root: Path) -> None:
    gap = ap.SAME_TURN_APPROVAL_SEC
    _journal(root, [_rec(f"{CUT}T08:00:00Z", "transition draft->pending", "a.md"),
                    _rec(f"{CUT}T08:{gap // 60:02d}:{gap % 60:02d}Z",
                         "transition pending->approved", "a.md"),
                    _rec(f"{CUT}T09:00:00Z", "transition draft->pending", "b.md"),
                    _rec(f"{CUT}T09:{(gap - 1) // 60:02d}:{(gap - 1) % 60:02d}Z",
                         "transition pending->approved", "b.md")])
    warns = ap._check_approval_signals(_regions(), root)
    assert len(warns) == 1 and "b.md" in warns[0]


def test_pre_cutover_journal_is_grandfathered(root: Path) -> None:
    _journal(root, [_rec(f"{BEFORE}T08:00:10Z", "transition draft->pending"),
                    _rec(f"{BEFORE}T08:00:11Z", "transition pending->approved")])
    assert ap._check_approval_signals(_regions(), root) == []


def test_bad_journal_lines_are_skipped(root: Path) -> None:
    path = ownership.shared_root(root) / ownership.JOURNAL_NAME
    path.write_text("not json\n" + json.dumps({"ts": "bad", "op": "x", "path": "p"}) + "\n"
                    + json.dumps({"op": "transition pending->approved"}) + "\n",
                    encoding="utf-8")
    assert ap._check_approval_signals(_regions(), root) == []


def test_no_journal_is_quiet(root: Path) -> None:
    assert ap._check_approval_signals(_regions(), root) == []
