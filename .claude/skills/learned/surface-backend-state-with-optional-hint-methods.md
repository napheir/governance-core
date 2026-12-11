---
name: surface-backend-state-with-optional-hint-methods
description: "When a consumer-written backend or plugin holds state the agent cannot see (a stale copy, unpublished edits), surface it with optional hint methods on the extension point instead of extra network calls on hot paths"
type: learned
layer: candidate-common
tags: [extension-point, contract, fail-open, hooks, sync, visibility]
created: 2026-12-11
updated: 2026-12-11
---

# surface-backend-state-with-optional-hint-methods

When a consumer-written backend or plugin holds state the agent cannot see (a stale copy, unpublished edits), surface it with optional hint methods on the extension point instead of extra network calls on hot paths

## Preconditions

1. An extension point (backend/plugin class) loaded from consumer code
2. A field report naming the invisible state

## Workflow

1. Name each invisible state from the field report and where it should show (read commands, session start, every prompt, doctor)
2. Ask which component already knows it machine-wide (the backend's base manifest) instead of keeping a per-clone note that goes stale when another clone publishes
3. Add OPTIONAL methods to the extension point contract (minor version): detect with hasattr+callable, never require them, treat None and any exception as no answer
4. Make the contract say cheap-or-None: no downloads, a short timeout of its own, return None rather than wait; local-only where possible so it can run at every prompt
5. Render one ASCII line per hint in a shared helper that never raises (ignore 0/None/bool/non-int, cap listed paths, escape non-ASCII)
6. Wire call sites: read CLIs print first, SessionStart beside the list it qualifies, a small fail-open UserPromptSubmit hook (register in the hook manifest and the fail-open import allowlist), doctor as WARN
7. Contract first: post the signatures to the consumer and wait for confirmation before code
8. Test present/absent/raising/None; drive hooks by subprocess from a temp project; calibrate vs HEAD (old CLI prints nothing for the same backend answer)

## Outputs

- contract minor bump
- shared helper notes
- call-site lines
- new fail-open hook
- tests + HEAD calibration

## Notes

- Rejected: pulling before every read or prompt (seconds on a lossy link); a hook message on every failed push (noisy)
- A per-clone note is wrong when several clones share one copy on a machine
- P-0146 / gc #152 is the worked example
