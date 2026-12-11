"""Sync points for a shared_state that several machines share (P-0145).

contracts/shared_state_sync.md. The folder at `shared_state_root` stays the
working copy on every machine: agents edit proposal bodies in it directly. A
project that shares shared_state between machines names its own backend in
config:

    "shared_state_sync": {"module": "tools/shared_state_backend.py",
                          "class": "Backend", "options": {}}

gc calls the backend at fixed points:
- every lib mutation runs in `transaction()`: backend.lock, backend.pull, the
  usual local read-modify-write, then backend.push of the shared_state paths
  that changed. A refused push puts every changed file back and raises
  SyncError, so the local copy never keeps a change the backend refused;
- the own-write journal hooks and the SessionStart scan push what they wrote
  (`hook_push`), fail-open;
- SessionStart pulls once (`session_pull`), fail-open;
- reads, SessionStart, every prompt and doctor ask the optional `behind()`
  and `unpublished()` for a one-line hint (`behind_note`,
  `unpublished_note`, P-0146); these never fail the caller.

Writers call `note_write(path)` before they change a file; outside a
transaction it does nothing. Without the config key every call is a no-op
(`LocalSync`): the folder is the only copy, as before. gc ships no remote
backend.
"""
from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import logging
import os
from pathlib import Path
from typing import Any, Iterator

logger = logging.getLogger("governance_core.shared_sync")

SYNC_KEY = "shared_state_sync"
SYNC_FIELDS = ("module", "class", "options")
BACKEND_METHODS = ("pull", "lock", "push")
OPTIONAL_METHODS = ("behind", "unpublished")
NOTE_PATHS_SHOWN = 5  # contract §3: "up to 5 paths"


class SyncError(RuntimeError):
    """The backend is misconfigured, or refused or failed a sync step."""


class LocalSync:
    """No backend: the shared_state folder is the only copy."""

    def pull(self) -> None:
        """Nothing to fetch."""

    def lock(self, op: str, actor: dict) -> contextlib.AbstractContextManager:
        """No other machine to exclude."""
        return contextlib.nullcontext()

    def push(self, paths: list, actor: dict) -> None:
        """Nothing to publish."""


_BACKENDS: dict = {}
_STACK: list = []


def _config(project_root: Path):
    from governance_core.config import load_config
    return load_config(project_root)


def load_sync(project_root: Path) -> Any:
    """The project's sync backend, or LocalSync without config `shared_state_sync`.

    The backend is an instance of `class` from `module`, a `.py` file
    relative to the project root, constructed as
    `cls(project_root=..., shared_root=..., options=...)` and cached per
    project root. Raises SyncError when the config or the class is malformed.
    """
    project_root = Path(project_root).resolve()
    cfg = _config(project_root)
    if SYNC_KEY not in cfg.raw:
        return LocalSync()
    key = str(project_root)
    if key in _BACKENDS:
        return _BACKENDS[key]
    spec = cfg.raw[SYNC_KEY]
    if not isinstance(spec, dict) or set(spec) != set(SYNC_FIELDS):
        raise SyncError(f"config {SYNC_KEY} must have exactly {', '.join(SYNC_FIELDS)}")
    module_rel, cls_name, options = spec["module"], spec["class"], spec["options"]
    if (not isinstance(module_rel, str) or not module_rel.endswith(".py")
            or Path(module_rel).is_absolute() or module_rel.startswith(("/", "\\"))
            or ".." in Path(module_rel).parts):
        raise SyncError(f"config {SYNC_KEY}.module must be a .py path relative "
                        f"to the project root and inside it, not {module_rel!r}")
    if not isinstance(cls_name, str) or not cls_name.isidentifier():
        raise SyncError(f"config {SYNC_KEY}.class must be a class name")
    if not isinstance(options, dict):
        raise SyncError(f"config {SYNC_KEY}.options must be an object")
    path = project_root / module_rel
    if not path.is_file():
        raise SyncError(f"sync module {module_rel} not found in {project_root}")
    name = "gc_shared_state_sync_" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:12]
    module_spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(module)
    if not hasattr(module, cls_name):
        raise SyncError(f"sync module {module_rel} has no class {cls_name}")
    backend = getattr(module, cls_name)(project_root=project_root,
                                        shared_root=cfg.shared_state_root,
                                        options=options)
    for method in BACKEND_METHODS:
        if not hasattr(backend, method) or not callable(getattr(backend, method)):
            raise SyncError(f"{cls_name} lacks {method}() (contracts/shared_state_sync.md)")
    _BACKENDS[key] = backend
    return backend


def actor(project_root: Path) -> dict:
    """{"agent", "person"} of this clone; person is None without config `people`."""
    from governance_core import ownership, people
    project_root = Path(project_root)
    return {"agent": ownership.topology(project_root)["self"],
            "person": people.current_person(project_root, _config(project_root).raw)}


def _shared_rel(root: str, path: str) -> str | None:
    """`path` relative to shared_state root `root` ('/'-separated), or None."""
    norm_root = os.path.normcase(root).rstrip("\\/")
    if not os.path.normcase(path).startswith(norm_root + os.sep):
        return None
    return path[len(norm_root) + 1:].replace("\\", "/")


class _Tx:
    """The files one transaction changes: their bytes before, and forced paths."""

    def __init__(self, shared_root: Path):
        self.root = os.path.abspath(str(shared_root))
        self.before: dict = {}
        self.forced: set = set()

    def note(self, path: Path) -> None:
        """Keep `path`'s current bytes (None when absent) the first time."""
        key = os.path.abspath(str(path))
        if key in self.before:
            return
        try:
            self.before[key] = Path(key).read_bytes()
        except FileNotFoundError:
            self.before[key] = None
        except (IsADirectoryError, PermissionError):
            return

    def force(self, path: Path) -> None:
        """Push `path` whatever note() saw: a tool changed it before we looked."""
        rel = _shared_rel(self.root, os.path.abspath(str(path)))
        if rel is not None:
            self.forced.add(rel)

    def changed(self) -> list:
        """shared_state rels whose bytes differ from what note() kept, plus forced."""
        out = set(self.forced)
        for key, old in self.before.items():
            rel = _shared_rel(self.root, key)
            if rel is None:
                continue
            p = Path(key)
            now = p.read_bytes() if p.is_file() else None
            if now != old:
                out.add(rel)
        return sorted(out)

    def restore(self) -> None:
        """Put back every noted file, in or outside shared_state."""
        for key, old in self.before.items():
            p = Path(key)
            if old is None:
                if p.is_file():
                    p.unlink()
                continue
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_name(p.name + f".{os.getpid()}.restore.tmp")
            tmp.write_bytes(old)
            os.replace(tmp, p)


def note_write(path: Path) -> None:
    """Call before changing a file; records it in the active transaction, if any."""
    if _STACK:
        _STACK[-1].note(path)


@contextlib.contextmanager
def transaction(project_root: Path, op: str) -> Iterator[None]:
    """Run a lib mutation against the latest shared state and publish it.

    lock -> pull -> body -> push of the shared_state paths the body changed.
    A lock or pull that fails changes nothing and raises SyncError; a refused
    push restores every noted file (the clone's last-seen manifest included)
    and raises SyncError. The backend lock is taken before any local file
    lock. Nested transactions join the outer one. With LocalSync the body
    just runs.
    """
    project_root = Path(project_root)
    if _STACK:
        yield
        return
    sync = load_sync(project_root)
    if isinstance(sync, LocalSync):
        yield
        return
    who = actor(project_root)
    with contextlib.ExitStack() as stack:
        try:
            stack.enter_context(sync.lock(op, who))
        except Exception as exc:  # noqa: BLE001 - any backend failure
            raise SyncError(f"{op}: could not take the shared_state lock; "
                            f"nothing was changed: {exc}") from exc
        try:
            sync.pull()
        except Exception as exc:  # noqa: BLE001 - any backend failure
            raise SyncError(f"{op}: could not pull from the shared_state backend; "
                            f"nothing was changed: {exc}") from exc
        tx = _Tx(_config(project_root).shared_state_root)
        _STACK.append(tx)
        try:
            yield
        finally:
            _STACK.pop()
        paths = tx.changed()
        if paths:
            try:
                sync.push(paths, who)
            except Exception as exc:  # noqa: BLE001 - any backend failure
                tx.restore()
                raise SyncError(f"{op}: the shared_state backend did not take the "
                                f"change, so it was undone locally: {exc}") from exc


class _NoPush:
    """hook_push handle when there is nothing to push to."""

    def force(self, path: Path) -> None:
        """Nothing to record."""


@contextlib.contextmanager
def hook_push(project_root: Path, op: str) -> Iterator[Any]:
    """For hooks: push what the body wrote, plus paths passed to `.force()`.

    No lock, no pull (a pull could overwrite the edit being journaled), and
    never raises: a failed push is logged and the change stays local for the
    backend to publish later.
    """
    project_root = Path(project_root)
    try:
        sync = load_sync(project_root)
    except Exception as exc:  # noqa: BLE001 - hooks fail open
        logger.warning("[shared_sync] %s: backend unavailable: %s", op, exc)
        sync = LocalSync()
    if _STACK or isinstance(sync, LocalSync):
        yield _NoPush()
        return
    tx = _Tx(_config(project_root).shared_state_root)
    _STACK.append(tx)
    try:
        yield tx
    finally:
        _STACK.pop()
    paths = tx.changed()
    if paths:
        try:
            sync.push(paths, actor(project_root))
        except Exception as exc:  # noqa: BLE001 - hooks fail open
            logger.warning("[shared_sync] %s: push failed, kept locally: %s", op, exc)


def session_pull(project_root: Path) -> str:
    """SessionStart: bring the local copy up to date.

    Returns "" on success or without a backend, else a one-line note that
    this session reads the local copy as it was. Never raises.
    """
    try:
        sync = load_sync(Path(project_root))
        if not isinstance(sync, LocalSync):
            sync.pull()
        return ""
    except Exception as exc:  # noqa: BLE001 - never break SessionStart
        return (f"[shared_state] could not pull from the sync backend ({exc}); "
                f"this session reads the local copy as it was")


def _ask(project_root: Path, method: str) -> Any:
    """The backend's answer to optional `method` (OPTIONAL_METHODS), or None.

    None without a backend, when the backend lacks the method, or when
    loading or calling it raises: the answer is only a hint and never fails
    the caller (contracts/shared_state_sync.md §2, 1.1.0).
    """
    try:
        sync = load_sync(Path(project_root))
        if (isinstance(sync, LocalSync) or not hasattr(sync, method)
                or not callable(getattr(sync, method))):
            return None
        return getattr(sync, method)()
    except Exception:  # noqa: BLE001 - a hint, never a failure
        return None


def _ascii(text: str) -> str:
    """`text` with non-ASCII characters escaped (logs and outputs are ASCII)."""
    return text.encode("ascii", "backslashreplace").decode("ascii")


def behind_note(project_root: Path) -> str:
    """One line when the backend says this copy lags the store, else "".

    Shown by read commands, the SessionStart proposal list and doctor
    (contracts/shared_state_sync.md §3). Never raises.
    """
    count = _ask(project_root, "behind")
    if isinstance(count, bool) or not isinstance(count, int) or count <= 0:
        return ""
    return (f"[shared_state] this copy is {count} revision(s) behind the store; "
            f"what is shown may be out of date. Lib writes pull first; the "
            f"backend's own pull refreshes the copy.")


def unpublished_note(project_root: Path) -> str:
    """One line when the backend reports edits the store lacks, else "".

    Shown at every prompt (hooks/sync-status.py) and by doctor
    (contracts/shared_state_sync.md §3). Never raises.
    """
    paths = _ask(project_root, "unpublished")
    if not isinstance(paths, (list, tuple)) or not paths:
        return ""
    names = [_ascii(str(p)) for p in paths]
    shown = ", ".join(names[:NOTE_PATHS_SHOWN])
    if len(names) > NOTE_PATHS_SHOWN:
        shown += f" (+{len(names) - NOTE_PATHS_SHOWN} more)"
    return (f"[shared_state] {len(names)} edit(s) on this machine are not in the "
            f"store yet: {shown}. Other machines do not see them until they are "
            f"published, for example by the next lib write.")
