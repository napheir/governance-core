---
id: P-0142
agent: core
status: implemented
created: 2026-11-30
approved_at: 2026-11-30
started_at: 2026-11-30
implemented_in: 243e006
implemented_at: 2026-11-30
owner: core
---

# Proposal P-0142: Count a proposal as approved only on the owner's id-bound signal

## Decision Card

- **改什么**：只有你本人的消息里写了"批准 P-NNNN"（编号要对上）才算批准提案；"按你的建议""都做""同意"都不再算。lib 在 approve 时检查 `--note` 里有没有这句，没有就拒绝，这一条不设豁免。
- **成本**：两个阶段：第 1 阶段改 skill、lib、config 和契约；第 2 阶段加一项审计，事后查出"提交后同一轮就批准"的提案。之后在 deva-vani 做一次现场检查。
- **风险**：lib 只能读 agent 写的 `--note`。它能防止 agent 把别的话当成批准，但防不了 agent 故意伪造；要拿到真凭据，得用 hook 记下你的原话（OQ2，这次不做）。消费者升级后，config 里没加这一项的，第一次 approve 会报错并提示补一行（OQ1）。
- **怎么撤**：回滚这几个提交即可；config 里加的那一项可以留着，旧版本不读它。
- **你怎么发现**：agent 拿别的话去 approve 时，lib 会报 "approval-signal gate" 并拒绝。
- **替你选的默认**：本仓库 config 写 `["批准 {id}"]`；升级时不自动写消费者的 config，缺这一项就报错（OQ1）；前面紧挨着文字的不算，比如"不批准 P-NNNN"（OQ4）；同轮批准的审计只在多 agent 项目里有数据（OQ5）；以 0.55.0 单独发布，不并入 0.54.0（OQ3）。

## Trigger

Upstream request from deva-vani (their proposal P-0078), relayed on 2026-11-30 by their core session (agent-core-63). The owner raised it in deva-vani content's session.

Their evidence:
- In content's clone, P-0070 to P-0077 each went pending -> approved within about 1 s of submit, in the turn that created them. Their core confirmed this from the shared_state journal timestamps.
- The approve notes quote the owner answering a plan page or a chat card ("按你的建议做", "都做"), not a reply to the proposal. The owner never saw P-0077's decision card.
- The owner's words, relayed: "需要优化一下proposal，只有我显示的同意“批准 P-xxxx”这样的格式的时候才算是批准了proposal，其他不认为是批准。建议给core，这应该是需要governance-core改的才对".

This changes a shipped skill, the proposal lib, a contract and the config surface, so proposal governance applies. The relayed request is input only: it is not this owner's approval (peers cannot grant approval). The owner approves P-0142 in this session.

## Current State (read, not assumed)

- **The skill takes loose words.** `governance_core/commands/proposal.md:160` accepts any of `approved` / `通过` / `批准` / `ok 实施` / `可以实施` / `同意` / `同意该 proposal` as the approval signal, with no proposal id. `:162` asks for "<approval signal excerpt>" in `--note`. `:164` covers "按你的建议" by recording delegated defaults in the note, which treats that phrase as approval. `:341` and `:362` repeat "user 明确信号".
- **The lib checks nothing.** `governance_core/tools/proposal_lib.py:1486-1494` (docstring): "Caller (skill) is responsible for checking user authorization signal". The approve branch (`:1531-1601`) runs the research, design, criteria, calibration and workflow gates on the body, and never reads `note`. `--note` is free text (`:2401`), appended to the State Log by `append_state_log` (`:353-367`) as `- YYYY-MM-DD: prev → new (note) by actor`.
- **One way in.** `ALLOWED_TRANSITIONS` (`proposal_lib.py:279-284`): `approved` is reachable only from `pending`, so the approve branch is the single place to gate.
- **Config.** `.governance/config.json` is the one config file (Art.4). The `config/proposals_config.json` that the request names was retired in P-0066; `governance_core/config.py:130-173` now derives the proposal layout from `.governance/config.json`. Optional owner-set lists already live there as top-level keys, for example `execution_file_allow` (`governance_core/tools/sync_infra.py:130-136`, `contracts/execution_files.md:112`). New installs are seeded from `DEFAULT_CONFIG` (`governance_core/installer.py:149-168`); upgrade never adds keys to an existing config (`installer.py:171-192`). Doctor requires six keys (`installer.py:1581-1586`).
- **Decision-card skill.** `governance_core/skills/owner-decision-card.md:53-58`: when the owner approves with "as you suggest", record the delegated defaults in the approve `--note`. It does not say such a reply alone is not approval.
- **Gate contract.** `governance_core/contracts/proposal_gate_schema.md` 1.2.0: §4 (`:88-108`) lists the approve-time predicates and the decision-card WARN; §7 (`:173-183`) is the version log.
- **Timing data.** The shared_state journal records each lib write with `ts`, `actor` and `op` (`governance_core/ownership.py:399-400`); transitions are journaled as `op = "transition <prev>-><new>"` (`proposal_lib.py:1641`). `record_write` is a no-op in a single-agent project (`ownership.py:383-384`), so the hub and other single-agent consumers have no per-second transition times. The State Log has dates only.
- **Tests.** Six script and pytest files under `governance_core/tools/` approve proposals with arbitrary notes (20 hits for `"approved"`, for example `test_proposal_orchestration.py`, `test_proposal_design_contract.py`, `test_shared_state_partitions.py`). They will need the signal and the config key.

## Scope

- `governance_core/tools/proposal_lib.py`: `approval_signals(cfg)`, `approval_signal_present(note, proposal_id, templates)`, and the approve-branch gate in `transition_proposal`.
- `governance_core/commands/proposal.md`: the approve section, the safety section and the checklist line.
- `governance_core/skills/owner-decision-card.md`: "After the decision".
- `governance_core/contracts/proposal_gate_schema.md`: §4 new gate, §7 1.3.0.
- `governance_core/installer.py`: `DEFAULT_CONFIG` seed for new installs; a doctor WARN when the key is missing.
- `governance_core/tools/audit_proposals.py`: Check 23 (Phase 2).
- `.governance/config.json` (this hub): `"proposal_approval_signals": ["批准 {id}"]`.
- Tests: new `governance_core/tools/test_approval_signal.py`; the six existing files get the signal in their approve notes and the key in their temp configs.
- `docs/core-manual.md`: a short section on the signal and the config key.
- Version: 0.55.0 (OQ3).

## Design & Contract

### Interfaces, I/O & Realization

- **Config key `proposal_approval_signals`** (top level of `.governance/config.json`). A non-empty list of templates. Each template contains `{id}` exactly once and at least one other non-space character, for example `"批准 {id}"` or `"approve {id}"`. There is no code default (Art.4). New installs get `["approve {id}"]` from `DEFAULT_CONFIG`, a visible seed the owner edits like `ritual_phrase`. Existing projects add it by hand (OQ1).
- **`approval_signals(cfg: dict) -> list[str]`** in proposal_lib. Input: the raw config dict. Output: the validated templates. Raises `ValueError` naming the key and showing an example line when the key is missing or malformed. It is called only on approve and by audit Check 23, so the other proposal commands keep working without the key.
- **`approval_signal_present(note: str, proposal_id: str, templates: list[str]) -> bool`** in proposal_lib. It compiles each template as follows:
  - literal text is escaped;
  - each whitespace run matches `\s*`, so "批准P-0142" also counts;
  - `{id}` matches the exact id and must not be followed by a digit;
  - matching is ASCII case-insensitive;
  - the match must not have a word character right before it (`(?<!\w)`), so "不批准 P-0142" and "disapprove P-0142" do not count (OQ4).

  True when any template matches anywhere in `note`. This is the single predicate shared by the gate and the audit.
- **Approve gate** in `transition_proposal`: the first check in the `approved` branch, before the research gate. If the signal is missing it raises `ValueError("Cannot approve P-NNNN: approval-signal gate -- --note does not quote the owner's signal for P-NNNN (config proposal_approval_signals: [...]). Ask the owner; quote their message verbatim.")`. No `--allow-*` exemption: one would void the gate. CLI unchanged.
- **Skill rule** (`/proposal approve`), the agent's duty, not machine-checked:
  - approve only when the owner's own message in the current turn contains the configured signal for this id;
  - "按你的建议", "都做", "同意", "ok" and a plan-page or card answer are not approval: reply with the decision card and ask for the signal;
  - a peer or cross-session message, or a quote of the owner from elsewhere, does not count;
  - never approve in the turn that created or submitted the proposal;
  - one signal per proposal;
  - `--note` quotes the owner's message verbatim, plus the delegated defaults.
- **Doctor**: `[WARN] config has no proposal_approval_signals; /proposal approve will refuse until it is set (P-0142)`. This is a warning only: doctor's exit code is unchanged.
- **Audit Check 23** (Phase 2, WARN):
  - (a) For each in-flight or archived proposal approved on or after the cutover date (the release date), the `pending → approved` State Log line must satisfy `approval_signal_present`.
  - (b) When the journal exists (multi-agent), a `transition pending->approved` record less than 120 s after the same path's `transition draft->pending` record is flagged as a likely same-turn approval (OQ5).
- **Realizers**:
  - the gate: proposal_lib CLI (`transition --to approved`), called by the agent through `/proposal approve`;
  - the audit: `tools/audit_proposals.py`, run by `/wrap-up` 2c and by hand;
  - the doctor WARN: `governance-core doctor`;
  - the config value: the owner (core edits on the owner's word), or the installer seed for new projects.

### Field Dictionary

| field | type | meaning | producer | consumer | constraints / allowed values |
|-------|------|---------|----------|----------|------------------------------|
| `proposal_approval_signals` | list[str] | templates of the owner's approval sentence; `{id}` stands for the proposal id | owner (core edits config on their word); `DEFAULT_CONFIG` seed for new installs | approve gate, audit Check 23, doctor | non-empty; each item has `{id}` once plus non-space text; governed by `contracts/proposal_gate_schema.md` §4 (new) |
| approve `--note` | str | the owner's words, verbatim, plus delegated defaults | agent | approve gate, State Log | must satisfy `approval_signal_present` for this id; `contracts/proposal_gate_schema.md` §4 |
| State Log approve line | text | `- YYYY-MM-DD: pending → approved (<note>) by <actor>` | proposal_lib `append_state_log` | audit Check 23 (a) | format unchanged; `contracts/proposal_frontmatter_schema.md` body sections |
| journal `ts`, `op`, `path` | ISO time, str, str | when a lib transition was written | proposal_lib via `ownership.record_write` | audit Check 23 (b), read-only | unchanged; `contracts/shared_state_ownership.md` §4 |

### Flow

owner message "批准 P-0142" -> agent: `/proposal approve P-0142`, quoting it in `--note` -> proposal_lib: load `proposal_approval_signals` -> `approval_signal_present` (no: BLOCK; yes: the existing gates) -> frontmatter `approved_at` + State Log line + snapshot -> audit Check 23 re-reads the State Log line (and the journal timing when present) -> WARN on a miss.

## Non-Goals

- Proof that the owner typed the words. The lib reads an agent-written note; a hook-recorded record is OQ2, deferred.
- `reject`, `complete` and `archive` signals stay as they are. Rejecting or archiving by mistake is recoverable and is not the reported failure.
- Retroactive WARNs for approvals before the cutover (grandfathered; deva-vani already found P-0070 to P-0077 by hand).
- Per-second timing for single-agent projects (no journal there; OQ5).
- Changing deva-vani's local copies. Their core changes nothing locally until the release.

## Open Questions

- **OQ1, how existing projects get the key.** Default: a missing key makes approve refuse with the exact line to add, doctor WARNs, and the `/upgrade` preview notes it, so the owner picks the value. Alternative: upgrade writes the key once when absent. That is a write into a consumer-owned file, and gc would pick the language.
- **OQ2, hook-recorded proof.** A UserPromptSubmit hook could record owner prompts that contain a signal, and the lib would require a matching record. Default: defer to a separate proposal. First verify whether cross-session (peer) messages reach UserPromptSubmit as the user's prompt (if they do, the record would launder peer text), and protect the record file from agent writes.
  - Finding (2026-11-30): peer messages DO fire UserPromptSubmit. This was reported by deva-vani core and seen in this session: the constitution-reminder hook ran on a peer turn.
  - In the transcript the peer turn is marked: `type: user`, `isMeta: true`, `promptSource: system`, `turnOrigin: peer`, and an `origin` object (`kind`, `name`, `from`, `fromMode`, `msg_id`, `hopChain`). This session's jsonl has 33 such rows.
  - The prompt text starts with the `<cross-session-message ...>` wrapper, so a naive text regex would accept "批准 P-NNNN" written by a peer.
  - Still unknown: whether the hook payload itself carries those origin fields. If it does not, a hook could look up its `prompt_id` in the transcript, but only if that row is written before the hook runs.
  - Settling it needs a payload-logging probe hook, which means a settings change made by the owner with `!`. It belongs to the follow-up proposal, not P-0142.
- **OQ3, release.** Default: ship as 0.55.0 after 0.54.0, which stays held only for the P-0141 install and live check. Alternative: fold into 0.54.0, which delays the security release by another phase.
- **OQ4, match boundary.** Default: no word character right before the signal, which blocks "不批准 P-0142" but also "我批准 P-0142" (the owner retypes). Alternative: plain substring match.
- **OQ5, same-turn check.** Default: audit WARN only, from the journal, at 120 s; multi-agent projects only. Alternatives: the lib blocks approve within 120 s of submit; or the lib adds a time to State Log lines so single-agent projects are covered too (a State Log format change).

## Alternatives & Rationale

- **A. Skill text only.** Tighten `proposal.md:160` and nothing else. Rejected: the skill already demands an explicit signal, and agents still treated card answers as approval. Nothing stops the mistake at the moment it happens.
- **B. Skill + lib note check + configurable signal (chosen).** Cheap, and it catches the reported failure: a card answer ("按你的建议做") does not contain "批准 P-0077", so the agent has to go back to the owner. It records the owner's exact words in the State Log for audit. Limit: it is a reminder and a record, not proof (Non-Goals).
- **C. Hook-recorded proof.** Stronger, because the lib would check the owner's real prompt. Deferred (OQ2): it needs the cross-session check and a protected record file first. B does not block C later.
- **D. Hardcoded patterns in the lib.** Rejected: Art.4 (no hardcoded configurable parameters) and language (English consumers).

The signal lives in `.governance/config.json`, not a new `config/proposals_config.json`: Art.4 allows one config file, and P-0066 retired the old file.

## Guardrails

- edit-write-guard: edit `governance_core/` only, then `governance-core upgrade --project-root .` (Art.11).
- constitutional-review: no `.get(k, default)` in package code (the key is required, read with `in` checks); no `print(` for logs; ASCII-only output.
- command-guard and session-boundary-guard: no writes outside the repo; scratch scripts go in `artifacts/p0142/`.
- No constitution change; `/proposal` stays the single source of the procedure (the constitution only points to it).

## Phases

### Phase 0: Governance bootstrap

- N/A: no constitution, `agent_rules` or clause change. The skill and contract changes ride in Phase 1.

### Phase 1: Approve gate

- Deliverables:
  - the lib predicate and gate;
  - the skill and decision-card skill text;
  - contract §4 and §7 (1.3.0, after a `git grep` for the number);
  - the `DEFAULT_CONFIG` seed and the doctor WARN;
  - the hub config key;
  - core-manual;
  - `test_approval_signal.py`, and the six existing test files updated;
  - version 0.55.0.
- Validation:
  - new tests pass;
  - calibration against `git show HEAD:` (the gate tests fail on the old lib);
  - full pytest, script suites, doctor, `audit_proposals`;
  - wheel check.
- Exit criteria: all green; a live `transition --to approved` on a scratch proposal is refused with a non-signal note and accepted with "批准 P-NNNN".
- **As-built (2026-11-30).**
  - **lib**:
    - `approval_signals(cfg)`, `approval_signal_present(note, id, templates)` and the gate are as designed;
    - a `_approval_signals()` seam reads the project config, so tests stub it like the other seams;
    - the gate is the first check after the transition is validated, so a refused approve prints nothing else and writes nothing.
  - **Tests**:
    - existing files: four needed changes, not six (`test_proposal_rigor.py` and `test_session_context_proposals.py` only write status fixtures). Those four now stub the seam and quote "批准 P-NNNN" in their notes.
    - `test_approval_signal.py`: 51 tests (predicate, config, gate, the installer seed, upgrade not adding the key, the doctor WARN).
    - Calibration against HEAD: 49 of 51 fail. The two that pass on both are guard tests: no exemption parameter, and doctor staying quiet when the key is set.
  - **Docs and config**:
    - skill: approve section, the gate list, the safety line and the checklist line;
    - the decision-card skill;
    - contract 1.3.0 (`git grep` found no other use of 1.3.0 for it);
    - core-manual §20;
    - hub config `["批准 {id}"]` (the classify gate on `.governance/config.json` was run first).
  - **Validation**: 803 pytest (`tools/` and `maintainer/`), command-guard 42/42, boundary 78/78, doctor OK with no WARN, `audit_proposals` 0/76, knowledge healthy; the 0.55.0 wheel contains only `governance_core` and carries the gate, contract, skill, seed and test.
  - **Live check (hub CLI)**: `transition --id P-0107 --to approved` was refused with "按你的建议做" and with "批准 P-0142" (wrong id). Both exited 1 and P-0107 was unchanged (still pending).
  - **Deviation**: the accepted live case was not run on the hub. It needs a real ledger id and the agent writing an approval sentence itself. The accepted path is covered by `test_approve_passes_with_signal`, which runs the same `transition_proposal`; Phase 3 runs it live at deva-vani on their owner's word.

### Phase 2: Audit Check 23

- Deliverables: Check 23 (a) State Log signal, post-cutover; (b) journal timing, multi-agent only; tests with a temp multi-agent journal.
- Validation: the new tests are calibrated against the Phase 1 audit (they fail before Check 23 exists); `audit_proposals` on the hub shows no new WARN (every approval is grandfathered).
- Exit criteria: green; the WARN text names the proposal, the missing signal or the gap in seconds, and the fix.
- **As-built (2026-11-30).**
  - **The check.** `audit_proposals._check_approval_signals(regions, repo_root)`:
    - cutover `APPROVAL_SIGNAL_CUTOVER = "2026-11-30"`, the date the gate landed;
    - threshold `SAME_TURN_APPROVAL_SEC = 120`;
    - (a) reads every `pending → approved` State Log line (`->` accepted too) in in-flight and archive, and applies `approval_signal_present` to the text after the arrow;
    - a missing config key gives one WARN;
    - (b) pairs journal `transition draft->pending` and `transition pending->approved` by path, through `ownership.journal_records(shared_root, rotated=True)`;
    - fails open when the predicate or the journal is unavailable.
  - **The WARN text.** It names the config key, not its value (ASCII output).
  - **Tests.** `test_approval_signal_audit.py`, 14 tests.
    - Calibration against HEAD: the module fails at collection, because the Check 23 constants do not exist there.
    - Discriminating variant (HEAD plus the constants and a do-nothing check): the 7 WARN tests fail, and the 7 no-false-positive tests pass.
  - **Docs.** Contract §4 gets the Check 23 bullet, and Consumers lists Check 23; it stays 1.3.0 (unreleased). core-manual §20, "After the fact"; one sentence in the `/proposal` approve section.
  - **Validation.** 817 pytest, command-guard 42/42, boundary 78/78, doctor OK, hub audit 0/76 with no WARN, knowledge healthy. The wheel carries Check 23 and its test, with no `maintainer/` leak.
  - **Field replay (read-only).** Check 23 (b) ran on deva-vani core's real journal with the cutover lowered; their working tree was unchanged.
    - It flagged all eight reported proposals, P-0070 to P-0077, at 0-1 s.
    - It also flagged four more, P-0026, P-0041, P-0050 and P-0055, at 58-115 s. Those may be quick owner replies; deva-vani is asked to review them.
    - Their config has no key yet, so (a) gave the one expected WARN.

### Phase 3: Field check (after release)

- Deliverables: a deva-vani core session upgrades, adds `proposal_approval_signals` on their owner's word, and runs one refused and one accepted approve on a scratch proposal.
- Validation: their report plus a read-only look at the State Log line.
- Exit criteria: both outcomes as expected; their P-0078 is marked `upstreamed` to this proposal.
- **Field notes (2026-11-30).**
  - **Setup.** deva-vani is on 0.56.0 with `proposal_approval_signals` `["批准 {id}", "approve {id}", "agree {id}"]`.
  - **The refused half passed.** On scratch P-0083, a note without the sentence gives "approval-signal gate -- --note does not quote the owner's signal for P-0083".
  - **The accepted half passed** in a later turn of their core session. The owner's sentence matched in the middle of a longer message. The State Log line:
    `- 2026-11-30: pending → approved (owner 2026-11-30 in core's session: "core 一律不推业务分支，同意。批准 P-0083" (field check: the approve gate accepts the owner's own sentence)) by core`
    P-0083 was then implemented (0c04c8b) and archived (ceafe3f) on their side.
  - **Upstream closed.** Their P-0078 is `upstreamed` to `governance-core:proposals/_archive/2026/p-0142-approval_signal_by_id.md`. It stays in flight in content's partition until content's owner archives it. Their core back-links it from P-0081 (related P-0078), whose config part shipped in 09fb033. With this, every Phase 3 exit item is met.
  - **Check 23 bug.** The cutover was 2026-11-30 inclusive, but content's P-0072 to P-0077 were approved that day before the upgrade. So 12 WARNs came up, against the Non-Goal of no retroactive WARNs.
    - Fixed for 0.56.1: the cutover is now 2026-12-01, the first fully gated day.
    - A read-only replay on deva-vani now gives 0 WARNs.
  - **Threshold question for the owner.** Their P-0082 was approved 90 s after submit. It was a genuine quick reply, like P-0026, P-0050 and P-0055 (58 to 115 s), while the same-turn approvals were 0 to 1 s. The owner-approved 120 s (OQ5) therefore WARNs on fast genuine replies, permanently.
    - The WARN text now says that a quick genuine reply is possible.
    - Lowering the threshold, for example to 30 s, waits on the owner.

## Approval Criteria

- [ ] Every Field Dictionary entry names its governing `contracts/` file (or is N/A) — human-verify: each field row cites a contracts/ file
- [ ] Every user-facing capability / mutation has a named realizer — human-verify: gate, audit, doctor and config value each name their realizer
- [ ] All Open Questions are resolved or explicitly deferred — human-verify: the owner ruled OQ1 to OQ5
- [ ] A note without "批准 P-NNNN" for this id is refused, and one with it passes — cmd: python -m pytest tools/test_approval_signal.py -q
- [ ] The new gate tests fail against the pre-change lib — agent-rubric: calibration log in artifacts/p0142/ shows the gate cases failing on HEAD and passing after
- [ ] The full suite stays green — cmd: python -m pytest tools -q
- [ ] Doctor passes on the hub with the key set — cmd: governance-core doctor --project-root .
- [ ] deva-vani confirms the refused and accepted approves after upgrading — human-verify: their core reports both outcomes and P-0078 is upstreamed

## Validation Plan

- Unit:
  - predicate cases: exact; no space; full-width space; English case; wrong id; id prefix ("P-01420"); "不批准"; "disapprove"; two ids in one note; empty note;
  - config validation: missing; empty list; no `{id}`; `{id}` only;
  - gate refusal and pass through the CLI subprocess.
- Calibration: copy `git show HEAD:governance_core/tools/proposal_lib.py` and the new test into `artifacts/p0142/calib`, run, record the failures, remove the tree.
- Regression: full pytest from root `tools/`, the script suites (command-guard, boundary), doctor, `audit_proposals`, `audit_knowledge`.
- Wheel: only `governance_core*`; the new test file is present; no `maintainer/` leak.
- Live (hub): a scratch proposal, refused, then accepted, then deleted.

## Rollback / Recovery

- Per phase: `git revert` the phase commit and run `governance-core upgrade --project-root .`. The config key can stay: older versions ignore unknown keys.
- An approve wrongly refused (a matching bug): the owner can still approve by retyping the exact template; the fix ships as a patch release.

## Risks

- **Owners used to "按默认" or "同意" get one extra round-trip.** Likely, low impact. The skill tells the agent to ask for the exact sentence, and the card's "替你选的默认" line still carries the defaults.
- **Consumers upgrade without the key, and approve refuses.** Certain, once per project. Mitigations: an actionable error, the doctor WARN, and an `/upgrade` preview note.
- **The note is agent-written, so a determined agent can forge it.** Accepted for now. The State Log keeps the claimed words, so a forgery is visible later; OQ2 is the real fix.
- **Test churn in six files.** Mechanical; done in Phase 1.
- **Matching misses an owner's variant** (full-width "Ｐ", a word right before it). Low. The error message shows the expected form.

## State Log

- 2026-11-30: draft created by core agent (P-0142)
- 2026-11-30: draft → pending (submit for review) by core
- 2026-11-30: pending → approved (owner: 批准 P-0142 (all defaults: OQ1 missing key refuses approve + doctor WARN, upgrade does not write consumer config; OQ2 hook-recorded proof deferred to a follow-up proposal; OQ3 ship as 0.55.0 after 0.54.0; OQ4 no word character right before the signal; OQ5 same-turn audit WARN from the journal at 120 s, multi-agent only)) by core
- 2026-11-30: approved → in-progress (Phase 1 start) by core
- 2026-11-30: in-progress → implemented (Phases 1-3 done: gate fd0d4d1, Check 23 00c0b7f, field cutover fix 243e006; deva-vani field check both halves passed (scratch P-0083) and their P-0078 is upstreamed; reconcile is per-commit, earlier phases touched the rest; archive waits for the owner) by core
