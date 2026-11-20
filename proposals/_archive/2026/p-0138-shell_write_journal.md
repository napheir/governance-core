---
id: P-0138
agent: core
status: implemented
created: 2026-11-17
approved_at: 2026-11-17
started_at: 2026-11-17
implemented_in: 6618faf
implemented_at: 2026-11-20
owner: core
---

# Proposal P-0138: Journal shell writes to shared_state partition files

> **PRIVATE until released.** This repo is public. This proposal follows P-0135 and P-0136 and describes which shared_state writes the ownership journal does not see. Keep it in `shared_state/` (gitignored) and do not archive it before the fix ships and the owner agrees. STATE, commit messages and release notes use neutral wording until then.

## Trigger

- **Field finding (deva-vani, 2026-11-13; traced 2026-11-16).** Alert `20261113T025132Z-2ffc16` on `todos/platform/active/t-0005-draft_platform_contracts.md` read "changed outside the governance libs before edit:Edit by platform; actor unknown".
  - The journal has platform's edit:Edit at 02:46:29Z leaving sha 46e542a0. Its next edit:Edit at 02:51:32Z found sha_before 44f8bf82, with no journal line in between.
  - Platform's transcript has one Bash call in that window: `sed -i 's/.../.../' .../shared_state/todos/platform/active/t-0005-draft_platform_contracts.md`.
  - So the writer was platform itself, writing its own partition through the shell.
- **This was a declared non-goal.** P-0136 Non-Goals: "Journaling shell writes (Bash `sed -i`, `cp` ...) into one's own partition. They stay unjournaled and surface as alerts. Revisit if owners hit it." Owners have now hit it.
- **Why it matters.** Each such alert is a false positive that the owner has to ack. P-0136 was written to stop exactly this: false alerts train owners to ack by reflex.
- **Owner (2026-11-17):** "起草" (draft it), with the decision-card default: journal the shell writes that scope-guard can already parse.

## Current State (read, not assumed)

- **scope-guard already parses shell write targets.**
  - `governance_core/hooks/scope-guard.py:188-227` `_write_targets(command, cwd)` covers:
    - redirects (`>`, `>>`, `>|`, `&>`, `&>>`, `>&`);
    - every path argument of `mv rm rmdir touch mkdir ln tee truncate unlink chmod`;
    - the last argument of `cp` and `install`;
    - the files of `sed -i` / `--in-place`;
    - `dd of=`.
  - It splits with `shlex` honouring quotes and follows `cd`. Its docstring says it is heuristic by design: writes from scripts or `$VARS` are not seen.
  - `scope-guard.py:230-243` `_check_shared_state_writes`: targets that are `outside` or `own` pass (235-236); `lib-only`, `foreign` and `other` are blocked.
  - `scope-guard.py:277-278`: the core agent exits before any check, so core's shell writes are never parsed.
  - `_segments` and `_write_targets` live in scope-guard. `_guard_common.py:286-315` `shared_state_access` is the shared classifier. `_guard_common.py:26-28` imports only json, os and sys.
- **The journal hooks cover file-editing tools only.**
  - `governance_core/hooks/hooks_manifest.json:26-27`: `own-write-capture.py` (PreToolUse) and `own-write-journal.py` (PostToolUse) both have the matcher `Edit|Write|MultiEdit|NotebookEdit`.
  - `governance_core/ownership.py:45-46`: `EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")` and `VIAS = ("lib", "edit")`.
  - `ownership.py:421-445` `edit_target` keys a capture by `tool_use_id`. `ownership.py:461-482` `capture_before` writes `.governance/pending_writes/<key>.json` = {path, sha_before, ts} for any agent's partition file. `ownership.py:485-505` `journal_edit` journals with `op="edit:<Tool>"`, `via="edit"`.
  - `own-write-journal.py` has a fast path: no `*.json` in `pending_writes/` means exit before importing the package.
- **record_write.** `ownership.py:364-413`: it raises on a `via` outside VIAS. For the owner's own path, it first checks that last-seen leads to `sha_before` through a journal run (387-398). A write by another agent notifies the owner; the severity is info only for a core lib write (`ownership.py:359-361`).
- **Contract.** `governance_core/contracts/shared_state_ownership.md` is v1.2.1. Line 130 says: "Bash writes are not journaled. A shell write to an agent's own partition shows up as an unexplained change." `via` is `lib|edit` (line 106).
- **Field counts (deva-vani, 0.52.0, 2026-11-16).** Platform 6 alerts and experience 1, none acked. Six predate 0.51.1 (the own-Edit false positives P-0136 fixed); the seventh is the case above.

## Scope

- `governance_core/hooks/_guard_common.py`: receives `_segments`, `_write_targets` and their constants from scope-guard, unchanged, plus `import re`.
- `governance_core/hooks/scope-guard.py`: imports them from `_guard_common`. Behaviour is unchanged.
- `governance_core/ownership.py`:
  - `VIAS` gains `bash`;
  - new `shell_targets(project_root, payload)`;
  - `capture_before` and `journal_edit` handle Bash.
- `governance_core/hooks/own-write-capture.py`: adds a Bash fast path that parses without importing the package. `own-write-journal.py`: docstring only.
- `governance_core/hooks/hooks_manifest.json`: adds `Bash` to both matchers.
- `governance_core/contracts/shared_state_ownership.md`: 1.3.0 (§4 shell journal, `via` values, §5 severity, §6 changelog).
- Tests: `governance_core/tools/test_ownership_shell_writes.py` (new); `test_shared_state_partitions.py` must still pass unchanged.
- `docs/core-manual.md` §15.
- Version 0.52.1.

## Design & Contract

### Interfaces, I/O & Realization

- **`_guard_common._write_targets(command: str, cwd: str) -> list[str]`** (moved, unchanged). Input: the Bash command and the cwd. Output: the absolute paths the command would write. Realizer: scope-guard (block decision) and own-write-capture (journal capture) both call this one function.
- **`ownership.shell_targets(project_root: Path, payload: dict) -> tuple | None`** (new).
  - Input: hook payload fields `tool_name` (must be `Bash`), `tool_input.command`, `tool_input.run_in_background`, `cwd`, `tool_use_id`, `session_id`.
  - Output: `(key, [absolute paths])`. The key is `tool_use_id`, or `<session_id>-<sha1 of command>` without one.
  - It returns None when the tool is not Bash, the call runs in the background, or no target is a file in some agent's partition.
- **`ownership.capture_before(project_root, payload)`** (extended). For Bash it writes one pending file per call, `.governance/pending_writes/<key>.json` = `{"tool": "Bash", "files": {rel: sha_before}, "ts"}`. Paths are stored at capture time, because the session's cwd may differ by PostToolUse.
- **`ownership.journal_edit(project_root, payload)`** (extended). For Bash it reads and removes the pending file. For each `rel` whose sha changed, it calls `record_write(op="bash", rel, sha_before, sha_after, via="bash")`. Unchanged files are not journaled.
- **`record_write(..., via="bash")`**: no new logic. `bash` is added to VIAS. A core shell write into another agent's partition notifies that owner as an alert from core (severity rule unchanged: info is only for `via == "lib"`).
- **own-write-capture.py** (PreToolUse, fail-open, already in FAIL_OPEN_GC_IMPORTERS).
  - For Bash, the hook loads the sibling `_guard_common.py` and calls `_write_targets`.
  - It imports `governance_core` only when a target lies under the shared_state root. Most Bash calls therefore cost one parse, the same as scope-guard does now.
- **own-write-journal.py** (PostToolUse): unchanged code. Its existing fast path (no pending file, exit) covers Bash.
- **Realizers, end to end:** Claude Code runs the two hooks; ownership.py writes the pending file and the journal line; foreign-change-notice (SessionStart) reads the journal through `_chain`. Nothing new runs outside these.

### Field Dictionary

| field | type | meaning | producer | consumer | constraints / allowed values |
|-------|------|---------|----------|----------|------------------------------|
| journal `via` | str | how the write was made | record_write | scan, `_chain`, `_severity` | `lib`, `edit`, `bash` (new); governed by contracts/shared_state_ownership.md §4 |
| journal `op` | str | the operation | record_write callers | notice detail text | `bash` for a hook-journaled shell write; contracts/shared_state_ownership.md §4 |
| pending `tool` | str | which tool made the capture | capture_before | journal_edit | `Bash`; absent on Edit captures (1.2 format); contracts/shared_state_ownership.md §4 |
| pending `files` | object rel -> sha or null | shas of every partition target just before the command | capture_before | journal_edit | rel is '/'-separated under shared_state; contracts/shared_state_ownership.md §4 |
| pending `ts` | str ISO-8601 Z | capture time, for the 24 h prune | capture_before | `_prune_pending` | as in 1.2; contracts/shared_state_ownership.md §4 |
| hook input `tool_input.run_in_background` | bool | background Bash call | Claude Code | shell_targets | true means no capture; N/A for contracts (Claude Code input) |

### Flow

```
Bash call
  -> PreToolUse: scope-guard       (blocks foreign / lib-only targets; non-core only)
  -> PreToolUse: own-write-capture  _write_targets -> any under shared_state?
                                    no  -> exit (no package import)
                                    yes -> pending_writes/<key>.json {files: rel -> sha}
  -> the command runs
  -> PostToolUse: own-write-journal pending? -> for each changed rel:
                                    record_write(op="bash", via="bash")
                                    -> _journal.jsonl line (+ owner notice if foreign)
                                    -> actor's last-seen manifest moves (own path)
SessionStart: foreign-change-notice scan -> _chain explains the change -> no alert
```

## Non-Goals

- **Writes the parser cannot see.** These stay unjournaled and keep surfacing as alerts, which is the safe direction:
  - Python or other scripts (`open(...).write`, heredocs);
  - `$VAR` paths and globs (`sed -i ... *.md`);
  - directory operations (`rm -r dir`, `mv dir/ x`).
- **Background commands** (`run_in_background`). PostToolUse fires at launch, before the command writes, so there is nothing to compare.
- **Snapshotting a whole partition around each Bash call.** It would credit any concurrent foreign write anywhere in the partition to the owner; see Alternatives.
- **Changing scope-guard's block decisions.** It still blocks foreign and lib-only targets for non-core agents and still lets core through unchecked.
- **Acking the existing deva-vani alerts.** That is their owner's word.

## Open Questions

1. **Own targets only, or every partition target?** Leaning: every partition target, like Edit.
   - Non-core agents' foreign shell writes are blocked by scope-guard before they run, so this changes only core.
   - Core's shell write into another agent's partition then reaches that owner as an alert from core instead of from "unknown".
2. **Failed commands.** If PostToolUse does not fire for a Bash call that fails, its writes are not journaled. Leaning:
   - Phase 1 checks the Claude Code hook docs for a failure event (`PostToolUseFailure`) and registers the journal hook there too if it exists.
   - Otherwise the capture expires after 24 h and the change surfaces as an alert, the safe direction.
3. **Version.** Leaning: 0.52.1. It adds a `via` value (contract minor), but no CLI or config changes.

## Alternatives & Rationale

- **A. Journal the parsed targets (chosen).**
  - It reuses the parser scope-guard already trusts, and the capture/journal pair P-0136 built for Edit.
  - Residual risk: a foreign write to the same file while the command runs is credited to the actor. Edit has the same window, but a Bash command can run longer.
- **B. Block parsed shell writes into one's own partition and point the agent to Edit/Write.** Stricter, with no new window. But `mv` and `rm` have no Edit equivalent, so moving a todo from `active/` to `done/` would either be blocked or still alert. Rejected for that friction.
- **C. No code change; tell agents to use Edit/Write.** Cheapest, and deva-vani was told this as a stopgap. Every slip is a false alert for the owner to ack, which is the reflex P-0136 set out to stop. Rejected as the fix, kept as advice.
- **D. Hash the whole partition before and after each Bash call.** Catches script writes too. But it credits any concurrent foreign write anywhere in the partition to the owner, and it hashes the partition on every Bash call. Rejected.

## Guardrails

- **scope-guard** stays fail-closed. Moving the parser into `_guard_common` keeps its existing import path, which already exits fatally when `_guard_common` is missing. `test_shared_state_partitions.py` must pass unchanged, which shows the block decisions did not move.
- **edit-write-guard**: untouched.
- **Runtime import discipline:** own-write-capture is already a registered fail-open importer. The Bash fast path loads `_guard_common` by file path, like scope-guard, and imports the package only when a target is under shared_state.
- **command-guard / boundary-guard / sensitive-data-guard:** not affected.
- **Privacy:** neutral wording in public text until released (see the header).

## Phases

### Phase 1: Shell writes are journaled

- Deliverables:
  - Move `_segments` / `_write_targets` into `_guard_common` (plus `import re`); scope-guard imports them.
  - `shell_targets`; Bash branches in `capture_before` and `journal_edit`; `VIAS` gains `bash`.
  - The own-write-capture fast path; `Bash` added to both manifest matchers.
  - Resolve OQ2 against the Claude Code hook docs; register on the failure event if it exists.
  - Contract 1.3.0; core-manual §15; version 0.52.1.
  - Tests in `test_ownership_shell_writes.py`:
    - the field replay: Edit, then `sed -i`, then Edit, gives no alert;
    - `>` / `tee` / `cp` / `mv` / `rm` in one's own partition give no notice;
    - a core shell write into another partition gives that owner an alert from core with op `bash`;
    - a Python heredoc write still alerts;
    - a capture with no PostToolUse still alerts;
    - a background call makes no capture;
    - a Bash call with no shared_state target does not import the package.
- Validation: full suite; command-guard script suite; `governance-core upgrade --project-root .`; doctor; the field replay calibrated against 0.52.0 (alert there, none here).
- Exit criteria: committed; /wrap-up.

### Phase 2: Release and field check

- Deliverables: with owner confirmation, release. Then ask deva-vani to rerun the field case: platform edits its own todo with `sed -i`, then with Edit, and reports the notice count.
- Validation: no new alert at deva-vani for that sequence.
- Exit criteria: report received. Complete and archive together with P-0135 and P-0136, after the owner's go-ahead.

## Approval Criteria

> Each item pairs a plain-language acceptance with ONE discriminating check token
> (`cmd: <exit 0 = pass>` / `agent-rubric: <ref>` / `human-verify: <sentence>`; see
> contracts/proposal_gate_schema.md). An item with no check token is prose, not an
> acceptance signal.

- [ ] Every Field Dictionary entry names its governing `contracts/` file (or is N/A) — human-verify: each row cites contracts/shared_state_ownership.md or says N/A with a reason
- [ ] Every user-facing capability / mutation has a named realizer — human-verify: capture, journal and notice each name the hook or function that performs them
- [ ] All Open Questions are resolved or explicitly deferred — human-verify: the owner has ruled on OQ1-OQ3
- [ ] Own shell writes no longer alert, unparseable ones still do, and core's foreign shell writes are attributed — cmd: python -m pytest tools/test_ownership_shell_writes.py -q
- [ ] scope-guard's block decisions are unchanged after the parser move — cmd: python -m pytest tools/test_shared_state_partitions.py -q
- [ ] No regressions — cmd: python -m pytest tools/ maintainer/ -q
- [ ] The field sequence gives no new alert at deva-vani — human-verify: deva-vani's core reports the notice count before and after the replay

## Validation Plan

- Unit tests above, run from the root `tools/`.
- Calibration: the field replay on 0.52.0 code (exec'd from `git show`) raises the alert; on the new code it does not.
- Dogfood: upgrade the hub, then doctor. The hub is single-agent, so the journal is a no-op here; the field check is at deva-vani.

## Rollback / Recovery

- Revert the release commit. Journal lines with `via: "bash"` stay valid history for older readers:
  - `_chain` reads only the shas;
  - scan reads `via` only to pick a severity, and any value other than `lib` gives alert (`ownership.py:547-550`).
  - So a 0.52.0 clone treats a `bash` line from a newer clone as an attributed alert, never an error.
- Leftover Bash pending files are pruned after 24 h.

## Risks

- **A foreign write during the command is credited to the actor** (low probability). It needs an unparseable foreign write to the same file within the command's run time; parseable foreign shell writes by non-core agents are blocked first. Mitigation: documented in the contract as a known limit; the chain check still alerts on any change made before the command started.
- **Parser drift between block and journal** (low). Prevented by construction: one function serves both.
- **Per-call cost** (low). One extra parse per Bash call, and a package import only when a target is under shared_state.
- **Mixed versions across clones** (low). A clone still on 0.52.0 reads a `bash` line from an upgraded clone as an alert from that agent, not as unknown (see Rollback). Upgrading all clones together, as deva-vani does, avoids even that.

## As-built notes

**Phase 1 (2026-11-17)**
- **OQ2 resolved: the failure event exists.**
  - The installed Claude Code 2.1.286 lists `PostToolUseFailure` among its hook events. Its input carries `tool_name`, `tool_input`, `tool_use_id` and `error`. This was checked in the binary, because the public changelog does not mention it.
  - The settings docs say a client that does not know an event skips that entry with a settings warning and keeps the rest of the file. Older clients therefore lose only the failure journal, never the guards.
  - It is a separate hook file, `own-write-journal-failure.py`, because the manifest maps one event per file; no manifest schema change. It is registered in FAIL_OPEN_GC_IMPORTERS. The manifest now has 24 hooks; doctor reports hooks=25, hooks_registered=24.
- **Deviation for the owner: directory targets.** Non-Goals said directory operations stay alerts.
  - In practice the common todo move is `mv a.md done/`, whose parsed target is the directory. Treating that as a file would have crashed the capture (no journal at all).
  - Built: a target that is an existing directory is recorded in `dirs`, its direct child files are captured, and files that appear directly inside it count as created.
  - Still alerting: anything below the direct children (`rm -r dir` with subfolders, `mv dir/ x` with nested files).
  - The attribution window is the same as for files.
  - **Owner ruling (2026-11-17): "保留"** (keep it).
- **Release.** The owner confirmed the 0.52.1 release on 2026-11-17 ("确认发布").
- **Parser.** `_segments` / `_write_targets` moved unchanged into `_guard_common` as `shell_segments` / `shell_write_targets`, plus `import re`. scope-guard imports them, and its now-unused `native_path` import is dropped. `test_shared_state_partitions.py` (46) passes unchanged.
- **Fast path.** own-write-capture parses Bash with the sibling `_guard_common` and imports the package only when a target is under shared_state. A test proves this with a fake package that leaves a marker when imported.
- **Calibration.** In-suite: with no Bash hook (0.52.0 behaviour), the field sequence Edit, then shell write, then Edit gives the "before edit:Edit by platform; actor unknown" alert. With the hooks it gives none.
- **Validation.**
  - `test_ownership_shell_writes.py`: 15 tests.
  - Full suite: 558 passed. command-guard: 42/42.
  - doctor OK. The hub's generated wiring shows the PostToolUseFailure group.
  - Wheel: only `governance_core*`; the new hook and test are in it; no `maintainer/`.
- Contract 1.3.0, core-manual §15, version 0.52.1.

**Field check passed (2026-11-20), on 0.53.0**
- deva-vani's core ran the replay in a fresh platform session (agent-platform-bb, SessionStart `startup`). Step 0 wiring was confirmed: capture, journal and failure-journal each match `Edit|Write|MultiEdit|NotebookEdit|Bash`.
- Baseline: 0 un-acked platform notices; journal 667 lines; t-0005 at sha 0cdffb59, equal to its last row's sha_after.
- Journal rows written:
  - 668: `sed -i '$a ...'`, op bash, via bash, actor platform, 0cdffb59 -> bbb1af8d.
  - 669: Edit, op edit:Edit, via edit, actor platform, bbb1af8d -> 0cdffb59.
  - The prev hashes chain from 667 to 669, and verify_chain returns ok.
- Notices afterwards: none un-acked for platform.
- **Where the check bites.** The deciding check is the notice count right after the Edit, not the next SessionStart:
  - At write time, `record_write` compares the actor's manifest sha with the Edit's sha_before and raises the gap alert when no journal run explains the difference (`ownership.py:388-398`).
  - On 0.52.0 the sed left no row, so the Edit would have found manifest 0cdffb59 against file bbb1af8d and alerted on the spot. This is the original "before edit:Edit by platform; actor unknown" alert; `test_without_bash_hooks_the_field_case_alerts` asserts it without a scan.
  - On 0.53.0 the bash row moved the manifest to bbb1af8d first, so the Edit passed silently.
- **The SessionStart step adds nothing for this replay.** deva-vani's core pointed out that the replay ends at its starting sha, so `scan` skips t-0005 without reading the journal (`ownership.py:640`), whatever was journaled.
  - As a cross-check, they ran `_chain` read-only on the real journal up to the sed row (0cdffb59 -> bbb1af8d). The bash row explained it, as an own write.
  - The Phase 2 text below should have said "the notice count right after the Edit". For a future replay that also exercises the scan, leave a net change in place across one SessionStart.
- **No notice was created and then acked in between** (deva-vani core, 2026-11-20).
  - `notices/platform/` holds exactly 6 files, all acked, and every timestamp in them is at or before 2026-11-16T02:39:39Z.
  - `find -newermt '2026-11-20 02:05:37 UTC'` finds nothing under `notices/` for any agent.

## State Log

- 2026-11-17: draft created by core agent (P-0138)
- 2026-11-17: draft → pending (submit for review) by core
- 2026-11-17: pending → approved (owner: 批准P-0138 (decision-card defaults: OQ1 journal every partition target; OQ2 register on a failure event if Claude Code has one, else failed commands keep alerting; OQ3 version 0.52.1)) by core
- 2026-11-17: approved → in-progress (start Phase 1 (shell writes are journaled)) by core
- 2026-11-20: in-progress → implemented (released 0.52.1; field check passed 2026-11-20 on 0.53.0; owner: 按默认 (archive)) by core
