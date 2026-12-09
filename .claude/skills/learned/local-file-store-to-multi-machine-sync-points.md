---
name: local-file-store-to-multi-machine-sync-points
description: "When a lib-managed local folder (locks + atomic writes + an append-only hash-chained journal) must be shared by writers on several machines: keep the folder as the working copy and add sync points (lock/pull/push) around every mutation, instead of abstracting storage"
type: learned
layer: candidate-common
tags: [shared-state, sync, multi-machine, journal, hash-chain, transactions]
created: 2026-12-09
updated: 2026-12-09
---

# local-file-store-to-multi-machine-sync-points

When a lib-managed local folder (locks + atomic writes + an append-only hash-chained journal) must be shared by writers on several machines: keep the folder as the working copy and add sync points (lock/pull/push) around every mutation, instead of abstracting storage

## Preconditions

1. State lives in one folder written through libs with filelock + os.replace
2. More than one machine needs to write it
3. Some files are edited directly by tools, not only through the libs

## Workflow

1. Keep the local folder as each machine's working copy when agents or tools edit its files directly (Edit/Write); do not replace file access with a storage API
2. Define a backend protocol with three calls - pull, lock(op, actor), push(paths, actor) - named by a config key that points at the consumer's own module; no key means a no-op LocalSync so existing projects are unchanged
3. Wrap every lib mutation as lock, pull, re-read and validate, write, push of changed paths; have each writer call note_write(path) before changing a file so the transaction knows the before-bytes
4. On a refused push restore every noted file, including clone-local state such as last-seen manifests; on a failed pull change nothing; raise a RuntimeError subclass so existing CLI error handling reports it
5. Hooks that journal an edit push only, fail-open, with no pull (a pull could overwrite the edit being journaled)
6. Split every append-only hash-chained log into one file per writer (person or machine) so two machines never append to the same file; readers merge by timestamp and verify each chain separately
7. Use cheap decode for attribution and full signature verification only at the security gate; measure verify cost before putting it on a hook path
8. Test with a fake backend copying to a server folder under a server-side filelock, two simulated machines, and a calibration case showing the failure (duplicate ids) without sync

## Outputs

- governance_core/shared_sync.py (P-0145)
- contracts/shared_state_sync.md
- tools/test_shared_state_sync.py

## Notes

- SessionStart hooks run in parallel, so only the hook that pulls sees the fresh copy
- On Windows a path like /abs is not absolute; also refuse a leading slash and .. for module paths that must stay inside the project
- Nested transactions should join the outer one
- gc ships the sync points only; the backend belongs to the consumer (P-0145 split)
