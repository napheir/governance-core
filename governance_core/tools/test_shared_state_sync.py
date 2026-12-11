"""P-0145: shared_state sync points, against a fake backend on two machines.

Each "machine" is a temp project with its own shared_state folder; a third
folder plays the server. The fake backend (written into each project, as a
consumer would) copies files between the local folder and the server, holds
a server-side lock, and can be told to fail its pull or its push.
Contract: contracts/shared_state_sync.md.

Run from repo root:
    python -m pytest tools/test_shared_state_sync.py -q
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from governance_core import auth, installer, ownership, people, shared_sync
from governance_core.auth import codec, store

_HERE = Path(__file__).resolve().parent
_HOOKS = next(p for p in (_HERE.parent / "hooks", _HERE.parent / ".claude" / "hooks")
              if (p / "_guard_common.py").is_file())
sys.path.insert(0, str(_HERE))
import notices  # noqa: E402
import proposal_lib as pl  # noqa: E402

FEED = "https://example.invalid/revocation.json"
AGENTS = [{"name": "core", "branch": "master", "clone_dir": "proj"},
          {"name": "platform", "branch": "platform", "clone_dir": "proj-platform"}]
PEOPLE = [{"name": "dv-1", "agents": ["core"], "governance": True},
          {"name": "dv-2", "agents": ["platform"], "governance": False}]

FAKE_BACKEND = '''
import contextlib
import shutil
from pathlib import Path

import filelock

SKIP = (".lock", ".tmp")


class Backend:
    def __init__(self, project_root, shared_root, options):
        self.local = Path(shared_root)
        self.server = Path(options["server"])
        self.fail = options["fail"]
        self.calls = Path(options["calls"])
        # P-0146: the optional methods exist only when the test asks for them.
        for name in ("behind", "unpublished"):
            if name in options:
                setattr(self, name, self._answer(options[name]))

    def _answer(self, value):
        def answer():
            if value == "raise":
                raise OSError("store unreachable")
            return value
        return answer

    def _log(self, line):
        with open(self.calls, "a", encoding="utf-8") as f:
            f.write(line + "\\n")

    def pull(self):
        self._log("pull")
        if self.fail == "pull":
            raise OSError("server unreachable")
        for src in self.server.rglob("*"):
            if src.is_file() and not src.name.endswith(SKIP):
                dst = self.local / src.relative_to(self.server)
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)

    @contextlib.contextmanager
    def lock(self, op, actor):
        self._log(f"lock {op} {actor['agent']} {actor['person']}")
        if self.fail == "lock":
            raise OSError("lease not granted")
        self.server.mkdir(parents=True, exist_ok=True)
        with filelock.FileLock(str(self.server.parent / "server.lock"), timeout=10):
            yield

    def push(self, paths, actor):
        self._log("push " + " ".join(paths))
        if self.fail == "push":
            raise OSError("refused by the server")
        for rel in paths:
            src, dst = self.local / rel, self.server / rel
            if src.is_file():
                dst.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(src, dst)
            elif dst.is_file():
                dst.unlink()
'''


@pytest.fixture()
def seed(monkeypatch: pytest.MonkeyPatch) -> bytes:
    """A throwaway signing key the package trusts for this test."""
    key = auth.generate_seed()
    monkeypatch.setattr(codec, "load_bundled_public_key",
                        lambda: auth.public_key_from_seed(key))
    people._verified_holder.cache_clear()
    shared_sync._BACKENDS.clear()
    yield key
    people._verified_holder.cache_clear()
    shared_sync._BACKENDS.clear()


def _machine(tmp_path: Path, name: str, clone_dir: str, holder: str, seed: bytes,
             sync: bool = True, fail: str = "", hints: dict | None = None) -> Path:
    """A project on its own machine: config, fake backend, signed code.

    `hints` adds the optional backend methods (P-0146), e.g.
    {"behind": 3, "unpublished": ["proposals/core/x.md"]}; "raise" makes one raise.
    """
    root = tmp_path / name / clone_dir
    (root / ".governance").mkdir(parents=True)
    (root / "tools").mkdir()
    (root / "tools" / "fake_sync.py").write_text(FAKE_BACKEND, encoding="utf-8")
    cfg = {"project_name": "proj", "install_root": ".",
           "shared_state_root": "../shared_state", "core_agent_name": "core",
           "core_branches": ["master"], "ritual_phrase": "OK", "agents": AGENTS,
           "people": PEOPLE, "proposal_approval_signals": ["批准 {id}"]}
    if sync:
        cfg["shared_state_sync"] = {
            "module": "tools/fake_sync.py", "class": "Backend",
            "options": {"server": str(tmp_path / "server" / "shared_state"),
                        "fail": fail, "calls": str(root / "calls.log"),
                        **(hints or {})}}
    (root / ".governance" / "config.json").write_text(json.dumps(cfg),
                                                      encoding="utf-8")
    payload = codec.canonical_payload("acme", "2026-12-08", "2099-01-01",
                                      revocation_feed_url=FEED,
                                      max_offline_days=30, holder=holder)
    store.write_code(root, codec.make_auth_code(payload, seed))
    return root


def _set_fail(root: Path, fail: str) -> None:
    """Make `root`'s backend fail its pull or push from now on."""
    path = root / ".governance" / "config.json"
    cfg = json.loads(path.read_text(encoding="utf-8"))
    cfg["shared_state_sync"]["options"]["fail"] = fail
    path.write_text(json.dumps(cfg), encoding="utf-8")
    shared_sync._BACKENDS.clear()


@pytest.fixture()
def on(monkeypatch: pytest.MonkeyPatch):
    """Point proposal_lib at one machine's project (as its agent)."""
    def use(root: Path, agent: str) -> None:
        monkeypatch.setattr(pl, "REPO_ROOT", root)
        monkeypatch.setattr(pl, "detect_agent", lambda: agent)
        monkeypatch.setattr(pl, "_core_agent", lambda: "core")
    return use


def _local(root: Path) -> Path:
    return root.parent / "shared_state"


def _server(tmp_path: Path) -> Path:
    return tmp_path / "server" / "shared_state"


# --- two machines -----------------------------------------------------------------------

def test_two_machines_get_distinct_ids(tmp_path: Path, seed: bytes, on) -> None:
    a = _machine(tmp_path, "A", "proj", "dv-1", seed)
    b = _machine(tmp_path, "B", "proj-platform", "dv-2", seed)
    on(a, "core")
    pa = pl.create_proposal("from_a", "From A")
    on(b, "platform")
    pb = pl.create_proposal("from_b", "From B")
    assert pa.name.startswith("p-0001-") and pb.name.startswith("p-0002-")
    ledger = json.loads((_server(tmp_path) / "proposals" / "_id_ledger.json")
                        .read_text(encoding="utf-8"))
    assert ledger["next_id"] == 3
    assert (_server(tmp_path) / "proposals" / "core" / pa.name).is_file()
    assert (_server(tmp_path) / "proposals" / "platform" / pb.name).is_file()
    calls = (b / "calls.log").read_text(encoding="utf-8").split("\n")
    assert calls[0] == "lock create platform dv-2" and calls[1] == "pull"


def test_without_sync_the_ids_collide(tmp_path: Path, seed: bytes, on) -> None:
    """Calibration: two separate folders, no backend, allocate the same id."""
    a = _machine(tmp_path, "A", "proj", "dv-1", seed, sync=False)
    b = _machine(tmp_path, "B", "proj-platform", "dv-2", seed, sync=False)
    on(a, "core")
    pa = pl.create_proposal("from_a", "From A")
    on(b, "platform")
    pb = pl.create_proposal("from_b", "From B")
    assert pa.name[:7] == pb.name[:7] == "p-0001-"


def test_each_person_appends_to_their_own_journal(tmp_path: Path, seed: bytes,
                                                  on) -> None:
    a = _machine(tmp_path, "A", "proj", "dv-1", seed)
    b = _machine(tmp_path, "B", "proj-platform", "dv-2", seed)
    on(a, "core")
    pl.create_proposal("from_a", "From A")
    on(b, "platform")
    pl.create_proposal("from_b", "From B")
    server = _server(tmp_path)
    assert (server / "_journal-dv-1.jsonl").is_file()
    assert (server / "_journal-dv-2.jsonl").is_file()
    assert not (server / "_journal.jsonl").exists()
    assert ownership.verify_chain(server) == (True, "")
    records = ownership.journal_records(server, rotated=True)
    assert [r["person"] for r in records] == ["dv-1", "dv-2"]


def test_journal_only_grows_by_appending(tmp_path: Path, seed: bytes, on) -> None:
    """A backend may push a journal's appended suffix (contract §3)."""
    a = _machine(tmp_path, "A", "proj", "dv-1", seed)
    on(a, "core")
    journal = _local(a) / "_journal-dv-1.jsonl"
    pl.create_proposal("first", "First")
    first = journal.read_bytes()
    pl.create_proposal("second", "Second")
    second = journal.read_bytes()
    assert len(second) > len(first) and second.startswith(first)


def test_a_core_change_from_the_other_machine_is_explained(tmp_path: Path,
                                                            seed: bytes, on) -> None:
    a = _machine(tmp_path, "A", "proj", "dv-1", seed)
    b = _machine(tmp_path, "B", "proj-platform", "dv-2", seed)
    on(b, "platform")
    pb = pl.create_proposal("from_b", "From B")
    assert ownership.scan(b)["new"] == []
    pid = "P-" + pb.name[2:6]
    on(a, "core")
    pl.transition_proposal(pid, "pending", note="submit for review")
    assert shared_sync.session_pull(b) == ""
    result = ownership.scan(b)
    assert result["new"] == []
    assert [(n["from"], n["severity"]) for n in result["notices"]] == [("core", "info")]
    assert "by core (dv-1)" in (_local(b) / "proposals" / "platform" / pb.name).read_text(
        encoding="utf-8")


# --- failures leave the local copy as it was ---------------------------------------------

def _tree(folder: Path) -> dict:
    return {p.relative_to(folder).as_posix(): p.read_bytes()
            for p in folder.rglob("*") if p.is_file() and not p.name.endswith(".lock")}


def test_refused_push_undoes_the_change(tmp_path: Path, seed: bytes, on) -> None:
    a = _machine(tmp_path, "A", "proj", "dv-1", seed)
    on(a, "core")
    pl.create_proposal("first", "First")
    ownership.scan(a)
    before = _tree(_local(a))
    manifest = (a / ownership.MANIFEST_REL).read_bytes()
    _set_fail(a, "push")
    with pytest.raises(shared_sync.SyncError, match="undone locally"):
        pl.create_proposal("second", "Second")
    assert _tree(_local(a)) == before
    assert (a / ownership.MANIFEST_REL).read_bytes() == manifest
    assert not list((_server(tmp_path) / "proposals" / "core").glob("p-0002-*"))


def test_failed_lock_changes_nothing(tmp_path: Path, seed: bytes, on) -> None:
    """A lock that raises fails the command as SyncError, before any pull."""
    a = _machine(tmp_path, "A", "proj", "dv-1", seed, fail="lock")
    on(a, "core")
    with pytest.raises(shared_sync.SyncError, match="could not take the shared_state lock"):
        pl.create_proposal("first", "First")
    assert not _local(a).exists() or _tree(_local(a)) == {}
    assert (a / "calls.log").read_text(encoding="utf-8").split("\n") == [
        "lock create core dv-1", ""]


def test_failed_pull_changes_nothing(tmp_path: Path, seed: bytes, on) -> None:
    a = _machine(tmp_path, "A", "proj", "dv-1", seed, fail="pull")
    on(a, "core")
    with pytest.raises(shared_sync.SyncError, match="nothing was changed"):
        pl.create_proposal("first", "First")
    assert not _local(a).exists() or _tree(_local(a)) == {}
    assert (a / "calls.log").read_text(encoding="utf-8").split("\n")[1:3] == ["pull", ""]


# --- hooks and SessionStart ----------------------------------------------------------------

def test_hook_push_publishes_an_edit_fail_open(tmp_path: Path, seed: bytes, on) -> None:
    b = _machine(tmp_path, "B", "proj-platform", "dv-2", seed)
    on(b, "platform")
    pb = pl.create_proposal("from_b", "From B")
    before = ownership.file_sha(pb)
    pb.write_text(pb.read_text(encoding="utf-8") + "\nedited\n", encoding="utf-8")
    rel = f"proposals/platform/{pb.name}"
    with shared_sync.hook_push(b, "edit:Edit") as push:
        ownership.record_write(b, "edit:Edit", rel, before, ownership.file_sha(pb),
                               via="edit")
        push.force(pb)
    server = _server(tmp_path)
    assert (server / rel).read_bytes() == pb.read_bytes()
    assert '"op": "edit:Edit"' in (server / "_journal-dv-2.jsonl").read_text(encoding="utf-8")
    _set_fail(b, "push")
    pb.write_text(pb.read_text(encoding="utf-8") + "again\n", encoding="utf-8")
    with shared_sync.hook_push(b, "edit:Edit") as push:
        push.force(pb)
    assert (server / rel).read_bytes() != pb.read_bytes()


def test_session_pull_reports_a_stale_copy(tmp_path: Path, seed: bytes) -> None:
    a = _machine(tmp_path, "A", "proj", "dv-1", seed, fail="pull")
    assert "could not pull" in shared_sync.session_pull(a)
    plain = _machine(tmp_path, "C", "proj", "dv-1", seed, sync=False)
    assert shared_sync.session_pull(plain) == ""


# --- configuration ------------------------------------------------------------------------

@pytest.mark.parametrize("spec,match", [
    ({"module": "tools/fake_sync.py", "class": "Backend"}, "exactly module, class, options"),
    ({"module": "/abs/fake_sync.py", "class": "Backend", "options": {}}, "relative"),
    ({"module": "tools/missing.py", "class": "Backend", "options": {}}, "not found"),
    ({"module": "tools/fake_sync.py", "class": "Nope", "options": {}}, "has no class"),
    ({"module": "tools/fake_sync.py", "class": "Backend", "options": []}, "options"),
])
def test_bad_sync_config(tmp_path: Path, seed: bytes, spec: dict, match: str) -> None:
    root = _machine(tmp_path, "A", "proj", "dv-1", seed)
    path = root / ".governance" / "config.json"
    cfg = json.loads(path.read_text(encoding="utf-8"))
    cfg["shared_state_sync"] = spec
    path.write_text(json.dumps(cfg), encoding="utf-8")
    with pytest.raises(shared_sync.SyncError, match=match):
        shared_sync.load_sync(root)


def test_backend_without_push_is_refused(tmp_path: Path, seed: bytes) -> None:
    root = _machine(tmp_path, "A", "proj", "dv-1", seed)
    (root / "tools" / "fake_sync.py").write_text(
        "class Backend:\n    def __init__(self, **kw):\n        pass\n"
        "    def pull(self):\n        pass\n"
        "    def lock(self, op, actor):\n        pass\n", encoding="utf-8")
    with pytest.raises(shared_sync.SyncError, match="lacks push"):
        shared_sync.load_sync(root)


def test_no_backend_is_a_no_op(tmp_path: Path, seed: bytes) -> None:
    root = _machine(tmp_path, "A", "proj", "dv-1", seed, sync=False)
    assert isinstance(shared_sync.load_sync(root), shared_sync.LocalSync)
    with shared_sync.transaction(root, "noop"):
        assert shared_sync._STACK == []


# --- P-0146: behind() and unpublished() hints ------------------------------------------------

def _run_hook(root: Path, name: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    """Run a shipped hook from `root`/.claude/hooks, as Claude Code would."""
    hooks = root / ".claude" / "hooks"
    hooks.mkdir(parents=True, exist_ok=True)
    shutil.copy2(_HOOKS / name, hooks / name)
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    return subprocess.run([sys.executable, str(hooks / name)], input="{}",
                          capture_output=True, encoding="utf-8", env=env,
                          cwd=str(cwd or root), timeout=60)


def test_behind_line_on_list_show_and_notices(tmp_path: Path, seed: bytes, on,
                                              capsys: pytest.CaptureFixture) -> None:
    a = _machine(tmp_path, "A", "proj", "dv-1", seed, hints={"behind": 3})
    on(a, "core")
    pl.create_proposal("from_a", "From A")
    capsys.readouterr()
    assert pl._cmd_list(argparse.Namespace(include_terminal=False)) == 0
    first = capsys.readouterr().out.split("\n")[0]
    assert first.startswith("[shared_state] this copy is 3 revision(s) behind the store")
    assert pl._cmd_show(argparse.Namespace(id="P-0001")) == 0
    assert capsys.readouterr().out.startswith("[shared_state] this copy is 3 revision(s)")
    assert notices.main(["--project-root", str(a), "list"]) == 0
    assert capsys.readouterr().out.startswith("[shared_state] this copy is 3 revision(s)")


@pytest.mark.parametrize("value", [0, None, "raise", True, "3"])
def test_behind_says_nothing_unless_a_positive_count(tmp_path: Path, seed: bytes, on,
                                                     capsys: pytest.CaptureFixture,
                                                     value) -> None:
    a = _machine(tmp_path, "A", "proj", "dv-1", seed, hints={"behind": value})
    on(a, "core")
    assert shared_sync.behind_note(a) == ""
    assert pl._cmd_list(argparse.Namespace(include_terminal=False)) == 0
    assert "[shared_state]" not in capsys.readouterr().out


def test_behind_and_unpublished_are_silent_without_the_methods(tmp_path: Path,
                                                                seed: bytes) -> None:
    """A 1.0 backend (no optional methods) and no backend behave as in 0.58.1."""
    plain = _machine(tmp_path, "A", "proj", "dv-1", seed)
    none = _machine(tmp_path, "C", "proj", "dv-1", seed, sync=False)
    for root in (plain, none):
        assert shared_sync.behind_note(root) == ""
        assert shared_sync.unpublished_note(root) == ""


def test_behind_line_at_session_start(tmp_path: Path, seed: bytes) -> None:
    a = _machine(tmp_path, "A", "proj", "dv-1", seed, hints={"behind": 2})
    subprocess.run(["git", "init", "-q", str(a)], check=True, timeout=60)
    res = _run_hook(a, "session-context.py")
    assert res.returncode == 0, res.stderr
    assert "[shared_state] this copy is 2 revision(s) behind the store" in res.stdout


def test_unpublished_line_from_the_prompt_hook(tmp_path: Path, seed: bytes) -> None:
    paths = [f"proposals/core/p-000{i}-x.md" for i in range(1, 8)]
    a = _machine(tmp_path, "A", "proj", "dv-1", seed, hints={"unpublished": paths})
    res = _run_hook(a, "sync-status.py")
    assert res.returncode == 0, res.stderr
    out = json.loads(res.stdout)
    note = out["systemMessage"]
    assert out["hookSpecificOutput"] == {"hookEventName": "UserPromptSubmit",
                                         "additionalContext": note}
    assert note.startswith("[shared_state] 7 edit(s) on this machine are not in the store yet")
    assert "p-0005-x.md (+2 more)" in note and "p-0006-x.md" not in note
    assert note.isascii()


@pytest.mark.parametrize("hints,sync", [
    ({"unpublished": []}, True),
    ({"unpublished": None}, True),
    ({"unpublished": "raise"}, True),
    ({}, True),
    ({"unpublished": ["proposals/core/x.md"]}, False),
])
def test_unpublished_hook_is_silent_otherwise(tmp_path: Path, seed: bytes, hints: dict,
                                              sync: bool) -> None:
    a = _machine(tmp_path, "A", "proj", "dv-1", seed, sync=sync, hints=hints)
    res = _run_hook(a, "sync-status.py")
    assert res.returncode == 0, res.stderr
    assert res.stdout == ""


def test_unpublished_and_behind_in_doctor(tmp_path: Path, seed: bytes) -> None:
    a = _machine(tmp_path, "A", "proj", "dv-1", seed,
                 hints={"behind": 1, "unpublished": ["notices/core/n.json"]})
    cfg = json.loads((a / ".governance" / "config.json").read_text(encoding="utf-8"))
    warns = [text for ok, text in installer.collaboration_findings(a, cfg) if not ok]
    assert any(t.startswith("[shared_state] this copy is 1 revision(s)") for t in warns)
    assert any(t.startswith("[shared_state] 1 edit(s) on this machine") for t in warns)
