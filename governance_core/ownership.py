"""Who changed an agent's shared_state content, and telling that agent (P-0135).

contracts/shared_state_ownership.md §4-5. Three stores:

- the journal, `<shared_state>/_journal.jsonl`: append-only and hash-chained,
  one line per recorded write (a lib call, or an Edit/Write journaled by the
  own-write hooks, P-0136): `{ts, actor, op, path, sha_before, sha_after,
  via, prev[, notice][, person]}`. With config `people` (P-0145) each person
  appends to their own `_journal-<person>.jsonl`, so machines that sync
  shared_state never append to the same file; readers merge all of them;
- notices, `<shared_state>/notices/<agent>/<id>.json`: what an agent and its
  owner must be told; acked ones move to `notices/<agent>/acked/`;
- the last-seen manifest, `<clone>/.governance/state_seen.json`: the shas this
  agent last saw in its own partitions (clone-local, gitignored).

`record_write` is the public API for gc libs and consumer libs. `scan` runs at
SessionStart (hooks/foreign-change-notice.py). It turns every change to the
agent's partitions that the agent did not make into a notice before the
manifest moves, so a change cannot drop out of sight. Single-agent projects
are a no-op throughout.
"""
from __future__ import annotations

import datetime
import hashlib
import importlib.util
import json
import logging
import os
import secrets
from pathlib import Path
from typing import Any

import filelock

from governance_core import shared_sync

logger = logging.getLogger("governance_core.ownership")

JOURNAL_STEM = "_journal"
JOURNAL_NAME = "_journal.jsonl"
JOURNAL_LOCK = "_journal.lock"
JOURNAL_ROTATE_BYTES = 5 * 1024 * 1024
NOTICES_DIR = "notices"
MANIFEST_REL = ".governance/state_seen.json"
PENDING_REL = ".governance/pending_writes"
PENDING_TTL_SECONDS = 24 * 3600
SHOWN_ACK_SESSIONS = 2
RECENT_DAYS = 7
EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
SHELL_TOOL = "Bash"
VIAS = ("lib", "edit", "bash")
SCHEMA = 1


class OwnershipError(Exception):
    """An ownership operation was refused or could not run."""


# --- identity and paths -------------------------------------------------------

def _guard_common(project_root: Path):
    """Load the guards' _guard_common (installed copy first, then package)."""
    pkg = Path(__file__).resolve().parent
    for candidate in (project_root / ".claude" / "hooks" / "_guard_common.py",
                      pkg / "hooks" / "_guard_common.py"):
        if candidate.is_file():
            spec = importlib.util.spec_from_file_location(
                "_gc_guard_common_ownership", candidate)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
    raise OwnershipError("no _guard_common.py in .claude/hooks/ or the package")


def topology(project_root: Path) -> dict:
    """{"agents": [names], "core": name, "self": this clone's agent}."""
    gc = _guard_common(project_root)
    try:
        topo = gc.load_topology(str(project_root))
        me = gc.resolve_agent(str(project_root))
    except gc.TopologyError as exc:
        raise OwnershipError(f"agent identity unresolved: {exc}") from None
    return {"agents": [a["name"] for a in topo["agents"]],
            "core": topo["core"], "self": me}


def shared_root(project_root: Path) -> Path:
    """The project's shared_state root (config `shared_state_root`)."""
    return Path(_guard_common(project_root).shared_state_root(str(project_root)))


def shared_rel(project_root: Path, path: Path) -> str | None:
    """`path` relative to shared_state ('/'-separated), or None if outside."""
    gc = _guard_common(project_root)
    kind, rel = gc.shared_state_access(str(path), "", str(project_root))
    return None if kind == "outside" else rel


def owner_of(project_root: Path, rel: str, agents: list) -> str | None:
    """The agent whose partition holds shared_state path `rel`, if any."""
    gc = _guard_common(project_root)
    for name in agents:
        if any(gc._matches(rel, p) for p in gc.partition_patterns(name, str(project_root))):
            return name
    return None


def file_sha(path: Path) -> str | None:
    """sha256 of the file's bytes, or None when it does not exist."""
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except FileNotFoundError:
        return None


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write_json_atomic(path: Path, data: Any) -> None:
    shared_sync.note_write(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                   encoding="utf-8")
    os.replace(tmp, path)


# --- journal --------------------------------------------------------------------

def _line_sha(line: str) -> str:
    return hashlib.sha256(line.rstrip("\n").encode("utf-8")).hexdigest()


def _stem(person: str | None) -> str:
    """Journal file stem: `_journal`, or `_journal-<person>` with people (P-0145)."""
    return JOURNAL_STEM if person is None else f"{JOURNAL_STEM}-{person}"


def _rotation_num(name: str, stem: str) -> int | None:
    """n of a rotated `<stem>.<n>.jsonl` file name, else None."""
    if not name.startswith(stem + ".") or not name.endswith(".jsonl"):
        return None
    middle = name[len(stem) + 1:-len(".jsonl")]
    return int(middle) if middle.isdigit() else None


def _rotations(root: Path, stem: str = JOURNAL_STEM) -> list:
    """Rotated files of journal `stem`, oldest first."""
    found = []
    for p in root.glob(f"{stem}.*.jsonl"):
        n = _rotation_num(p.name, stem)
        if n is not None:
            found.append((n, p))
    return [p for _, p in sorted(found)]


def _stems(root: Path) -> list:
    """Every journal stem present: `_journal` and `_journal-<person>`."""
    stems = set()
    for p in root.glob(f"{JOURNAL_STEM}*.jsonl"):
        base = p.name[:-len(".jsonl")]
        head, _, tail = base.rpartition(".")
        stem = head if head and tail.isdigit() else base
        if stem == JOURNAL_STEM or stem.startswith(JOURNAL_STEM + "-"):
            stems.add(stem)
    return sorted(stems)


def _last_line(path: Path) -> str | None:
    if not path.is_file():
        return None
    lines = [ln for ln in path.read_text(encoding="utf-8").split("\n") if ln.strip()]
    return lines[-1] if lines else None


def _append_journal(root: Path, record: dict, person: str | None = None) -> None:
    """Append `record` (prev filled in here) to `person`'s journal, under the lock."""
    root.mkdir(parents=True, exist_ok=True)
    stem = _stem(person)
    journal = root / f"{stem}.jsonl"
    with filelock.FileLock(str(root / JOURNAL_LOCK), timeout=10):
        shared_sync.note_write(journal)
        if journal.is_file() and journal.stat().st_size >= JOURNAL_ROTATE_BYTES:
            nums = [_rotation_num(p.name, stem) for p in _rotations(root, stem)]
            target = root / f"{stem}.{max(nums, default=0) + 1}.jsonl"
            shared_sync.note_write(target)
            journal.rename(target)
        last = _last_line(journal)
        if last is None:
            rotated = _rotations(root, stem)
            last = _last_line(rotated[-1]) if rotated else None
        record = dict(record, prev=_line_sha(last) if last is not None else None)
        with open(journal, "a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")


def _read_records(files: list) -> list:
    """Records of `files` in order; an unparsable line becomes {"corrupt": line}."""
    out = []
    for path in files:
        if not path.is_file():
            continue
        for line in path.read_text(encoding="utf-8").split("\n"):
            if line.strip():
                try:
                    out.append(json.loads(line))
                except ValueError:
                    out.append({"corrupt": line})
    return out


def journal_records(root: Path, rotated: bool = False) -> list:
    """Journal records, oldest first: each current file, or every file when
    `rotated` (the rotated files, then the current one).

    With several journals (one per person, P-0145) the records of all of
    them are merged by `ts`, keeping each file's own order on ties.
    """
    stems = _stems(root) or [JOURNAL_STEM]
    per_stem = [_read_records((_rotations(root, s) if rotated else [])
                              + [root / f"{s}.jsonl"]) for s in stems]
    if len(per_stem) == 1:
        return per_stem[0]
    merged = [rec for records in per_stem for rec in records]
    return sorted(merged, key=_ts_key)


def _ts_key(rec: dict) -> str:
    """Sort key of a journal record: its `ts`, or "" when it has none."""
    return rec["ts"] if "ts" in rec and isinstance(rec["ts"], str) else ""


def _chain(records: list, rel: str, start: str | None, end: str | None) -> tuple:
    """(explained, consumed, follower) for a change of `rel` from `start` to `end`.

    Explained when a run of journal lines for `rel`, oldest first, leads from
    sha `start` to sha `end` (§4 "Explained changes"); a line that merely
    ends at `end` is not enough. `consumed` is that run. `follower` is the
    first line for `rel` after the run that did not continue it -- the write
    that came after a gap -- or None.
    """
    cur, consumed, follower = start, [], None
    for rec in records:
        if "path" not in rec or rec["path"] != rel:
            continue
        if rec["sha_before"] == cur:
            cur = rec["sha_after"]
            consumed.append(rec)
            follower = None
        elif follower is None:
            follower = rec
    return cur == end, consumed, follower


def _what(before: str | None, after: str | None) -> str:
    """'deleted', 'created' or 'changed' for a sha transition."""
    if after is None:
        return "deleted"
    return "created" if before is None else "changed"


def _gap_detail(what: str, follower: dict | None) -> str:
    """Notice detail for a change no journal run explains."""
    if follower is None:
        return f"{what} outside the governance libs; actor unknown"
    return (f"{what} outside the governance libs before {follower['op']} by "
            f"{follower['actor']}; actor unknown")


def verify_chain(root: Path) -> tuple:
    """(ok, detail): in every journal, each line's `prev` is the sha of the
    line before it. With one journal per person each is checked on its own."""
    stems = _stems(root)
    for stem in stems:
        journal = root / f"{stem}.jsonl"
        if not journal.is_file():
            continue
        rotated = _rotations(root, stem)
        prev_line = _last_line(rotated[-1]) if rotated else None
        where = "" if stems == [JOURNAL_STEM] else f"{journal.name} "
        for n, line in enumerate(l for l in journal.read_text(encoding="utf-8").split("\n")
                                 if l.strip()):
            try:
                rec = json.loads(line)
            except ValueError:
                return False, f"{where}line {n + 1} is not JSON"
            want = _line_sha(prev_line) if prev_line is not None else None
            if "prev" not in rec or rec["prev"] != want:
                return False, f"{where}line {n + 1} does not chain to the line before it"
            prev_line = line
    return True, ""


# --- notices --------------------------------------------------------------------

def write_notice(root: Path, agent: str, *, kind: str, severity: str, frm: str,
                 paths: list, commits: list | None = None, detail: str = "") -> str:
    """Write a notice for `agent`; return its id."""
    nid = f"{_now().replace('-', '').replace(':', '')}-{secrets.token_hex(3)}"
    _write_json_atomic(root / NOTICES_DIR / agent / f"{nid}.json", {
        "schema": SCHEMA, "id": nid, "ts": _now(), "from": frm, "kind": kind,
        "severity": severity, "paths": paths, "commits": commits or [],
        "detail": detail})
    return nid


def list_notices(root: Path, agent: str) -> list:
    """Un-acked notices of `agent`, oldest first."""
    folder = root / NOTICES_DIR / agent
    if not folder.is_dir():
        return []
    out = []
    for p in sorted(folder.glob("*.json")):
        try:
            out.append(json.loads(p.read_text(encoding="utf-8")))
        except ValueError:
            logger.warning("[ownership] unreadable notice %s", p)
    return out


def unacked_counts(root: Path, agents: list) -> dict:
    """{agent: number of un-acked notices} for agents that have any."""
    counts = {a: len(list_notices(root, a)) for a in agents}
    return {a: n for a, n in counts.items() if n}


def ack_notice(root: Path, agent: str, nid: str, acked_by: str) -> None:
    """Move notice `nid` of `agent` to acked/, stamping who and when."""
    src = root / NOTICES_DIR / agent / f"{nid}.json"
    if not src.is_file():
        raise OwnershipError(f"no un-acked notice {nid} for {agent}")
    data = json.loads(src.read_text(encoding="utf-8"))
    data.update(acked_by=acked_by, acked_at=_now())
    _write_json_atomic(root / NOTICES_DIR / agent / "acked" / src.name, data)
    shared_sync.note_write(src)
    src.unlink()


def mark_shown(root: Path, agent: str, nid: str, session_id: str) -> bool:
    """Record that session `session_id` displayed info notice `nid` of `agent`.

    The notice is acked (`acked_by: "shown-2"`) once SHOWN_ACK_SESSIONS
    distinct sessions have shown it; a resumed or compacted session keeps
    its id and never counts twice (§5). Returns True when it was acked.
    """
    src = root / NOTICES_DIR / agent / f"{nid}.json"
    if not src.is_file():
        return False
    data = json.loads(src.read_text(encoding="utf-8"))
    if data["severity"] != "info":
        raise OwnershipError(f"{nid} is an alert; only the owner acks alerts")
    shown = list(data["shown"]) if "shown" in data else []
    if session_id not in shown:
        shown.append(session_id)
    data["shown"] = shown
    _write_json_atomic(src, data)
    if len(shown) >= SHOWN_ACK_SESSIONS:
        ack_notice(root, agent, nid, f"shown-{SHOWN_ACK_SESSIONS}")
        return True
    return False


def list_acked(root: Path, agent: str, days: int = RECENT_DAYS) -> list:
    """Acked notices of `agent` whose acked_at is within `days`, newest first."""
    folder = root / NOTICES_DIR / agent / "acked"
    if not folder.is_dir():
        return []
    since = (datetime.datetime.now(datetime.timezone.utc)
             - datetime.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")
    out = []
    for p in folder.glob("*.json"):
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            logger.warning("[ownership] unreadable notice %s", p)
            continue
        if "acked_at" in data and data["acked_at"] >= since:
            out.append(data)
    return sorted(out, key=lambda n: n["acked_at"], reverse=True)


# --- manifest and partitions ------------------------------------------------------

def load_manifest(project_root: Path) -> dict | None:
    """{rel: sha} this agent last saw, or None before the first scan."""
    path = project_root / MANIFEST_REL
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return dict(data["files"])


def save_manifest(project_root: Path, files: dict) -> None:
    _write_json_atomic(project_root / MANIFEST_REL,
                       {"schema": SCHEMA, "files": dict(sorted(files.items()))})


def partition_files(project_root: Path, agent: str) -> dict:
    """{rel: sha} of every file in `agent`'s shared_state partitions."""
    gc = _guard_common(project_root)
    root = shared_root(project_root)
    out: dict = {}
    for pattern in gc.partition_patterns(agent, str(project_root)):
        if pattern.endswith("/**"):
            base = root / pattern[:-3]
            candidates = base.rglob("*") if base.is_dir() else []
        else:
            candidates = root.glob(pattern)
        for p in candidates:
            if p.is_file() and not p.name.endswith(".tmp"):
                rel = p.relative_to(root).as_posix()
                if gc._matches(rel, pattern):
                    out[rel] = file_sha(p)
    return out


# --- public API -------------------------------------------------------------------

def _severity(actor: str, via: str, core: str) -> str:
    """info only for a lib write by the core agent (§5); alert otherwise."""
    return "info" if actor == core and via == "lib" else "alert"


def record_write(project_root: Path, op: str, rel_path: str,
                 sha_before: str | None, sha_after: str | None,
                 via: str = "lib") -> None:
    """Record a write of shared_state path `rel_path` by this clone's agent.

    `via` is "lib" for a lib call, "edit" for an Edit/Write and "bash" for a
    shell write, both journaled by the own-write hooks. Appends a journal line.
    - If the actor owns the path: a change from the actor's last-seen sha to
      `sha_before` that no journal run explains becomes an alert first, so
      the write cannot absorb it; then the last-seen manifest moves.
    - If another agent owns it: that agent gets a foreign-write notice, info
      for a core lib write and alert otherwise.
    With config `people` the line carries the person and goes to that
    person's journal (P-0145).
    No-op in a single-agent project.
    """
    if via not in VIAS:
        raise OwnershipError(f"via must be one of {VIAS}, not {via!r}")
    project_root = Path(project_root)
    topo = topology(project_root)
    if len(topo["agents"]) < 2:
        return
    from governance_core import people
    from governance_core.config import load_config
    person = people.current_person(project_root, load_config(project_root).raw)
    root = shared_root(project_root)
    actor = topo["self"]
    owner = owner_of(project_root, rel_path, topo["agents"])
    seen = load_manifest(project_root) if owner == actor else None
    if seen is not None:
        was = seen[rel_path] if rel_path in seen else None
        if was != sha_before:
            ok, _, _ = _chain(journal_records(root, rotated=True),
                              rel_path, was, sha_before)
            if not ok:  # the write that follows the gap is this one
                write_notice(root, actor, kind="foreign-write", severity="alert",
                             frm="unknown", paths=[rel_path],
                             detail=_gap_detail(_what(was, sha_before),
                                                {"op": op, "actor": actor}))
    record = {"ts": _now(), "actor": actor, "op": op, "path": rel_path,
              "sha_before": sha_before, "sha_after": sha_after, "via": via}
    if person is not None:
        record["person"] = person
    if owner is not None and owner != actor:
        record["notice"] = write_notice(
            root, owner, kind="foreign-write",
            severity=_severity(actor, via, topo["core"]), frm=actor,
            paths=[rel_path], detail=f"{op} by {actor}")
    _append_journal(root, record, person)
    if seen is not None:
        if sha_after is not None:
            seen[rel_path] = sha_after
        elif rel_path in seen:
            del seen[rel_path]
        save_manifest(project_root, seen)


# --- Edit/Write and shell journal (own-write hooks) -------------------------------

def _field(data: Any, key: str) -> Any:
    """data[key] when `data` is a dict holding `key`, else None."""
    return data[key] if isinstance(data, dict) and key in data else None


def _call_key(payload: dict, text: str) -> str | None:
    """File-name-safe pending key of a tool call: `tool_use_id`, or without
    one `<session_id>-<sha1 of text>`; None when neither is in the input."""
    key = _field(payload, "tool_use_id")
    if not isinstance(key, str) or not key:
        session = _field(payload, "session_id")
        if not isinstance(session, str) or not session:
            return None
        key = f"{session}-{hashlib.sha1(text.encode('utf-8')).hexdigest()[:16]}"
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in key)


def edit_target(payload: dict) -> tuple | None:
    """(key, tool, absolute path) of a file-editing tool call, from hook input.

    The key is `tool_use_id`; without one, `<session_id>-<sha1 of path>`.
    None when the call is not a file edit or cannot be keyed.
    """
    tool = _field(payload, "tool_name")
    if tool not in EDIT_TOOLS:
        return None
    tool_input = _field(payload, "tool_input")
    raw = _field(tool_input, "file_path") or _field(tool_input, "notebook_path")
    if not isinstance(raw, str) or not raw:
        return None
    path = Path(raw)
    cwd = _field(payload, "cwd")
    if not path.is_absolute() and isinstance(cwd, str) and cwd:
        path = Path(cwd) / path
    key = _call_key(payload, str(path))
    return None if key is None else (key, tool, path)


def _sha_if_file(path: Path) -> str | None:
    """file_sha() for a regular file; None for a directory or a missing path."""
    return None if Path(path).is_dir() else file_sha(path)


def _child_files(folder: Path, rel_dir: str) -> dict:
    """{rel: path} of the regular files directly inside `folder`, whose
    shared_state rel is `rel_dir`."""
    if not folder.is_dir():
        return {}
    return {f"{rel_dir}/{c.name}": c for c in folder.iterdir() if c.is_file()}


def shell_targets(project_root: Path, payload: dict) -> tuple | None:
    """(key, files, dirs) for a Bash call that may write partition files.

    Targets come from `_guard_common.shell_write_targets`, the parser that
    scope-guard blocks on. `files` maps each target's shared_state rel to its
    path. A target that is an existing directory (`mv a.md done/`) goes into
    `dirs` (rel -> path) and adds its direct child files to `files`.
    None when the call is not Bash, runs in the background (PostToolUse fires
    at launch, before it writes), names nothing in some agent's partition, or
    cannot be keyed.
    """
    if _field(payload, "tool_name") != SHELL_TOOL:
        return None
    tool_input = _field(payload, "tool_input")
    command = _field(tool_input, "command")
    if not isinstance(command, str) or not command.strip():
        return None
    if _field(tool_input, "run_in_background") is True:
        return None
    cwd = _field(payload, "cwd")
    if not isinstance(cwd, str) or not cwd:
        cwd = str(project_root)
    agents = topology(project_root)["agents"]
    files, dirs = {}, {}
    for target in _guard_common(project_root).shell_write_targets(command, cwd):
        path = Path(target)
        rel = shared_rel(project_root, path)
        if not rel or owner_of(project_root, rel, agents) is None:
            continue
        if path.is_dir():
            dirs[rel] = path
            files.update(_child_files(path, rel))
        else:
            files[rel] = path
    if not files and not dirs:
        return None
    key = _call_key(payload, command)
    return None if key is None else (key, files, dirs)


def _prune_pending(folder: Path) -> None:
    """Remove pending captures older than PENDING_TTL_SECONDS."""
    if not folder.is_dir():
        return
    cutoff = datetime.datetime.now().timestamp() - PENDING_TTL_SECONDS
    for p in folder.glob("*.json"):
        try:
            if p.stat().st_mtime < cutoff:
                p.unlink()
        except OSError:
            pass


def capture_before(project_root: Path, payload: dict) -> None:
    """PreToolUse: store the shas of partition files a tool call may write.

    Writes `<clone>/.governance/pending_writes/<key>.json`:
    - Edit/Write family: {path, sha_before, ts};
    - Bash: {tool: "Bash", files: {rel: sha_before}, dirs: [rel], ts} for the
      targets shell_targets() finds. Paths are fixed now, because the
      session's cwd may differ by PostToolUse.
    Only files in some agent's partition, only in a multi-agent project.
    """
    project_root = Path(project_root)
    tool = _field(payload, "tool_name")
    if tool not in EDIT_TOOLS and tool != SHELL_TOOL:
        return
    topo = topology(project_root)
    if len(topo["agents"]) < 2:
        return
    if tool == SHELL_TOOL:
        target = shell_targets(project_root, payload)
        if target is None:
            return
        key, files, dirs = target
        record = {"tool": SHELL_TOOL,
                  "files": {rel: _sha_if_file(p) for rel, p in files.items()},
                  "dirs": sorted(dirs), "ts": _now()}
    else:
        target = edit_target(payload)
        if target is None:
            return
        key, _, path = target
        rel = shared_rel(project_root, path)
        if rel is None or owner_of(project_root, rel, topo["agents"]) is None:
            return
        record = {"path": rel, "sha_before": file_sha(path), "ts": _now()}
    folder = project_root / PENDING_REL
    _prune_pending(folder)
    _write_json_atomic(folder / f"{key}.json", record)


def _journal_shell(project_root: Path, data: dict) -> list:
    """Journal every captured Bash target whose sha changed (op/via "bash").

    Files that appeared directly inside a captured directory count as
    created (sha_before null). Returns the paths journaled.
    """
    root = shared_root(project_root)
    before = dict(data["files"])
    for rel_dir in data["dirs"]:
        for rel in _child_files(root / rel_dir, rel_dir):
            if rel not in before:
                before[rel] = None
    changed = []
    for rel in sorted(before):
        after = _sha_if_file(root / rel)
        if after != before[rel]:
            record_write(project_root, "bash", rel, before[rel], after, via="bash")
            changed.append(root / rel)
    return changed


def journal_edit(project_root: Path, payload: dict) -> None:
    """PostToolUse / PostToolUseFailure: journal what capture_before() saw.

    Reads and removes the pending capture, then records each changed file:
    `op` = "edit:<Tool>" with via "edit", or `op` = "bash" with via "bash".
    Nothing is journaled without a capture or when no sha changed. With a
    sync backend the changed files and the journal are then pushed,
    fail-open (shared_sync.hook_push, P-0145).
    """
    project_root = Path(project_root)
    tool = _field(payload, "tool_name")
    if tool == SHELL_TOOL:
        command = _field(_field(payload, "tool_input"), "command")
        key = _call_key(payload, command) if isinstance(command, str) else None
        path = None
    else:
        target = edit_target(payload)
        if target is None:
            return
        key, tool, path = target
    if key is None:
        return
    pending = project_root / PENDING_REL / f"{key}.json"
    if not pending.is_file():
        return
    data = json.loads(pending.read_text(encoding="utf-8"))
    pending.unlink()
    if tool == SHELL_TOOL:
        if "tool" in data and data["tool"] == SHELL_TOOL:
            with shared_sync.hook_push(project_root, "bash") as push:
                for changed in _journal_shell(project_root, data):
                    push.force(changed)
        return
    rel = shared_rel(project_root, path)
    sha_after = file_sha(path)
    if rel != data["path"] or sha_after == data["sha_before"]:
        return
    with shared_sync.hook_push(project_root, f"edit:{tool}") as push:
        record_write(project_root, f"edit:{tool}", rel, data["sha_before"],
                     sha_after, via="edit")
        push.force(path)


def scan(project_root: Path) -> dict:
    """SessionStart: notice every foreign change to this agent's partitions.

    Returns {"agent", "core", "new": [notices created], "notices": [un-acked],
    "counts": {agent: n}, "chain_ok", "chain_detail", "first_run"}. The
    manifest is rewritten only after the notices are on disk.
    """
    project_root = Path(project_root)
    topo = topology(project_root)
    result = {"agent": topo["self"], "core": topo["core"], "new": [],
              "notices": [], "counts": {}, "chain_ok": True, "chain_detail": "",
              "first_run": False}
    if len(topo["agents"]) < 2:
        return result
    root = shared_root(project_root)
    me = topo["self"]
    current = partition_files(project_root, me)
    seen = load_manifest(project_root)
    if seen is None:
        result["first_run"] = True
    else:
        records = journal_records(root, rotated=True)
        for rel in sorted(set(current) | set(seen)):
            now_sha = current[rel] if rel in current else None
            was_sha = seen[rel] if rel in seen else None
            if now_sha == was_sha:
                continue
            what = _what(was_sha, now_sha)
            ok, consumed, follower = _chain(records, rel, was_sha, now_sha)
            if not ok:
                result["new"].append(write_notice(
                    root, me, kind="foreign-write", severity="alert", frm="unknown",
                    paths=[rel], detail=_gap_detail(what, follower)))
                continue
            for rec in consumed:  # own writes are silent; foreign ones told us
                if rec["actor"] == me or "notice" in rec:
                    continue
                via = rec["via"] if "via" in rec else "lib"
                result["new"].append(write_notice(
                    root, me, kind="foreign-write",
                    severity=_severity(rec["actor"], via, topo["core"]),
                    frm=rec["actor"], paths=[rel],
                    detail=f"{what} by {rec['actor']} ({rec['op']})"))
    save_manifest(project_root, current)
    result["chain_ok"], result["chain_detail"] = verify_chain(root)
    result["notices"] = list_notices(root, me)
    result["counts"] = unacked_counts(root, topo["agents"])
    return result
