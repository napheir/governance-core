---
id: P-0136
agent: core
status: implemented
created: 2026-11-12
approved_at: 2026-11-12
started_at: 2026-11-12
implemented_in: e84d887
implemented_at: 2026-11-20
owner: core
---

# Proposal P-0136: Make ownership notices reliable: journal own edits, keep info until seen

> **PRIVATE until released.** This repo is public. This proposal follows up on P-0135 and names one masking gap and one tool-coverage gap. Keep it in `shared_state/` (gitignored) and do not archive it before the fix ships. STATE, commit messages and release notes use neutral wording until then.

## Trigger

P-0135 (0.51.0) runs at deva-vani. Their core reported three problems, and we found one more while reading the code:

1. **Missed notice (2026-11-06).** deva-vani's owner did not see the SessionStart `[Changed by others]` message after a resume. The hook had already auto-acked that info notice when it emitted it, so nothing was left to show.
2. **False alerts (2026-11-10).** An agent's own body Edit of its own in-flight proposal raised a foreign-write alert with actor unknown. The notice is `notices/content/20261110T011031Z-a404d1`. `/proposal` tells agents to fill body sections with a direct Edit, so every sanctioned edit becomes an alert. That trains owners to ack alerts by reflex.
3. **Masking (found while reading the code).** When an agent writes its own file, its last-seen manifest moves to the new sha without checking the old one. An unjournaled change made just before that write is then never reported.
4. **Tool coverage.** edit-write-guard is registered for `Edit|Write` only. Other file-editing tools are not covered.

Our owner approved drafting this on 2026-11-12: "可以起草这个proposal". It follows the plan already discussed: info notices are no longer acked at emission; alerts get a delivery guarantee; acked notices stay reviewable.

## Current State (read, not assumed)

- **Only libs journal.** `governance_core/ownership.py:270-301` `record_write()` is the only writer of journal lines. proposal_lib and consumer libs call it. No hook journals an Edit/Write.
  - edit-write-guard lets a business agent's own-partition write through (`governance_core/hooks/edit-write-guard.py:769`, `_check_shared_state`; `"own"` at `governance_core/hooks/_guard_common.py:306`).
  - edit-write-guard exits early for core (`governance_core/hooks/edit-write-guard.py:740`).
  - So both an owner's body Edit and a core direct Edit end up as "actor unknown".
- **Body edits are direct.** `governance_core/commands/proposal.md:120`: "直接 Edit 文件 body 部分，不动 frontmatter".
- **Scan explains a change by its end sha only.** `governance_core/ownership.py:325-338` builds `by_after[(path, sha_after)]` and skips a change if any journal record ends at the current sha. It never checks that a chain of records leads there from the last-seen sha.
- **Own writes move the manifest blindly.** `governance_core/ownership.py:294-301`: when `owner == actor`, `seen[rel] = sha_after` is set with no comparison of `seen[rel]` to `sha_before`.
  - Sequence: seen S0, then an unjournaled raw write F, then an owner lib or Edit write F -> O. The manifest becomes O, and F is never reported.
  - In deva-vani's case, a SessionStart scan happened to run between the Edit (2026-11-09T06:13:29Z) and the next lib op (2026-11-10T01:45:10Z). Without that scan, the lib op would have absorbed the change silently.
- **Scan reads only the current journal.** `governance_core/ownership.py:154-166` `journal_records()` does not read rotated journal files. A chain lookup must also read them.
- **Info notices are acked at emission.** `governance_core/hooks/foreign-change-notice.py:79-81` acks every un-acked info notice right after writing the JSON. The hook discards stdin at `governance_core/hooks/foreign-change-notice.py:64`, so it never sees `session_id` or `source`.
  - Contract: `governance_core/contracts/shared_state_ownership.md:138` and `:156` ("acked automatically once shown").
- **Display evidence.**
  - Our owner saw the hub's SessionStart `[WARN] hub session is not on the repo source` in the UI on 2026-11-10 (session compact/resume). I had not relayed it.
  - deva-vani's owner did not see `[Changed by others]` on resume (2026-11-06). The cause is unknown.
  - The Claude Code docs do not specify how SessionStart `systemMessage` is shown. A UserPromptSubmit hook's `decision: "block"` + `reason` is documented to be shown to the user and to erase the prompt. It is the only documented channel that reaches the human.
- **Tool coverage.** `governance_core/hooks/hooks_manifest.json` registers `edit-write-guard.py` for `Edit|Write`, while `proposal-classify-fast.py` already uses `Edit|Write|MultiEdit|NotebookEdit`.
  - The guard reads only `tool_input.file_path` (`governance_core/hooks/edit-write-guard.py:683`). NotebookEdit passes `notebook_path`.
  - The content scan reads `Write.content` and `Edit.new_string/edits` only (`governance_core/hooks/edit-write-guard.py:729-736`).

## Scope

- `governance_core/ownership.py`: a per-path chain check; record_write with `via`, the gap check and alert; edit capture and journal helpers; shown-tracking and acked listing; the alert-gate helper.
- New fail-open hooks:
  - `governance_core/hooks/own-write-capture.py` (PreToolUse);
  - `governance_core/hooks/own-write-journal.py` (PostToolUse);
  - `governance_core/hooks/notice-gate.py` (UserPromptSubmit).
- `governance_core/hooks/foreign-change-notice.py`: read `session_id`; mark info notices shown instead of acking them.
- `governance_core/hooks/edit-write-guard.py` and `hooks_manifest.json`: cover `MultiEdit|NotebookEdit` and read `notebook_path`.
- `governance_core/tools/notices.py`: `list --recent [--days N]`.
- `governance_core/tools/runtime_import_audit.py` (FAIL_OPEN_GC_IMPORTERS) and `governance_core/installer.py` (GITIGNORE_RUNTIME_PATTERNS).
- `governance_core/contracts/shared_state_ownership.md` 1.0.0 -> 1.1.0.
- `docs/core-manual.md` §15 and `governance_core/commands/proposal.md` (one sentence: body edits are journaled).
- Tests: `governance_core/tools/test_ownership_own_edits.py` and `governance_core/tools/test_ownership_delivery.py`.

## Design & Contract

### Interfaces, I/O & Realization

**A. Journal own Edit/Write (realized by two hooks + ownership.py).**
- `own-write-capture.py`, PreToolUse, matcher `Edit|Write|MultiEdit|NotebookEdit`.
  - INPUT: hook stdin `tool_use_id`, `tool_input.file_path` (or `notebook_path`).
  - The hook returns immediately when the target is outside shared_state or the project is single-agent.
  - Otherwise it calls `ownership.capture_before(project_root, tool_use_id, abs_path)`, which writes `.governance/pending_writes/<tool_use_id>.json` = `{"path": rel, "sha_before": sha|null, "ts"}`.
  - It never blocks (always exits 0). Pending files older than 24 h are removed on each call.
- `own-write-journal.py`, PostToolUse, same matcher.
  - INPUT: `tool_use_id`, `tool_name`, the same path.
  - It calls `ownership.journal_edit(project_root, tool_use_id, abs_path, tool_name)`. That reads and removes the pending file, computes `sha_after`, and calls `record_write(op=f"edit:{tool_name}", rel, sha_before, sha_after, via="edit")`.
  - No pending file means the Pre step failed. Then nothing is journaled, and the change later surfaces as actor unknown (conservative). An unchanged sha is not journaled either.
- If `tool_use_id` is absent from the hook input, the key falls back to `<session_id>-<sha1(rel)>`. Phase 2 verifies the field live.

**B. Chain check (ownership.py; used by scan and record_write).**
- `_chain(root, rel, from_sha, to_sha) -> (ok: bool, records: list)`.
  - It walks the journal records for `rel`, oldest first, current file plus rotated files, starting at `cur = from_sha`. A record with `sha_before == cur` advances `cur = sha_after`.
  - `ok` when `cur == to_sha`.
- **scan.** A changed path (`seen` -> `now`) is explained only when `_chain(seen, now)` is ok.
  - Explained changes: records by me are silent; records by others already carry a notice.
  - Unexplained: an alert "changed outside the governance libs; actor unknown". If later records exist, the detail adds "before <op> by <actor>".
- **record_write when `owner == actor`.** Before the manifest moves, the write checks the gap from `seen[rel]` (or from "absent") to `sha_before`.
  - If `_chain` is not ok, it writes the same alert first. This closes the masking gap for lib writes and Edits alike.
  - Then `seen[rel] = sha_after`.
- **record_write when `owner != actor`.** No manifest access (it is clone-local to the owner). The owner's next scan sees the gap through the chain check, because the new record's `sha_before` will not continue the owner's chain.

**C. Severity of a journaled write by a non-owner.**
- `record_write(..., via="lib"|"edit")`, default `"lib"`.
- info only when `actor == core and via == "lib"`. Everything else is an alert, so a core direct Edit of another agent's content is an alert attributed to core.

**D. Info notices stay until seen twice (foreign-change-notice.py + ownership.py).**
- The hook parses stdin JSON for `session_id` and `source`. A parse failure means no session id: it shows the notices and marks nothing.
- `ownership.mark_shown(root, agent, nid, session_id)` appends the session id to the notice's `shown` list if absent. When `len(shown) >= 2`, it acks with `acked_by: "shown-2"`.
- A resume or compact keeps the `session_id`, so the same session never counts twice. Alerts are unchanged: they need an explicit ack.

**E. Reviewable history (notices.py).**
- `notices.py list --recent [--days N] [--agent X | --all]` lists acked notices whose `acked_at` falls within the last N days (default 7), newest first. Each line shows id, severity, from, paths and acked_by.
- Read-only. `--all` is core-only, like `ack`.

**F. Alert delivery gate (notice-gate.py, UserPromptSubmit; see Open Question 1).**
- INPUT: stdin `session_id`. Multi-agent only.
- When the agent has un-acked alerts and this `session_id` is not yet in `.governance/notice_gate_seen.json`:
  - it records the session id (capped at the last 50);
  - it prints `{"decision": "block", "reason": "<notice summary + 'resend your message to continue'>"}`.
- Otherwise it exits 0. On any error it exits 0.
- At most one block per session. The SessionStart `additionalContext` still tells the agent.

**G. Tool coverage (edit-write-guard.py; fail-closed, stays self-contained).**
- The matcher becomes `Edit|Write|MultiEdit|NotebookEdit`.
- The target is `tool_input.file_path`, or else `tool_input.notebook_path`.
- The content scan also reads `MultiEdit.edits[].new_string` and `NotebookEdit.new_source`.

### Field Dictionary

| field | type | meaning | producer | consumer | constraints / allowed values |
|-------|------|---------|----------|----------|------------------------------|
| journal `via` | str | how the write was made | record_write | scan, notices | `lib` or `edit`; absent = `lib` (1.0.0 lines). contracts/shared_state_ownership.md §4 |
| journal `op` | str | operation | libs / own-write-journal | scan detail | `edit:<ToolName>` for hook-journaled writes. §4 |
| journal `sha_before` | str or null | sha before the write | libs / capture hook | `_chain` | must be the real pre-write sha (now load-bearing). §4 |
| notice `shown` | list[str] | session ids that displayed an info notice | foreign-change-notice | mark_shown | absent on alerts; ack at 2 distinct ids. §5 |
| notice `acked_by` | str | who acked | ack_notice | list --recent | `<agent>`, `owner-via-<agent>` (unchanged), `shown-2` (new; replaces `shown`). §5 |
| `.governance/pending_writes/<key>.json` | file | Pre-captured `{path, sha_before, ts}` | own-write-capture | own-write-journal | clone-local, gitignored, removed on use or after 24 h. §4 |
| `.governance/notice_gate_seen.json` | file | session ids already gated | notice-gate | notice-gate | clone-local, gitignored, last 50 ids. §5 |
| hook stdin `tool_use_id`, `session_id`, `source` | str | Claude Code hook input | Claude Code | the hooks above | N/A for contracts/ (external, Claude Code hook schema) |

### Flow

```
Edit/Write by agent X on shared_state path P
  PreToolUse: edit-write-guard (allow/deny) || own-write-capture -> pending_writes/<id> {P, sha_before}
  tool runs
  PostToolUse: own-write-journal -> record_write(op=edit:Tool, P, before, after, via=edit)
      owner(P)==X : gap check seen->before (alert if unexplained) -> journal line -> manifest[P]=after
      owner(P)!=X : journal line + notice to owner (alert; info only for core via lib)
SessionStart of owner A
  foreign-change-notice -> scan: for each changed P, _chain(seen, now) -> silent | notified | alert(unknown)
      -> systemMessage + additionalContext -> mark_shown(info, session_id) -> ack at 2 sessions
UserPromptSubmit of owner A (first prompt of a session with un-acked alerts)
  notice-gate -> block + reason (shown to the human) -> owner resends -> passes
```

## Non-Goals

- **Journaling shell writes** (Bash `sed -i`, `cp` ...) into one's own partition. They stay unjournaled and surface as alerts. Revisit if owners hit it.
- **Reading another clone's manifest.** The owner's own scan detects gaps.
- **Changes to the branch scope audit** (P-0135 §1).
- **sync_infra clone resolution and hook wiring.** That is a separate proposal, queued after this one.
- **Guaranteeing that a human reads a message.** That is not achievable. F maximizes the odds through the one documented channel.

## Open Questions

1. **Keep the alert gate (F)?** The evidence is mixed: our owner saw a SessionStart message after compact/resume, while deva-vani's owner missed one on resume. The cost is one resend per session that has un-acked alerts, and an unattended `claude -p` run stops at that point.
   - Leaning: keep it. After A-C, alerts should be rare and real.
   - Before Phase 3, ask deva-vani for the transcript entry of the missed 2026-11-06 message. If it shows a concrete display bug we can fix, reconsider.
2. **Core direct Edit of another agent's content: alert or info?** Leaning: alert (C). Lib writes by core stay info.
3. **Info ack threshold.** Leaning: 2 distinct sessions. The alternative is "never auto-ack; owner acks". That is noisier for routine core coordination writes.
4. **Unattended runs blocked by the gate.** Leaning: accept it. An alert is exactly when an unattended run should stop.
5. **Release.** Leaning: one release, 0.51.1, together with the already committed rotate_state warning (6a6ae5b). Release needs owner confirmation (core-A3). P-0135 completes after deva-vani's rerun on 0.51.1.

## Alternatives & Rationale

- **Own-edit attribution.**
  - (a) Hooks journal Edit/Write (chosen). General: it covers proposals, todos and any consumer partition, and attributes core's direct Edits too.
  - (b) A `proposal_lib edit-body` entry point. It covers proposals only, changes the agents' workflow, and still leaves todo/partition Edits as false alerts.
  - (c) Treat any unjournaled change to an agent's own partition as its own. That would hide real raw writes, which is exactly the masking we must close. Rejected.
- **Masking fix.** A per-path sha chain, checked both in scan and before an own write moves the manifest (chosen), versus a Pre-hook check only. Pre-only misses lib writes and core writes. The chain uses data already in the journal.
- **Info delivery.** "Shown in 2 sessions" (chosen) versus "until explicit ack" (noisier) versus "shown once" (status quo, failed in practice).
- **Alert delivery.** UserPromptSubmit block (documented to reach the human) versus SessionStart `systemMessage` only (display undocumented; one miss observed) versus a session title (`sessionTitle`; display also undocumented, may be overwritten).

## Guardrails

- **edit-write-guard** stays fail-closed and self-contained (no `governance_core` import). It changes only the matcher and the input fields.
- **New hooks** import `governance_core` lazily, fail open, and are registered in `runtime_import_audit.FAIL_OPEN_GC_IMPORTERS`.
- **constitutional-review:** no `.get(k, default)` in package code; ASCII-only output.
- **scope-guard, command-guard, boundary-guard:** unchanged. The new clone-local files go into the managed `.gitignore` block.
- **Single-agent projects** (the hub included): every new path is a no-op. Behavior is proven with multi-agent fixtures, and live at deva-vani.

## Phases

### Phase 1: Contract 1.1.0

- Deliverables:
  - `contracts/shared_state_ownership.md` 1.1.0.
    - §4: the `via` field, `op` = `edit:<Tool>`, `sha_before` made load-bearing, the chain rule, pending files.
    - §5: severity by `via`, `shown` and `shown-2`, the alert gate, `list --recent`.
    - Changelog.
- Validation: the contract tests and the audit pass.
- Exit criteria: committed; /wrap-up.

### Phase 2: Journal own edits and close the masking gap (A, B, C, G)

- Deliverables:
  - ownership.py: `_chain`, the record_write gap check and `via`, `capture_before`, `journal_edit`.
  - The capture and journal hooks, plus the manifest and audit registration.
  - edit-write-guard coverage.
  - Tests in `test_ownership_own_edits.py`. Calibration: each new test fails on 0.51.0.
- Validation:
  - Unit tests cover these cases:
    - own Edit -> no notice;
    - raw write then own Edit -> alert;
    - raw write then own lib write -> alert;
    - core Edit -> alert attributed to core;
    - core lib write -> info;
    - a chain through a rotated journal;
    - a missing pending file -> alert later.
  - Full suite; doctor; a live hub check that `tool_use_id` arrives in Pre and Post input (logged once, then the log is removed).
- Exit criteria: committed; /wrap-up.

### Phase 3: Delivery (D, E, F)

- Deliverables:
  - foreign-change-notice reads `session_id` and marks info notices shown.
  - `mark_shown`; `notices.py list --recent`; `notice-gate.py` (unless OQ1 drops it).
  - Tests in `test_ownership_delivery.py`, calibrated against 0.51.0.
- Validation: unit tests for these cases:
  - info shown in 1 session -> still un-acked;
  - 2 sessions -> `shown-2`;
  - a resume with the same id -> no double count;
  - the gate blocks once per session and passes after;
  - no alerts -> no block;
  - an error -> pass.
  - Then the full suite.
- Exit criteria: committed; /wrap-up.

### Phase 4: Release and field check

- Deliverables:
  - With owner confirmation: release 0.51.1 (wheel content check: the new hooks are present; `maintainer/` is absent).
  - Tell deva-vani, and include `sha_before` guidance for consumer libs.
- Validation (deva-vani, with their owner), in this order:
  1. a core lib write to a content todo -> info shown in two sessions, then acked;
  2. an own Edit of an own proposal -> no notice;
  3. a raw write by a test probe, then an own Edit -> alert;
  4. the owner sees the gate block once.
- Exit criteria: field results reported; P-0135 and P-0136 completed; archived after the owner's go-ahead.

## Approval Criteria

> Each item pairs a plain-language acceptance with ONE discriminating check token
> (`cmd: <exit 0 = pass>` / `agent-rubric: <ref>` / `human-verify: <sentence>`; see
> contracts/proposal_gate_schema.md). An item with no check token is prose, not an
> acceptance signal.

- [ ] Every Field Dictionary entry names its governing `contracts/` file (or is N/A) — human-verify: each field row cites contracts/shared_state_ownership.md or says N/A with a reason
- [ ] Every user-facing capability / mutation has a named realizer — human-verify: A-G each name the hook, tool or function that performs them
- [ ] All Open Questions are resolved or explicitly deferred — human-verify: the owner has ruled on OQ1-OQ5
- [ ] An owner's own Edit of its own partition raises no notice, and a raw write followed by an own Edit or own lib write still raises an alert — cmd: python -m pytest tools/test_ownership_own_edits.py -q
- [ ] Info notices survive one session and ack at the second; the gate blocks once per session — cmd: python -m pytest tools/test_ownership_delivery.py -q
- [ ] No regressions — cmd: python -m pytest tools/ maintainer/ -q
- [ ] Installed layer healthy — cmd: governance-core doctor
- [ ] Field check at deva-vani passes in the Phase 4 order, and the owner saw the gate block — human-verify: deva-vani's report lists results 1-4 and their owner confirms seeing the block

## Validation Plan

- Each phase: new tests calibrated against the 0.51.0 code (they must fail there), the full suite (`tools/` + `maintainer/`), the script-style command-guard suite, `governance-core upgrade --project-root .` and doctor.
- Phase 2 live check: `tool_use_id` arrives in hook input on this hub.
- Phase 4: wheel content check before release; deva-vani's field check.

## Rollback / Recovery

- **Hooks:** remove the three new entries from `hooks_manifest.json` and upgrade. Journals stay valid (`via` is optional; old readers ignore it).
- **Info ack:** revert foreign-change-notice. Notices that already have `shown` are still valid 1.0.0 notices with an extra field.
- **edit-write-guard matcher:** revert to `Edit|Write`.
- **Contract:** revert to 1.0.0. No data migration either way.

## Risks

- **A consumer lib passes a wrong `sha_before`, so the chain check raises false alerts.**
  - Mitigation: the alert detail names the op and actor whose `sha_before` broke the chain; the release note gives explicit guidance.
  - deva-vani's todo_lib is checked during the field check.
- **Hook overhead on every Edit/Write.** Two short Python hooks that return immediately outside shared_state. Measure in Phase 2.
- **The gate annoys the owner.** Alerts should be rare after A-C. OQ1 lets the owner drop F.
- **`tool_use_id` is missing.** There is a fallback key. It is verified live in Phase 2.
- **Stale pending files.** They are cleaned after 24 h and never read across tool calls with a different key.

## As-built notes

**Phase 2 (2026-11-12)**
- **`tool_use_id`.**
  - The hooks docs do not list it. The Claude Code changelog has "Added `tool_use_id` field to `PreToolUseHookInput` and `PostToolUseHookInput` types".
  - The `<session_id>-<sha1(path)>` fallback is implemented and tested.
  - Common fields documented for all events: `session_id`, `prompt_id`, `transcript_path`, `cwd`, `permission_mode`, `hook_event_name`.
- **Chain walk.**
  - It is greedy over the full journal (rotated files included), from the last-seen sha.
  - Known residual: a raw write that restores the exact bytes of a version reachable by an earlier journaled run from the same start sha can count as explained. Reaching that state needs an earlier unexplained change, which was alerted at the time.
  - Not addressed here. Closing it would need a journal position in the manifest.
- **Gap alert on an own write.** The detail names the current write ("before <op> by <actor>"), not an older non-continuing line.
- **Calibration against 0.51.0.**
  - 13 of the 14 new tests fail there.
  - `test_chain_reads_rotated_journal` passes on both by design (regression guard for the new walk).
- **Hook cost** on this hub (a single-agent no-op path):
  - capture about 217 ms. It runs alongside edit-write-guard.
  - journal about 113 ms, after a fast path that skips the package import when no capture is waiting.
- **Tests.** The full suite passes: tools + maintainer, 532. command-guard 42/42. doctor OK, with 23 hooks registered.

**Phase 3 (2026-11-12)**
- **Session id.** `foreign-change-notice.py` now parses `session_id` from its input.
  - Info notices get `shown`; `mark_shown` acks one at two distinct ids (`shown-2`), and refuses an alert.
  - No session id means the notices are shown and nothing is marked.
- **`notices.py list --recent [--days N]`** is read-only. Its `--all` is open to every agent, the same as the existing `list --all`, and is not core-only as design E said. Reading notices exposes nothing beyond what every clone's count line already shows.
- **`notice-gate.py`** checks config for multi-agent before it imports the package (about 113 ms on this single-agent hub). It blocks with `{"decision": "block", "reason"}`.
  - Neither the docs nor the changelog fetched here confirm that the reason is shown to the user. The Phase 4 field check step 4 verifies it with deva-vani's owner.
- **Existing test updated.** `test_shared_state_notice.test_hook_reaches_owner_and_agent` no longer expects an info notice to be acked at the first show.
- **Calibration against the Phase 2 code.**
  - 8 of the 9 new tests fail there.
  - `test_gate_passes_without_alerts_or_session` passes on both (a pass-through guard).
- **Tests.** The full suite passes: tools + maintainer, 541. command-guard 42/42. doctor OK, with 24 hooks registered.

**Phase 4 field finding (2026-11-12): the gate is withdrawn in 0.51.2**
- **What happened at deva-vani on 0.51.1.**
  - experience had an un-acked alert, and the first "prompt" of its session was core's cross-session message ("done, you can resume").
  - notice-gate blocked it. A blocked prompt is erased, so the experience agent never received the message. deva-vani's core resent it to experience, content and platform.
- **What the screen showed.** Claude Code does display the reason text (in yellow, "UserPromptSubmit operation blocked by hook:"). It then echoes the whole "Original prompt", which for a peer message filled a large part of the screen.
  - Our owner: "感觉有点乱，占了小半屏幕，影响了整体阅读 ... 也许我们该撤回这个并做一些优化再重新上线".
- **Withdrawn in 0.51.2.**
  - `hooks/notice-gate.py`, its manifest entry, its FAIL_OPEN_GC_IMPORTERS entry, `ownership.alert_gate` and the gate tests are gone.
  - Contract 1.1.1. The `notice_gate_seen.json` ignore pattern stays.
  - Upgrade prunes the installed hook (verified on the hub).
- **OQ1 is reversed by the owner.** A redesign is to be decided:
  - gate only human-typed prompts;
  - a session-title indicator;
  - alerts as owner-desk items.
- **Unaffected.** The other 0.51.1 changes (own-edit journaling, chain explanation, info ack after 2 sessions, `list --recent`, tool coverage) stay.
- **deva-vani findings.**
  - experience's 8fc9aa and content's a404d1 are both pre-0.51.1 own-Edit false positives. Their owner decides on acking them.
  - Business clones receive upgraded gc-managed files through a master merge, because their pre-commit scope gate blocks a direct commit. This is worth a note in `/upgrade` for multi-clone consumers.

**Phase 5 (scope amendment, 2026-11-12): session-title indicator**
- **Owner's decision.** After releasing 0.51.2, the owner said: "按卡片发布，然后做 (b)". (b) means a non-blocking indicator: show un-acked alerts in the session title.
- **Mechanism.** Documented in the Claude Code changelog:
  - "`SessionStart` hooks can now set the session title via `hookSpecificOutput.sessionTitle` on startup and resume";
  - "Added `hookSpecificOutput.sessionTitle` to `UserPromptSubmit` hooks";
  - the title is shown as a chip on the prompt border.
- **Design.**
  - While this agent has N un-acked alerts, the title is `[ALERT N] <agent>`. When the count drops to 0, the title becomes `<agent>`.
  - A title is set only when the count differs from what this session's title last showed, so a session that never had alerts keeps its own title, and an owner's `/rename` survives until the count changes.
  - Per-session counts live in the clone-local, gitignored `.governance/notice_title.json` (last 50 sessions).
  - SessionStart: `foreign-change-notice.py`. Prompts: a new `notice-title.py` (UserPromptSubmit). It never blocks and never adds context. It fails open.
- **Field check.** At deva-vani, experience (8fc9aa) and content (a404d1) have un-acked alerts. After upgrading, their session titles should show `[ALERT 1] <agent>`, and acking should clear it.

**Phase 5 field finding (2026-11-13): the title indicator is withdrawn in 0.52.0**
- deva-vani applied 0.51.3 to all four clones.
- `ListAgents` then showed the sessions as "[ALERT 5] platform" and "[ALERT 1] experience". The session title is also the cross-session address: platform's former name "agent-platform-f2" stopped resolving ("No agent named 'agent-platform-f2' is reachable").
  - Every change in the alert count would rename the session again, and the name contains spaces and brackets.
  - Putting the agent name first would still change the address.
- **Withdrawn.** `hooks/notice-title.py`, its manifest entry and FAIL_OPEN entry, `ownership.title_update` / `alert_title`, the title code in `foreign-change-notice.py`, and the 7 title tests are gone. A guard test asserts that no notice hook runs on UserPromptSubmit and that SessionStart never sets `sessionTitle`.
  - Contract 1.2.1. The `notice_title.json` ignore pattern stays. Upgrade prunes the hook (verified on the hub).
- **Already-set titles persist** on those sessions, because a custom title survives resume. deva-vani was told to re-resolve names with `ListAgents`. Their owner can `/rename` the sessions or start new ones.
- **Lesson.** Two attempts to force the owner's attention through Claude Code's own channels each broke a channel the agents depend on: prompts carry peer messages, and the session title is the peer address. Future delivery must use a surface no agent depends on.
  - Candidates: an opt-in status-line segment, or alerts as owner-desk items.
- **Unaffected.** The rest of P-0136: own-edit journaling, chain explanation, info ack after 2 sessions, `list --recent`, tool coverage.

**Field finding (2026-11-16): the shell-write non-goal was hit**
- deva-vani on 0.52.0: platform 6 alerts and experience 1, all un-acked. Six predate 0.51.1 and are own-Edit false positives that P-0136 fixed.
- The new one, `20261113T025132Z-2ffc16` (2026-11-13T02:51:32Z), is on `todos/platform/active/t-0005-draft_platform_contracts.md`: "changed outside the governance libs before edit:Edit by platform; actor unknown".
  - The journal shows platform's edit:Edit at 02:46:29Z leaving sha 46e542a0. Its next edit:Edit at 02:51:32Z found sha_before 44f8bf82, with no journal row in between.
  - Platform's transcript has one Bash call in that window, at 02:46:49Z. It runs `sed -i` on that file inside its own partition.
- Verdict: a false positive from the non-goal "journaling shell writes into one's own partition". scope-guard's `_write_targets` already parses that `sed -i`; it lets own-partition targets through without journaling them.
- To be decided by the owner: a follow-up proposal. Until then, deva-vani was told to have agents use Edit/Write on their own shared_state files. (The follow-up became P-0138.)

**Field check started (2026-11-17)**
- deva-vani's owner agreed to steps 1-3 in their core session. Step 4 was dropped: it tested the gate withdrawn in 0.51.2.
- Two precisions were sent with the go-ahead:
  - Step 1 needs a new content session (not a resume) for the second showing.
  - Step 3 needs content's Edit in an already-running session, before any new SessionStart.
- Step 3's probe was changed from a shell append to a Python write. Once 0.52.1 (P-0138) journals parsed shell writes, a shell append becomes an attributed write and would no longer test the unexplained-change path.
- They stay on 0.52.0 until the check is done.
- **Step 3 passed (2026-11-17).**
  - Core appended `<!-- p0136 probe 2026-11-17 -->` with Python to `todos/content/active/t-0007-content_needs_for_platform_contracts.md`. Content then removed the line with Edit, in its already-running session.
  - Alert `20261117T023542Z-9c47aa`: severity alert, from unknown, detail "changed outside the governance libs before edit:Edit by content; actor unknown". This is as expected.
  - The owner acked it, together with experience 8fc9aa, in the core session ("两条 alert 确认 ack").
- **Step 1 under way.** Core's lib write `todo_lib set --id T-0003 --tags p0136-field-check` raised info `20261117T023440Z-dea220` ("write by core"). Waiting for two new content sessions, then `list --recent` should show acked_by shown-2.
- **Step 2 under way.** Content Edited P-0047's body in its running session, and no notice followed. The next SessionStarts confirm it.
- **Alert backlog.** All 7 earlier false positives are acked on the owner's word: platform's 6 on 2026-11-16 in the platform session, experience 8fc9aa on 2026-11-17 in the core session. platform and experience now have no un-acked notices.

**Field check passed (2026-11-18), on 0.52.0**
- Reported by deva-vani's core. Checked here against their files (read-only).
- **Step 1 passed.**
  - Info notices `20261117T023440Z-dea220` (T-0003, "write by core") and `20261117T022745Z-b593e0` (P-0038 approve) each list two distinct session ids in `shown`. Both were acked as `shown-2` at 2026-11-18T01:59:56Z.
  - Two resumes before the second new session showed the notices again but added no id. A resume does not count as a second session.
- **Step 2 passed.** Content's own Edits of P-0047 are journaled (`via edit`), and the chain continues through its lib ops. Three later content SessionStarts listed only the two core notices.
- **Step 3 passed** (2026-11-17, above).
- **Step 4 is N/A.** It tested the gate withdrawn in 0.51.2.
- No agent at deva-vani has an un-acked notice.
- Implementing commits: P-0135 last at 152f8a1; P-0136 last at e84d887 (title indicator withdrawn, 0.52.0).
- Next: deva-vani upgrades to 0.53.0 and runs the P-0138 replay. P-0138's exit criterion completes and archives P-0135, P-0136 and P-0138 together, after the owner's go-ahead.

## State Log

- 2026-11-12: draft created by core agent (P-0136)
- 2026-11-12: draft → pending (submit for review) by core
- 2026-11-12: pending → approved (owner: 批准P-0136 (decision-card defaults: OQ1 keep the alert gate; OQ2 core direct Edit = alert; OQ3 info acks after 2 sessions; OQ4 unattended runs stop on alerts; OQ5 ship as 0.51.1 with 6a6ae5b)) by core
- 2026-11-12: approved → in-progress (start Phase 1 (contract 1.1.0)) by core
- 2026-11-20: in-progress → implemented (phases fe8bcd3..e84d887, released 0.51.1-0.52.0; field check passed 2026-11-18; owner: 按默认 (archive)) by core
