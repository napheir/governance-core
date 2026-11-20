---
id: P-0135
agent: core
status: implemented
created: 2026-11-06
approved_at: 2026-11-06
started_at: 2026-11-06
implemented_in: 152f8a1
implemented_at: 2026-11-20
related: [P-0131, P-0129]
owner: core
---

# Proposal P-0135: Make cross-agent write protection effective (scope audit, shared_state, change notice)

> **PRIVATE until released.** This repo is public. Keep this proposal in `shared_state/` (gitignored) and do not archive it before the fix ships. STATE, commit messages and release notes use neutral wording until then.

## Trigger

On 2026-11-06, deva-vani's owner asked governance-core to make cross-agent write protection actually effective, and to fix it in governance-core rather than leave consumers to work around it. In the owner's words: no agent may change another agent's content, least of all without the affected agent knowing. They treat it as a security issue. Our owner said: "OK，起草 P-0135。之后再一起发布" (draft it; release it later together with 0.50.0).

deva-vani stays on 0.49.1 until this ships. Their core runs a branch check by hand on every sync meanwhile.

## Current State (read, not assumed)

Verified in package source on 2026-11-06. All three reported holes are confirmed.

**1. No after-the-fact scope audit.**
- `check_scope.py` has three modes: baseline (`--agent X`, which diffs `{baseline}..HEAD`, `governance_core/tools/check_scope.py:332-334`), `--staged-only`, and `--merge-commit`. No mode audits a `merge-base..branch` range.
- Baseline mode needs `.baseline_commit`. It exits FATAL when the file is missing (`check_scope.py:283-287`), and nothing writes it: the only hits are reads, plus a deny entry in `agent_rules/shared.deny.txt:2`.
- Even with a baseline, the "same as core" exemption covers only four paths outside a merge (`check_scope.py:355-362`), so every core file merged in since the baseline would be flagged.
- Allow rules are read from the working tree, `agent_rules/<agent>.allow.txt` (`check_scope.py:218-233`), not from a core ref.
- The core agent passes unconditionally (`check_scope.py:311-315`), so a business branch merged into master is never checked.
- The installed git hooks are only `pre-commit --staged-only` and `pre-merge-commit --merge-commit` (`installer.py:941-946`). Fast-forwards run no hook.
- Hook bypasses:
  - `git commit -n` and `-c core.hooksPath=...` are not matched; scope-guard only matches the literal `--no-verify` (`hooks/scope-guard.py:94-100`).
  - Plumbing (`commit-tree` / `update-ref`) runs no hook at all.
- Broken callers of baseline mode:
  - `/audit` Step 1 runs it for a hard-coded agent list (`commands/audit.md:12-14`), so it is always FATAL.
  - `hooks/merge-audit.py:76-79` runs it after merges, so every business clone always shows FAILED.
- The clauses name the broken command:
  - `clauses/art_05_cross_agent_collaboration.md:18` makes `check_scope.py --agent <name>` the compliance gate.
  - `art_12_scope_enforcement.md:29-40` lists four in-project defence layers that "keep the clones from writing into each other".
- Background: `proposals/_archive/2026/p-0131-merge_import_attribution.md:129-131` (Non-Goals) declared the commit gate a guard against mistakes, not a security boundary against a hostile agent. This proposal changes that stance.

**2. shared_state is not partitioned per agent.**
- `hooks/edit-write-guard.py:736-740` lets every role write anything under shared_state, and does so before the role and allow-list checks.
- The shared_state root is hard-coded as `<clone>/../shared_state` (`edit-write-guard.py:72`) instead of coming from config `shared_state_root`.
- scope-guard does not inspect Bash writes except inside `python -c` (`scope-guard.py:59-71, 103-120`). shared_state is deliberately absent from its patterns (`hooks/_guard_common.py:203-204`), and the core clone is left out of the cross-repo patterns (`_guard_common.py:180-185`).
- `proposal_lib` has no owner check:
  - none on create (`--agent` accepts any configured agent, `tools/proposal_lib.py:1339-1341`);
  - none on transition (`:1390-1391`), link, set_handoff_to or set_orchestration;
  - archive does check the owner (`:1762-1771`), but any caller may pass `--force-agent` (`:2302-2303`).
- The docs claim enforcement that does not exist: `commands/proposal.md:340,387` and `art_04b_shared_runtime_state.md:34`.
- Contents of shared_state:
  - `proposals/<agent>/`;
  - `proposals/_id_ledger.json` and its `.lock`;
  - `knowledge/dashboard.html`;
  - consumer-local trees (deva-vani's todos). gc ships no todo library (`contracts/proposal_gate_schema.md`, non-goals).

**3. No notice to the affected agent.**
- `hooks/session-context.py:474-553` shows proposal status and counts only, with no last-seen comparison.
- State Log lines record no actor (`proposal_lib.py:333-335`).
- Snapshots are written into the acting clone's gitignored `audit/` (`config.py:169-170`, `installer.py:640`, `proposal_lib.py:1721-1733`), so no other clone can see them.
- The only cross-agent signal today is "Open handoffs to you" (`session-context.py:563-631`).

**Prior public mention.** The 2026-11-05 STATE.md entries (pushed) say in one line that edit-write-guard lets `shared_state/` through.

## Scope

- **Phase 0, contract.** New `governance_core/contracts/shared_state_ownership.md`: the partition rule, actor attribution, the journal, notices, the last-seen manifest, and the branch-audit report.
- **Phase 1 (a), branch scope audit.**
  - `governance_core/tools/check_scope.py`: a new branch mode that replaces baseline mode.
  - `governance_core/hooks/merge-audit.py`.
  - `governance_core/commands/sync-repos.md`, `commands/audit.md`, `commands/publish-knowledge.md`.
  - `governance_core/clauses/art_05_cross_agent_collaboration.md`, `art_12_scope_enforcement.md`.
  - `governance_core/knowledge_governance/scope-enforcement-mechanism.md`.
  - Tests.
- **Phase 2 (b), shared_state partitions.**
  - `governance_core/hooks/edit-write-guard.py`, `hooks/scope-guard.py`, `hooks/_guard_common.py`.
  - `governance_core/tools/proposal_lib.py`: owner checks and actor in the State Log.
  - Config `shared_state_partitions` (optional), via `default_config/config.json.template`.
  - `commands/proposal.md`, `clauses/art_04b_shared_runtime_state.md`.
  - Tests.
- **Phase 3 (c), notification.**
  - A new `governance_core/tools/shared_state_journal.py`, used by the libs.
  - A notices store with an ack command.
  - `governance_core/hooks/session-context.py`: a section for changes by others since your last session.
  - The clone-local manifest `.governance/state_seen.json` (gitignored block).
  - Tests.
- **Release.** Version 0.51.0, shipped together with 0.50.0 (P-0134) as one upgrade for consumers. `docs/core-manual.md`.

## Design & Contract

**Threat model.**
- **Actors.** All agents are Claude Code sessions running as one OS user. Each works in its own clone of one project, with a sibling `shared_state/`.
- **What local code cannot do.** A local hook cannot stop a determined process from writing a file. So "effective" here means three things:
  - (P) **prevention** on every sanctioned and common write path;
  - (D) **guaranteed detection** of anything that slipped past, from a vantage point the writer cannot alter;
  - (N) **notification** of the affected agent: who did it, or "actor unknown".
- **Target property:** no agent's content changes without that agent being told.
- **Out of scope:** OS-level isolation (separate users, ACLs). See Non-Goals.

### Interfaces, I/O & Realization

**(a) Branch scope audit.** Realizer: the `check_scope.py` CLI, run by core, by the clone's own merge-audit hook, or by CI.

`check_scope.py --audit-branch --agent <name> [--repo <clone>] [--ref <ref>] [--json]`.
- **Ref audited.** `--ref`, default `HEAD`, in `--repo` (default: this clone).
- **Base.** `merge-base(<core ref>, <ref>)`. The core ref is `upstream_branch`, then `core_branches`, resolved in the **auditing** repo.
- **Allow rules** come from the core ref of the auditing repo: `git show <core ref>:agent_rules/<agent>.allow.txt` and `shared.deny.txt`. They are never read from the audited branch or a working tree.
- **What is checked.** Every path that differs between base and the ref's tip (net diff, which includes merge resolutions).
- **What is allowed.** A path passes if:
  - it matches the allow rules (minus deny); or
  - its tip blob is a version committed in core history (`git log --raw` over the core ref, as in 0.49.2); or
  - it was deleted and core's tip also lacks it.
- **Output.**
  - OUTPUT: a report listing `{path, agent, commits[], owner}`, where `commits[]` are the commits in `base..ref` that touched the path and `owner` is the agent whose allow rules cover the path, if any.
  - Exit 1 on any violation, 0 otherwise.
  - `--json` follows the contract schema.
- `--agent X` without another mode becomes `--audit-branch --agent X` on HEAD. The clause's command then works, and baseline mode and `.baseline_commit` are removed.

**Wiring for (a).**
- `/sync-repos` audits each clone's branch, local and `origin/<branch>`, after the fetch and before the merge. A clone with a violation is not synced. A notice goes to each owner affected (Phase 3) and the violation is reported.
- `/publish-knowledge` and any business→master promotion run the same audit first.
- `/audit` runs it for every config agent, no longer from a hard-coded list.
- `merge-audit.py` runs it, non-blocking as today.
- scope-guard also blocks `git commit -n` and `-c core.hooksPath=` (P). Plumbing and fast-forwards are left to detection (D).

**(b) Partitions.** Realizers: edit-write-guard (Edit/Write), scope-guard (Bash), proposal_lib (lib level).
- **Who may write what.** A business role may write only its own partitions:
  - `shared_state/proposals/<self>/**`;
  - plus each config `shared_state_partitions` template with `{agent}` = self (e.g. `todos/{agent}/**`).
- **Shared files.** Ledger, lock, journal and notices are writable only through the libs. Edit, Write and Bash writes to them are denied.
- **Core** may write anywhere, but every write is attributed and noticed (N).
- **Root.** It comes from config `shared_state_root`, no longer hard-coded.
- **edit-write-guard** replaces the blanket allow with this rule.
- **scope-guard** denies write-shaped Bash commands whose target resolves to another agent's partition or to a lib-only file: redirects, `tee`, `cp`/`mv`/`rm`/`touch`/`mkdir`/`ln`, `sed -i`, and `python -c` writes. Writes from arbitrary scripts cannot be parsed and are left to detection.
- **proposal_lib.**
  - `create --agent Y` is allowed only when Y is the calling clone's agent, or the caller is core.
  - transition, link, set_handoff_to, orchestrate and archive need the caller to be the owner, or core. `--force-agent` is honoured for core only.
  - Every State Log line gets `by <actor>`.
  - Every mutation appends a journal record (Phase 3).

**(c) Notification.** Realizers: the libs (writing), core's audit (writing), and session-context (reading). All three are named.
- **Journal.** `shared_state/_journal.jsonl` is append-only and hash-chained. Each record is `{ts, actor, op, path, sha_before, sha_after, prev}`. Only the libs write it (enforced by Phase 2).
- **Notices.** `shared_state/notices/<agent>/<id>.json` holds `{id, ts, from, kind, paths, commits, detail}`. Core's branch audit writes one for each affected owner, and so does any core write to another agent's partition. `tools/shared_state_journal.py ack <id>` moves a notice to `acked/`.
- **Last-seen manifest.** `.governance/state_seen.json` is clone-local and gitignored: `{path: sha}` over this agent's partitions. It is rewritten at the end of each SessionStart, and immediately whenever this agent's own lib call writes.
- **SessionStart (session-context).** It prints "[Changed by others since your last session]":
  - each partition file whose sha differs from the last-seen manifest, attributed through the journal (actor, op, time), or marked **actor unknown (outside the libs)** when no journal record matches;
  - every un-acked notice;
  - a warning if the journal chain is broken.
- **Detected changes are persisted before the manifest moves.** Every foreign change found at SessionStart, attributed or not, is first written as a notice (`kind: foreign-write`). Only then is the last-seen manifest rewritten. A change the owner missed in one session therefore keeps coming back until it is acked.
- **Reaching the owner (the human), not only the agent.** This was added after the owner asked how they themselves would be told.
  1. **At detection.** Core's branch audit runs in the session the owner is using (`/sync-repos`, `/audit`, before promotion), so findings are in that session's reply. A core write to another agent's partition is reported in the writing session's reply.
  2. **At the affected agent's SessionStart.** session-context emits SessionStart hook JSON:
     - `systemMessage` is shown directly in the owner's UI and does not depend on the agent relaying it;
     - `additionalContext` instructs the agent to report the changes to the owner first.

     This is the same channel as P-0133's hub check. The owner's P-0133 launch check also confirms that the channel reaches the UI.
  3. **Whichever session the owner opens.** Every clone's SessionStart adds one project-wide line with the count of un-acked notices per agent, so the owner sees it in the first session opened, not only in the affected clone.
  4. **Until the owner acknowledges.** Notices repeat every session until acked. `ack` records `{acked_by, acked_at}`. The skill text forbids the agent from acking on its own: it acks only when the owner says so in that turn.

### Field Dictionary

| field | type | meaning | producer | consumer | constraints / allowed values |
|-------|------|---------|----------|----------|------------------------------|
| `shared_state_partitions` | list[str] (config) | extra per-agent partitions under shared_state | consumer owner | edit-write-guard, scope-guard, journal, session-context | templates with `{agent}`, relative to shared_state root; optional; `contracts/shared_state_ownership.md` (new) |
| branch-audit report | JSON | violations of one branch audit | check_scope `--audit-branch --json` | /sync-repos, /audit, CI, notices | `{agent, ref, base, core_ref, violations:[{path, commits[], owner}]}`; new contract |
| journal record | JSONL line | one lib mutation of shared_state | proposal_lib, shared_state_journal | session-context | `{ts, actor, op, path, sha_before, sha_after, prev}`, `prev` = sha256 of the previous line; new contract |
| notice | JSON file | something an agent and its owner must be told | core's audit, core writes to another partition, SessionStart foreign-change detection | session-context (agent context + owner `systemMessage` + project-wide count), `ack` | `{id, ts, from, kind: scope-violation|foreign-write, paths, commits, detail}`; on ack adds `{acked_by, acked_at}`; new contract |
| last-seen manifest | JSON (clone-local) | shas this agent last saw in its partitions | session-context, own lib writes | session-context | `{schema, files:{path: sha}}`; gitignored; new contract |
| State Log actor | text suffix | who made the transition | proposal_lib | humans, audit | `by <agent>`; proposal skill + new contract |

### Flow

- **(a)** core fetches → for each clone: `check_scope --audit-branch` (allow rules and core history taken from core's own repo) → no violation: sync or promote; violation: skip the clone, write notices to the owners, report.
- **(b)** an agent's write → edit-write-guard or scope-guard (deny outside own partitions) → lib owner check → write plus journal record.
- **(c)** next SessionStart of agent X → hash X's partitions → diff against the last-seen manifest → attribute through the journal → **persist each change as a notice** → print every un-acked notice (to X's context and to the owner's UI) → rewrite the manifest. Any clone's SessionStart → print the project-wide count of un-acked notices per agent.

## Non-Goals

- OS-level isolation (separate OS users, file ACLs, a server-side store). A process running as the same user can always write a file. We deliver prevention, guaranteed detection and notification, so a change never goes unnoticed. Hard isolation would be a different architecture.
- Server-side enforcement (branch protection, required CI checks). We make the audit CI-runnable and document an example. Configuring the forge is the consumer's choice.
- Consumer todo libraries' own owner checks. gc enforces the partition; deva-vani's `todo_lib` keeps its own checks.
- Rewriting the public git history that already mentions the shared_state gap.

## Open Questions

Decided by the owner at approval (2026-11-06, "OK，批准。都按你的建议来做"): Q1–Q7 all take the defaults below.

- **Q1. Threat model.** Accept (P)+(D)+(N) as "effective", rather than OS isolation? Default: yes.
- **Q2. Core's authority.** May core write other agents' partitions, for example to curate or archive? Default: yes, but always attributed and noticed.
- **Q3. Sync on violation.** Default: skip that clone, notify the owners, continue with the others.
- **Q4. CI.** Default: document an example; ship no workflow file.
- **Q5. Baseline mode.** Default: remove it; `--agent X` means the branch audit of HEAD.
- **Q6. Partition config.** Default: an optional `shared_state_partitions: ["todos/{agent}/**", ...]`.
- **Q7. One release or several.** Default: phases are committed separately and released once, as 0.51.0 together with 0.50.0. That matches deva-vani's single-upgrade plan.

## Alternatives & Rationale

- **Fix only the guards (P only).** Rejected. Guards can be bypassed (`-n`, plumbing, scripts), and a bypass would stay invisible. That is the exact complaint.
- **Detection only (D+N).** Rejected. It is weaker on the common paths. Blocking up front is cheap there and catches honest mistakes before they land.
- **Run the branch audit inside business clones only.** Rejected. Allow rules and refs there can be edited by the audited agent. Core's repo is the vantage point, and the clone's own hook runs are advisory.
- **Rely on the snapshot ledger for attribution.** Rejected. Snapshots live in the acting clone's gitignored `audit/` and cover transitions only. A shared, hash-chained journal is needed.

## Guardrails

- **Guards touched.** edit-write-guard and scope-guard (package source). command-guard is unchanged.
- **Boundary.** session-boundary-guard is unaffected: all writes are in-repo or in shared_state within the project boundary.
- **Hook import discipline.** New imports in hooks follow runtime-import-discipline: fail-closed guards stay self-contained, other imports fail open.
- **Privacy.** See the note at the top.

## Phases

### Phase 0: Contract

- Deliverables: `contracts/shared_state_ownership.md` covering partitions, actor, journal, notices, the manifest and the branch-audit report.
- Validation: the Field Dictionary rows map one-to-one onto the contract.
- Exit criteria: the contract is committed, and Q1–Q7 are decided by the owner.

### Phase 1: Branch scope audit (a)

- Deliverables:
  - `check_scope.py --audit-branch`, with baseline mode removed;
  - the wiring into sync-repos, audit, publish-knowledge and merge-audit;
  - scope-guard blocking `-n` and `core.hooksPath`;
  - the clause and knowledge text updated.
- Validation: real-git fixture tests. A business branch that edits another agent's file fails, and so do a branch that edits the allow file on its own branch, a commit made with `-n`, and an out-of-scope change hidden in a merge resolution. A core merge passes, as does an older core version and the agent's own allowed files.
- Exit criteria: the tests pass, they fail when run against HEAD, and deva-vani's hand-run check gives the same results on a sample branch.

### Phase 2: shared_state partitions (b)

- Deliverables: partition enforcement in edit-write-guard, scope-guard and proposal_lib; actor in the State Log; the config field; doc fixes.
- Validation: guard tests (other bucket denied, own bucket allowed, lib-only files denied, core allowed), lib tests (owner checks, `--force-agent` honoured for core only), and a regression run of the full suite.
- Exit criteria: the tests pass, and calibration against HEAD fails on the new denials.

### Phase 3: Change notification (c)

- Deliverables: the journal with its hash chain, the notices with ack, the last-seen manifest, and the session-context section.
- Validation:
  - a foreign lib write shows the right actor;
  - a raw file write shows "actor unknown";
  - a broken chain warns;
  - a notice from the branch audit shows until acked;
  - the agent's own writes are not reported.
- Exit criteria: the tests pass. On release, deva-vani confirms with one upgrade from 0.49.1 to 0.51.0.

## Approval Criteria

- [ ] A business branch that changes a file outside its allow rules (allow rules taken from the core ref) is reported with the commits, even when made with `-n` or hidden in a merge resolution — cmd: python -m pytest tools/test_check_scope_branch_audit.py -q -p no:cacheprovider
- [ ] A business role cannot write another agent's shared_state partition or lib-only files through Edit/Write, common Bash writes, or proposal_lib — cmd: python -m pytest tools/test_shared_state_partitions.py -q -p no:cacheprovider
- [ ] An agent is told at SessionStart about every change by others to its partitions since its last session, with the actor or "actor unknown"; the change persists as a notice until acked — cmd: python -m pytest tools/test_shared_state_notice.py -q -p no:cacheprovider
- [ ] The owner sees un-acked notices in the UI (`systemMessage`) in whichever clone's session they open, and the agent cannot ack without the owner's word — human-verify: owner opens an unaffected clone and sees the project-wide count; owner sees the affected clone's message before the agent's reply
- [ ] Clauses, skills and knowledge no longer claim enforcement that does not exist — agent-rubric: art_05, art_12, art_04b, proposal.md and scope-enforcement-mechanism.md match the shipped gates
- [ ] Q1–Q7 decided and the threat model accepted by the owner — human-verify: owner states each decision
- [ ] Nothing about the vulnerability is published before the release — human-verify: STATE, commits and release notes use neutral wording; this proposal is not archived before release

## Validation Plan

- Real-git fixtures per phase: a project with core and two business clones, `upstream_branch`, and allow rules on core.
- Calibration of every new test against HEAD (expected to FAIL on the new behaviour).
- The full pytest suite and the script-style suites run in the hub venv; upgrade shows no drift; doctor exits 0.
- deva-vani cross-check: compare against their hand-run branch audit on a sample branch.

## Rollback / Recovery

- Phase 1: `--audit-branch` is additive. Reverting restores today's (broken) baseline mode.
- Phase 2: the guard rule can be reverted to the blanket allow. The lib owner checks are guarded by role and can be reverted independently.
- Phase 3: the journal and notices are additive files. session-context ignores them when they are absent.

## Risks

- **Medium: Bash write detection is heuristic.** Script writes are missed by prevention. Mitigation: detection plus notification covers them by design.
- **Medium: core's sync becomes stricter.** A clone with old violations would stop syncing. Mitigation: a report-only first run per clone, and the owner decides how to clean up.
- **Low: the journal grows.** Mitigation: rotate it by size, carrying the chain head across.
- **Low: the earlier one-line public mention.** Mitigation: ship soon, and keep everything else neutral until then.

## As-built notes (2026-11-06)

Commits: b52fcab (Phase 0), e1ec578 (Phase 1), 33f688c (Phase 2), 152f8a1 (Phase 3), local and unreleased. The reconcile against Scope gives these deviations, all deliberate:

- **Journal and notices module.** The planned `tools/shared_state_journal.py` became the package module `governance_core/ownership.py`, plus the CLI `tools/notices.py`. Consumer libs (deva-vani's todo_lib) need it as an importable API: `ownership.record_write`, `ownership.file_sha`.
- **SessionStart delivery.** `session-context.py` was left unchanged. Delivery is a separate fail-open SessionStart hook, `hooks/foreign-change-notice.py`, registered in `hooks_manifest.json` and `runtime_import_audit.FAIL_OPEN_GC_IMPORTERS`. The JSON output channel (`systemMessage` / `additionalContext`) does not disturb session-context's plain-text output.
- **Config template.** `default_config/config.json.template` is unchanged: `shared_state_partitions` and `shared_state_lib_only` are optional, and are documented in the contract and core-manual §15.
- **Manifest.** `.governance/state_seen.json` is a runtime file. `installer.py` adds it to the managed `.gitignore` block.
- **Contract refinements after approval**, prompted by deva-vani's todo_lib question:
  - `severity` info/alert: an attributed lib write by core is info and is acked once shown;
  - config `shared_state_lib_only`;
  - ownership by path only, so flat collections are unprotected until they move to an `{agent}` layout;
  - `_journal*` is lib-only, which covers the journal's lock and rotations.
- **Tests.** 25 + 1 (branch audit), 45 (partitions) and 14 (notices). Calibration against HEAD fails on every new behaviour. The full suite has 516 passed.

## State Log

- 2026-11-06: draft created by core agent (P-0135)
- 2026-11-06: linked related P-0131, P-0129
- 2026-11-06: draft → pending (submit for review)
- 2026-11-06: pending → approved (owner: OK，批准。都按你的建议来做 (2026-11-06); Q1-Q7 defaults)
- 2026-11-06: approved → in-progress
- 2026-11-20: in-progress → implemented (phases b52fcab..152f8a1, released 0.51.0; field-covered by the P-0136 and P-0138 checks; owner: 按默认 (archive)) by core
