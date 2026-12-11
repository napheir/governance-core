# -*- coding: utf-8 -*-
"""
Claude Code UserPromptSubmit hook: sync-status.py (P-0146).

Says at every prompt, in one line for the owner and the agent, when this
machine holds shared_state edits that the sync backend has not published
yet: a failed hook push, or an edit no hook pushed, would otherwise stay
invisible (contracts/shared_state_sync.md §3, 1.1.0). The line comes from
the backend's optional `unpublished()`; it disappears once the edits are
published.

Silent without config `shared_state_sync`, without that method, or when
the backend cannot tell. Imports governance_core inside main()'s try; any
failure exits 0 without output (registered in
runtime_import_audit.FAIL_OPEN_GC_IMPORTERS).

Exit code: always 0 (informational only, never blocks).
"""
import json
import sys
from pathlib import Path


def main() -> None:
    """Print the unpublished-edits line when there is one; never block."""
    try:
        sys.stdin.buffer.read()
    except Exception:  # noqa: BLE001 - the payload is not needed
        pass
    root = Path(__file__).resolve().parent.parent.parent
    try:
        from governance_core import shared_sync
        note = shared_sync.unpublished_note(root)
        if note:
            sys.stdout.write(json.dumps({
                "systemMessage": note,
                "hookSpecificOutput": {"hookEventName": "UserPromptSubmit",
                                       "additionalContext": note},
            }) + "\n")
    except Exception:  # noqa: BLE001 - never block a prompt
        pass
    sys.exit(0)


if __name__ == "__main__":
    main()
