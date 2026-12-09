# Contract: shared_state sync points

**Version**: 1.0.0
**Status**: active
**Owner**: core
**Consumers**:
- `governance_core/shared_sync.py` (implementation);
- `tools/proposal_lib.py`, `tools/notices.py` (transactions);
- `governance_core/ownership.py`, `hooks/own-write-journal.py`, `hooks/own-write-journal-failure.py`, `hooks/foreign-change-notice.py` (hook pushes, SessionStart pull);
- `governance_core/installer.py` (doctor);
- a project's own backend module and its own libs (§2, §4).

Several people may run a project's agents on several machines (P-0145, `shared_state_ownership.md` §3.1). Each machine then keeps its own copy of shared_state, and a backend the project writes keeps the copies in step. This contract says when gc calls that backend and what the backend must guarantee. **gc ships no backend.**

## 1. Configuration

```json
"shared_state_sync": {"module": "tools/shared_state_backend.py",
                      "class": "Backend", "options": {}}
```

- **Fields.** Exactly `module`, `class` and `options`.
  - `module` is a `.py` path relative to the project root and inside it.
  - `class` is a class name in that module.
  - `options` is an object passed to the class as is.
- **Construction.** `cls(project_root=<Path>, shared_root=<Path>, options=<dict>)`, once per project root per process.
- **Absent key.** No backend: the shared_state folder is the only copy and every sync point below is a no-op. This is the behaviour before P-0145.
- **doctor** prints `shared_state sync: <class> from <module>`, or a WARN with the reason the backend does not load.
- **Placement.** gc's libs and hooks import the module in every clone, each from that clone's own copy.
  - Keep it where only core may change it, outside every business allow rule; the branch scope audit (`shared_state_ownership.md` §1) then reports a business change to it.
  - A changed copy affects only the clone that holds it. It cannot change the clone's person, which is signed into the authorization code.

## 2. Backend interface

| method | must |
|--------|------|
| `pull() -> None` | Bring the local copy up to date with the shared store, as one consistent snapshot. Never overwrite a local file whose local change has not been pushed; raise instead. |
| `lock(op: str, actor: dict)` | Return a context manager that is exclusive across all machines. gc holds it from before `pull` until after `push`. |
| `push(paths: list[str], actor: dict) -> None` | Publish each shared_state path (relative, `/`-separated): a present file by its bytes, an absent one as a deletion. Raise to refuse, e.g. when the server's own check by person and path fails. |

- **`actor`** is `{"agent": <name>, "person": <name or None>}`. `person` is None without config `people`.
- **What to carry.** At least:
  - the `proposals/` tree and its ledger;
  - every journal file (`_journal*.jsonl`);
  - `notices/`;
  - the partitions and lib-only paths the project declares.
  
  Data that belongs to one machine may stay out.
- **Never carry** `*.lock` and `*.tmp`. Nothing outside the shared_state root is ever passed to the backend; the clone's last-seen manifest and pending captures stay clone-local.
- **Authentication** is the backend's own. It may read the clone's `.governance/auth_code` and verify it with `governance_core.auth.codec.verify_auth_code(code, codec.load_bundled_public_key())` to learn the `holder`. gc stores no backend credential.

## 3. When gc calls the backend

| moment | calls | on failure |
|--------|-------|------------|
| `proposal_lib` create, transition, link, handoff, orchestrate, archive, migrate-ledger; `notices.py ack` | `lock` -> `pull` -> the change -> `push` of what changed | A failed `pull`: nothing changes and the command fails. A refused `push`: every file the change touched is put back, the clone's last-seen manifest included, and the command fails. |
| own-write journal hooks (Edit/Write and shell writes of partition files) | `push` of the edited files, the journal and any notice | Logged. The change stays local for the backend to publish later. |
| SessionStart (`foreign-change-notice.py`) | `pull`, then `push` of the notices the scan wrote | A failed `pull` adds one line: the session reads the local copy as it was. A failed `push` is logged. |

- **What changed.** Each gc writer calls `shared_sync.note_write(path)` before it changes a file. The paths whose bytes differ afterwards are pushed, plus any file a hook names explicitly (a tool already changed it).
- **Ids stay unique.** `create` allocates the next id inside `lock`, after `pull`, so the ledger is current. This holds as long as `lock` is exclusive across machines.
- **Journals do not conflict.** Each person appends to their own journal (`shared_state_ownership.md` §4), so machines never append to the same file.
- **Known limits.**
  - SessionStart hooks run in parallel. The proposal list (`session-context.py`) may show the copy from before the pull.
  - Hooks push without the lock. Two machines can push the same file outside a transaction only for a person's own partition files and the notices of their own SessionStart; the backend decides how to merge such a race.

## 4. Consumer libs

A project's own lib takes part the same way:

```python
from governance_core import ownership, shared_sync

with shared_sync.transaction(project_root, "todo-add"):
    shared_sync.note_write(path)      # before each change
    ...                               # write the file
    ownership.record_write(project_root, "todo-add", rel, before, after)
```

Without a backend the block just runs.

## 5. Versioning

SemVer. Minor = a new optional method or field. Major = a change to an existing method's contract or to the call points (needs a `proposals/` entry).

| version | change |
|---------|--------|
| 1.0.0 | First version (0.58.0, P-0145). |
