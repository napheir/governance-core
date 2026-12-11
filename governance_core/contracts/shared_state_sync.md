# Contract: shared_state sync points

**Version**: 1.1.0
**Status**: active
**Owner**: core
**Consumers**:
- `governance_core/shared_sync.py` (implementation);
- `tools/proposal_lib.py`, `tools/notices.py` (transactions; the behind line on reads);
- `governance_core/ownership.py`, `hooks/own-write-journal.py`, `hooks/own-write-journal-failure.py`, `hooks/foreign-change-notice.py` (hook pushes, SessionStart pull);
- `hooks/session-context.py` (the behind line at SessionStart), `hooks/sync-status.py` (the unpublished line at each prompt);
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
| `pull() -> None` | Bring the local copy up to date with the shared store, as one consistent snapshot. Never overwrite a local file whose local change has not been pushed. It may first publish such a change (one a failed hook push left behind) when the store still holds the base it was made on; raise only on a real conflict. Record that publish as the earlier edit's, not under the operation that is running; gc's journal already holds the edit's own line from when it was made. |
| `lock(op: str, actor: dict)` | Return a context manager that is exclusive across all machines. gc holds it from before `pull` until after `push`. If taking it raises, the command fails with nothing changed. Leaving it must not raise when the release fails, because the change is already published by then: log the failure and let the lease free the lock. |
| `push(paths: list[str], actor: dict) -> None` | Publish each shared_state path (relative, `/`-separated): a present file by its bytes, an absent one as a deletion. Raise to refuse, e.g. when the server's own check by person and path fails. |

**Optional methods (1.1.0, P-0146).** A backend may implement either, both or neither. Without them gc behaves as in 1.0. gc treats an exception from either as None.

| method | must |
|--------|------|
| `behind() -> int \| None` | Say how many store revisions this machine's copy lacks: 0 when it is current, None when the backend cannot tell. Download no files. Answer quickly: gc calls it on read commands and at SessionStart, so on a slow or unreachable link return None rather than wait. |
| `unpublished() -> list[str] \| None` | List the carried shared_state paths (relative, `/`-separated) whose local bytes differ from what this machine last pulled or pushed: edits the store does not have yet, whatever the reason (a failed hook push, or none attempted). None when the backend cannot tell. Local only: no network. gc calls it at every prompt. |

- Both answer for the machine, not the clone: the clones on one machine share one copy.

- **`actor`** is `{"agent": <name>, "person": <name or None>}`. `person` is None without config `people`.
- **What to carry.** At least:
  - the `proposals/` tree and its ledger;
  - every journal file (`_journal*.jsonl`);
  - `notices/`;
  - the partitions and lib-only paths the project declares.

  Data that belongs to one machine may stay out.
- **Never carry** `*.lock` and `*.tmp`. Nothing outside the shared_state root is ever passed to the backend; the clone's last-seen manifest and pending captures stay clone-local.
- **Authentication** is the backend's own. gc stores no backend credential.
  - **Never send the code anywhere.** It is a credential: whoever receives it can use it. Identify callers by the server's own means, such as a private network's node identity mapped to a person.
  - The backend may read the holder locally to check `actor.person`: decode it with `codec.decode_payload`, or verify it with `codec.verify_auth_code(code, codec.load_bundled_public_key())`, which takes about a second.
  - gc fills `actor.person` from the holder without verifying the signature. It is `unknown` when the code names no listed person.
- **Lock order.** gc takes `lock` before any local file lock and never while holding one. Hooks and the SessionStart pull never take it.
- **How long gc holds `lock`.** Your `pull`, then gc's local work, then your `push`.
  - The local work normally takes milliseconds and never waits for a person.
  - Worst case, it waits up to 10 s for the proposal ledger lock and 10 s for the journal lock. A move to `implemented` also runs two git calls of up to 5 s each. In total that is about 30 s.
  - A lease of 60 s plus your own pull and push time covers it; otherwise renew the lease.

## 3. When gc calls the backend

| moment | calls | on failure |
|--------|-------|------------|
| `proposal_lib` create, transition, link, handoff, orchestrate, archive, migrate-ledger; `notices.py ack` | `lock` -> `pull` -> the change -> `push` of what changed | A failed `pull`: nothing changes and the command fails. A refused `push`: every file the change touched is put back, the clone's last-seen manifest included, and the command fails. |
| own-write journal hooks (Edit/Write and shell writes of partition files) | `push` of the edited files, the journal and any notice | Logged. The change stays local for the backend to publish later. |
| SessionStart (`foreign-change-notice.py`) | `pull`, then `push` of the notices the scan wrote | A failed `pull` adds one line: the session reads the local copy as it was. A failed `push` is logged. |
| `proposal_lib` list and show; `notices.py list`; SessionStart proposal list (`session-context.py`) | `behind()`, if the backend has it | None, 0 or an exception: nothing is shown. N > 0: one line before the output, `[shared_state] this copy is N revision(s) behind the store; ...`. The command itself never fails. |
| every prompt (`sync-status.py`, UserPromptSubmit) | `unpublished()`, if the backend has it | None, an empty list or an exception: nothing is shown. Otherwise one line for the owner and the agent, `[shared_state] N edit(s) on this machine are not in the store yet: <up to 5 paths> ...`, until the edits are published. The prompt is never blocked. |
| doctor | `behind()` and `unpublished()`, if present | The same lines, as WARN. |

- **What changed.** Each gc writer calls `shared_sync.note_write(path)` before it changes a file. The paths whose bytes differ afterwards are pushed, plus any file a hook names explicitly (a tool already changed it).
- **Ids stay unique.** `create` allocates the next id inside `lock`, after `pull`, so the ledger is current. This holds as long as `lock` is exclusive across machines.
- **Journals do not conflict.** Each person appends to their own journal (`shared_state_ownership.md` §4), so machines never append to the same file.
- **Journals only grow.** gc only appends to a journal file, with two exceptions:
  - at 5 MB, rotation renames the file and starts a new one;
  - a local restore after a refused push cuts the file back to what the store already holds.

  A backend may therefore send only the appended suffix when the new bytes start with the stored ones.
- **Hook pushes run without `lock`.** A server may accept them with its own base check or refuse them. A refused one is published later, for example by the next `pull`.
- **A machine that joins with an older copy.** Replace the copy with a full pull, but keep each clone's `.governance/state_seen.json`.
  - The first SessionStart then checks the gap. Changes the journals explain are not reported again: their notices were written when the change was made and arrive with the pull.
  - Only changes no journal explains become actor-unknown alerts. These include writes a clone made to the old copy.
  - Resetting `state_seen.json` would turn that scan into a first run that accepts everything silently.
  - Leftover `.governance/pending_writes/` files are harmless: they are keyed by tool call and pruned after 24 h. Delete them only while no session runs.
- **Known limits.**
  - SessionStart hooks run in parallel. The proposal list (`session-context.py`) may show the copy from before the pull; with `behind()` it then says so.
  - Reads do not pull. A long session reads the copy from its last pull or lib write; with `behind()`, reads say how far behind it is.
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
| 1.1.0 | Optional `behind()` and `unpublished()` (#152, P-0146, in 0.59.0). Reads and the SessionStart proposal list say when the copy is behind the store; every prompt says when this machine holds unpublished edits; doctor reports both. |
| 1.0.2 | From the first field run (#151), in 0.58.1. A change that `pull` publishes for a failed hook push is recorded as that earlier edit's. Leaving `lock` does not raise when the release fails; the lease frees the lock. |
| 1.0.1 | Answers to the first backend review (#151), in 0.58.1. A failed `lock` fails the command with nothing changed (before 0.58.1 it surfaced unwrapped, still with nothing changed). `pull` may publish changes a failed hook push left behind. Spelled out: never send the code; lock order and how long gc holds the lock; journals only grow; hook pushes run without the lock; a machine joining with an older copy. |
| 1.0.0 | First version (0.58.0, P-0145). |
