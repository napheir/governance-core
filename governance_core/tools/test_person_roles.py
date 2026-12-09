"""P-0145: people, roles and the approver check.

A project lists its people in config `people`; a clone's person is the
`holder` signed into its authorization code. Approve refuses a person whose
role does not cover the proposal, and audit Check 24 warns about such an
approval found in a State Log. Without `people` nothing changes.
Contracts: shared_state_ownership.md §3, proposal_gate_schema.md §4,
authorization_schema.md §1.1.

Run from repo root:
    python -m pytest tools/test_person_roles.py -q
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

from governance_core import auth, installer, people
from governance_core.auth import codec, store

sys.path.insert(0, str(Path(__file__).resolve().parent))
import audit_proposals as ap  # noqa: E402
import proposal_lib as pl  # noqa: E402

FEED = "https://example.invalid/revocation.json"
AGENTS = [{"name": "core", "branch": "master", "clone_dir": "proj"},
          {"name": "content", "branch": "content", "clone_dir": "proj-content"},
          {"name": "platform", "branch": "platform", "clone_dir": "proj-platform"}]
PEOPLE = [{"name": "dv-1", "agents": ["core", "content"], "governance": True},
          {"name": "dv-2", "agents": ["platform"], "governance": False}]
SIGNALS = ["批准 {id}"]


def _cfg(**extra) -> dict:
    """A full config for a temp project, plus `extra` keys."""
    cfg = {"project_name": "proj", "install_root": ".",
           "shared_state_root": "../shared_state", "core_agent_name": "core",
           "core_branches": ["master"], "ritual_phrase": "OK", "agents": AGENTS,
           "proposal_approval_signals": SIGNALS}
    cfg.update(extra)
    return cfg


# --- config validation --------------------------------------------------------------

def test_no_people_key_means_one_person() -> None:
    assert people.load_people(_cfg()) is None
    assert people.current_person(Path("."), _cfg()) is None


def test_valid_people_load() -> None:
    assert people.load_people(_cfg(people=PEOPLE)) == PEOPLE


@pytest.mark.parametrize("bad,match", [
    ([], "non-empty list"),
    ({"name": "dv-1"}, "non-empty list"),
    ([{"name": "dv-1", "agents": ["core"]}], "exactly name, agents and governance"),
    ([{"name": "dv-1", "agents": ["core"], "governance": True, "x": 1}], "exactly"),
    ([{"name": "DV 1", "agents": ["core"], "governance": True}], "must match"),
    ([{"name": "dv-1", "agents": ["core"], "governance": True},
      {"name": "dv-1", "agents": [], "governance": False}], "listed twice"),
    ([{"name": "dv-1", "agents": ["core"], "governance": "yes"}], "true or false"),
    ([{"name": "dv-1", "agents": ["nobody"], "governance": True}], "not a configured agent"),
    ([{"name": "dv-1", "agents": ["core"], "governance": True},
      {"name": "dv-2", "agents": ["core"], "governance": False}], "owned by both"),
    ([{"name": "dv-1", "agents": ["core"], "governance": False}], "at least one person"),
])
def test_malformed_people_refused(bad, match: str) -> None:
    with pytest.raises(people.PeopleError, match=match):
        people.load_people(_cfg(people=bad))


# --- who may approve what -------------------------------------------------------------

@pytest.mark.parametrize("person,fm,tokens,allowed", [
    ("dv-1", {"agent": "core"}, ["contracts/x.md"], True),
    ("dv-1", {"agent": "platform"}, [], True),
    ("dv-2", {"agent": "platform"}, ["tools/x.py"], True),
    ("dv-2", {"agent": "core"}, [], False),
    ("dv-2", {"agent": "content"}, [], False),
    ("dv-2", {"agent": "platform"}, ["contracts/x.md"], False),
    ("dv-2", {"agent": "platform"}, ["governance_core/contracts/x.md"], False),
    ("dv-2", {"agent": "platform"}, ["agent_rules/platform.allow.txt"], False),
    ("dv-2", {"agent": "platform"}, ["constitution/total.md"], False),
    ("dv-2", {"agent": "platform", "handoff_to": "content"}, [], False),
    ("dv-9", {"agent": "platform"}, [], False),
])
def test_may_approve(person: str, fm: dict, tokens: list, allowed: bool) -> None:
    ok, reason = people.may_approve(PEOPLE, person, fm, tokens)
    assert ok is allowed
    assert bool(reason) is not allowed


# --- the person comes from the signed code ---------------------------------------------

@pytest.fixture()
def keys(monkeypatch: pytest.MonkeyPatch) -> dict:
    """A throwaway signing key that the package trusts for this test."""
    seed = auth.generate_seed()
    monkeypatch.setattr(codec, "load_bundled_public_key",
                        lambda: auth.public_key_from_seed(seed))
    people._verified_holder.cache_clear()
    yield {"seed": seed}
    people._verified_holder.cache_clear()


def _code(seed: bytes, holder: str | None) -> str:
    payload = codec.canonical_payload("acme", "2026-12-08", "2099-01-01",
                                      revocation_feed_url=FEED, max_offline_days=30,
                                      holder=holder)
    return codec.make_auth_code(payload, seed)


def test_person_is_the_code_holder(tmp_path: Path, keys: dict) -> None:
    store.write_code(tmp_path, _code(keys["seed"], "dv-2"))
    assert people.resolve_person(tmp_path, PEOPLE) == "dv-2"
    assert people.current_person(tmp_path, _cfg(people=PEOPLE)) == "dv-2"


def test_code_without_holder(tmp_path: Path, keys: dict) -> None:
    store.write_code(tmp_path, _code(keys["seed"], None))
    with pytest.raises(people.PeopleError, match="--holder"):
        people.resolve_person(tmp_path, PEOPLE)
    assert people.current_person(tmp_path, _cfg(people=PEOPLE)) == people.UNKNOWN_PERSON


def test_holder_not_listed(tmp_path: Path, keys: dict) -> None:
    store.write_code(tmp_path, _code(keys["seed"], "dv-9"))
    with pytest.raises(people.PeopleError, match="does not list"):
        people.resolve_person(tmp_path, PEOPLE)


def test_no_code_or_forged_code(tmp_path: Path, keys: dict) -> None:
    with pytest.raises(people.PeopleError, match="no authorization code"):
        people.resolve_person(tmp_path, PEOPLE)
    store.write_code(tmp_path, _code(auth.generate_seed(), "dv-1"))
    with pytest.raises(people.PeopleError, match="does not verify"):
        people.resolve_person(tmp_path, PEOPLE)
    # Records only decode (auth-guard verifies the code on every tool call);
    # the approve gate verifies, as above.
    assert people.current_person(tmp_path, _cfg(people=PEOPLE)) == "dv-1"


# --- the approve gate -------------------------------------------------------------------

def _proposal(tmp_path: Path, agent: str, scope: str = "adjust a helper") -> Path:
    path = tmp_path / "p-9600-fixture.md"
    path.write_text(f"---\nid: P-9600\nagent: {agent}\nstatus: pending\n"
                    "created: 2026-12-08\nowner: core\n---\n\n"
                    "# Proposal P-9600: Fixture\n\n"
                    "## Current State (read, not assumed)\n\nRead `tools/x.py:1`.\n\n"
                    f"## Scope\n\n{scope}\n\n## State Log\n\n- x\n",
                    encoding="utf-8")
    return path


@pytest.fixture()
def lib(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict:
    """proposal_lib on one temp proposal; the clone's holder is state["holder"]."""
    state = {"path": _proposal(tmp_path, "platform"), "holder": "dv-2",
             "cfg": _cfg(people=PEOPLE)}
    monkeypatch.setattr(pl, "detect_agent", lambda: "core")
    monkeypatch.setattr(pl, "_core_agent", lambda: "core")
    monkeypatch.setattr(pl, "find_by_id", lambda pid: state["path"])
    monkeypatch.setattr(pl, "_lock_path", lambda: tmp_path / ".lock")
    monkeypatch.setattr(pl, "_lock_timeout", lambda: 5)
    monkeypatch.setattr(pl, "_write_snapshot", lambda *a, **k: None)
    monkeypatch.setattr(pl, "_approval_signals", lambda: SIGNALS)
    monkeypatch.setattr(pl, "_project_cfg", lambda: state["cfg"])
    monkeypatch.setattr(people, "code_holder", lambda root, verify=True: state["holder"])
    return state


def test_owner_of_the_agent_approves(lib: dict) -> None:
    pl.transition_proposal("P-9600", "approved", note="批准 P-9600")
    text = lib["path"].read_text(encoding="utf-8")
    assert "pending → approved (批准 P-9600) by core (dv-2)" in text


@pytest.mark.parametrize("agent,scope,match", [
    ("core", "adjust a helper", "not one of dv-2's agents"),
    ("platform", "edit `contracts/x.md`", "touches contracts/"),
])
def test_role_refuses(lib: dict, tmp_path: Path, agent: str, scope: str, match: str) -> None:
    lib["path"] = _proposal(tmp_path, agent, scope)
    before = lib["path"].read_bytes()
    with pytest.raises(PermissionError, match=match):
        pl.transition_proposal("P-9600", "approved", note="批准 P-9600")
    assert lib["path"].read_bytes() == before


def test_governance_person_approves_anything(lib: dict, tmp_path: Path) -> None:
    lib["path"] = _proposal(tmp_path, "core", "edit `contracts/x.md`")
    lib["holder"] = "dv-1"
    pl.transition_proposal("P-9600", "approved", note="批准 P-9600",
                           allow_thin_spec=True)
    assert "by core (dv-1)" in lib["path"].read_text(encoding="utf-8")


def test_code_without_holder_cannot_approve(lib: dict) -> None:
    lib["holder"] = None
    before = lib["path"].read_bytes()
    with pytest.raises(PermissionError, match="--holder"):
        pl.transition_proposal("P-9600", "approved", note="批准 P-9600")
    assert lib["path"].read_bytes() == before


def test_other_transitions_record_unknown_person(lib: dict) -> None:
    lib["holder"] = None
    pl.transition_proposal("P-9600", "rejected", rejection_reason="owner: no")
    assert "by core (unknown)" in lib["path"].read_text(encoding="utf-8")


def test_without_people_nothing_changes(lib: dict) -> None:
    lib["cfg"] = _cfg()
    lib["holder"] = None
    pl.transition_proposal("P-9600", "approved", note="批准 P-9600")
    text = lib["path"].read_text(encoding="utf-8")
    assert text.rstrip().endswith("pending → approved (批准 P-9600) by core")


# --- audit Check 24, Check 12 retired ---------------------------------------------------

def _project(tmp_path: Path, cfg: dict) -> Path:
    root = tmp_path / "proj"
    (root / ".governance").mkdir(parents=True)
    (root / ".governance" / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
    return root


def _approved(root: Path, name: str, agent: str, line: str) -> Path:
    path = root / name
    path.write_text(f"---\nid: P-9601\nagent: {agent}\nstatus: approved\n"
                    "created: 2026-12-08\nowner: core\n---\n\n# Proposal P-9601: X\n\n"
                    f"## Scope\n\nadjust a helper\n\n## State Log\n\n{line}\n",
                    encoding="utf-8")
    return path


def test_check24_warns_on_approver_outside_role(tmp_path: Path) -> None:
    root = _project(tmp_path, _cfg(people=PEOPLE))
    bad = _approved(root, "p-9601-a.md", "core",
                    "- 2026-12-09: pending → approved (批准 P-9601) by core (dv-2)")
    good = _approved(root, "p-9602-b.md", "platform",
                     "- 2026-12-09: pending → approved (批准 P-9601) by core (dv-2)")
    old = _approved(root, "p-9603-c.md", "core",
                    "- 2026-12-01: pending → approved (批准 P-9601) by core")
    warnings = ap._check_approver_roles(
        {"in-flight": [bad, good], "archive": [old], "legacy": []}, root)
    assert len(warnings) == 1
    assert "p-9601-a.md" in warnings[0] and "dv-2" in warnings[0]


def test_check24_is_silent_without_people(tmp_path: Path) -> None:
    root = _project(tmp_path, _cfg())
    bad = _approved(root, "p-9601-a.md", "core",
                    "- 2026-12-09: pending → approved (批准 P-9601) by core (dv-2)")
    assert ap._check_approver_roles({"in-flight": [bad], "archive": [],
                                     "legacy": []}, root) == []


def test_check12_is_retired() -> None:
    source = Path(ap.__file__).read_text(encoding="utf-8")
    assert "_check_archive_author_match" not in source
    assert "napheir" not in source


# --- doctor ----------------------------------------------------------------------------

def test_doctor_names_the_person(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(people, "code_holder", lambda root, verify=True: "dv-2")
    assert installer.collaboration_findings(tmp_path, _cfg(people=PEOPLE)) == [
        (True, "person: dv-2 (agents: platform; approves: own agents only)")]
    monkeypatch.setattr(people, "code_holder", lambda root, verify=True: None)
    [(ok, text)] = installer.collaboration_findings(tmp_path, _cfg(people=PEOPLE))
    assert not ok and "cannot approve" in text
    assert installer.collaboration_findings(tmp_path, _cfg()) == []
