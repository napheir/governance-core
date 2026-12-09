---
id: P-0141
agent: core
status: implemented
created: 2026-11-20
approved_at: 2026-11-25
started_at: 2026-11-25
implemented_in: baafd42
implemented_at: 2026-11-30
owner: core
---

# Proposal P-0141: Narrow the boundary guard's ~/.claude/ exemption to user data

> **PRIVATE until released.** This repo is public. Keep this proposal in `shared_state/` (gitignored) and do not archive it before the fix ships. STATE, commit messages and release notes use neutral wording until then.

## Decision Card

- **改什么**：session-boundary-guard（用户全局 hook）现在放行任何 agent 写 `~/.claude/` 下除两个 settings 文件以外的一切。改成：只放行用户数据（项目记忆与会话记录、plans、cache、todos、子 agent 记忆、keybindings），其余 `~/.claude/` 一律拦，`~/.claude.json` 也列为永不可写。
- **成本**：一个阶段的代码和测试；你装一次：用 `!` 把新的 hook 复制到 `~/.claude/hooks/`，然后我对比确认。
- **风险**：本机所有会话（包括 core 和本会话）都不能再写用户级 agents、skills、commands、hooks、plugins。要改这些，由你用 `!` 来做，跟现在 settings.json 一样。如果 Claude Code 有我没列到的合法写入，会被拦并提示原因，加进放行清单就行。
- **怎么撤**：把旧版 hook 复制回 `~/.claude/hooks/`。
- **你怎么发现**：被拦的写入会显示"CRITICAL ... user-level Claude Code configuration"。
- **替你选的默认**：用户级 `CLAUDE.md` 和 `output-styles/` 也拦（OQ1）；override 开关对这些路径无效（OQ2）；0.54.0 只含 P-0140、先发布，P-0141 单独以 0.54.1 发布（OQ3）。
- **owner 裁定（2026-11-25）**："1. 等 P-0141 一起。2. 批准 P-0141"：OQ1、OQ2 按默认；OQ3 选备选方案，0.54.0 暂不发布，P-0141 并入 0.54.0 一起发。

## Trigger

Found while implementing P-0140 Phase 1 (2026-11-19). The owner ruled "按默认" on the decision card on 2026-11-20:
- P-0140 covers user-level execution files for business agents (done in P-0140 Phase 1b).
- Narrowing session-boundary-guard's exemption is this separate proposal, for the owner to review.

It is a security change to a user-global guard, so proposal governance applies.

## Current State (read, not assumed)

- **The exemption.** `governance_core/tools/session-boundary-guard.py:445-457` (`is_in_user_claude_dir`) and `:477-484` (`check_target`) return early for any target under `~/.claude/`. This happens after the critical-path check but before the boundary and override checks. The comment gives the reason: memory, cache and hook self-update must keep working.
- **What stays protected.** `CRITICAL_PATH_PATTERNS` (`:75-92`) lists only `/.claude/settings.json` and `/.claude/settings.local.json` under `~/.claude/`.
- **The enforcing copy is user-global.** `~/.claude/settings.json:37` runs `C:/Users/naphe/.claude/hooks/session-boundary-guard.py`. That copy equals the package source, ignoring line endings (`git diff --no-index --ignore-cr-at-eol`, 2026-11-20). `governance-core upgrade` does not touch it (memory: session-boundary-guard-enforced-from-user-global).
- **What `~/.claude/` holds on this machine** (2026-11-20 listing):
  - Execution locations: `hooks/` (danger-guard, session-boundary-guard, derive_session_boundary), `skills/` (logo-generator, synced), `plugins/` (cache, marketplaces), `shell-snapshots/` (sourced before every Bash command), `session-env/`, `daemon/` (with `control.key` and `pipe.key`).
  - Credentials: `.credentials.json`.
  - User data: `projects/` (memory and transcripts), `cache/`, `file-history/`, `history.jsonl`, `jobs/`, `backups/`, `hook-payload-debug.log`.
- **What other agents' guards cover.** edit-write-guard and scope-guard now block user-level execution files, but only for business agents in multi-agent projects (`contracts/execution_files.md` §1.1, §7, P-0140 Phase 1b). Core sessions and single-agent projects (this hub, trade, auto-tax) are uncovered.
  - Correction (2026-11-30): trade (5 agents) and auto-tax (2 agents) are multi-agent; their configs were read at release time. The uncovered set was therefore core sessions everywhere, plus this single-agent hub. The conclusion stands: the user-global guard covers those.
- **`~/.claude.json`** (outside `~/.claude/`) holds user-scope MCP servers and per-project trust flags. Today it is blocked as outside the boundary, but an active override lets it through (`:491-494`).
- **Tests.** `governance_core/tools/test_session_boundary_guard.py` is script-style. Case 7 checks the settings.json block (`:197-210`); cases 9 and 10 check that memory and cache writes are allowed (`:233-252`).

## Scope

- `governance_core/tools/session-boundary-guard.py`: a user-data allow list replaces the blanket `~/.claude/` exemption; `~/.claude.json` and `~/.claude/.credentials.json` join the critical patterns.
- `governance_core/tools/test_session_boundary_guard.py`: new cases.
- `governance_core/contracts/execution_files.md` §7: the user-level limit points to this guard.
- `governance_core/clauses/art_12_scope_enforcement.md`: one line in the boundary-guard section.
- `docs/core-manual.md`: the install step for the user-global copy.
- Version: none; ships inside the held 0.54.0 (OQ3).

## Design & Contract

### Interfaces, I/O & Realization

- **`USER_DATA_ALLOW`** (new constant in session-boundary-guard). These are prefixes relative to `~/.claude/`, compared case-insensitively: `projects/`, `plans/`, `cache/`, `todos/`, `agent-memory/`, `file-history/`, `keybindings.json`, `hook-payload-debug.log`.
- **`user_claude_rel(target) -> str | None`** replaces `is_in_user_claude_dir`. Input: one resolved write target. Output: its path relative to `~/.claude/`, or None when the target is outside it.
- **`check_target`**, in this order:
  1. the critical patterns (unchanged, plus `/.claude.json` and `/.claude/.credentials.json`);
  2. under `~/.claude/`: allow when the relative path starts with a `USER_DATA_ALLOW` prefix; otherwise block as critical, with reason "user-level Claude Code configuration; the owner changes it with `!`". The override does not apply (OQ2).
  3. the boundary and override checks, unchanged.
- **Realizer.** The user-global hook `~/.claude/hooks/session-boundary-guard.py`, which runs on every tool call of every session on the machine. It is installed by the owner with `!` (the agent can no longer write it after this change), then checked with `cmp`.

### Field Dictionary

N/A: no field crosses a boundary. The allow list is a constant in the guard, documented in `contracts/execution_files.md` §7 and in the guard's docstring.

### Flow

PreToolUse payload -> session-boundary-guard extracts the write targets (unchanged) -> per target: critical? block -> under `~/.claude/`? allow-list hit passes, otherwise block -> boundary / override (unchanged) -> exit 0 or 2.

## Non-Goals

- Reads. Reading `~/.claude/` stays allowed.
- Writes that the guard cannot see (interpreter scripts, MCP tools, hook processes). This is the same limit as `contracts/execution_files.md` §7.
- Detecting changes after the fact under `~/.claude/`.
- Other machines. Consumers install the user-global guard themselves; core-manual documents the step.

## Open Questions

- **OQ1. User-level `CLAUDE.md` and `output-styles/`.** They are instructions every session loads, not executed code. Default: protect them. The owner edits them directly or with `!`. Alternative: put them on the allow list.
- **OQ2. Override.** Should `CLAUDE_BOUNDARY_OVERRIDE` let an agent write an unlisted `~/.claude/` path? Default: no, same as settings.json, because the override exists for cross-project work, not for harness configuration.
- **OQ3. Release.** Default: 0.54.0 ships P-0140 alone, so deva-vani's fix is not held up; P-0141 ships as 0.54.1. The guard reaches this machine only through the owner's `!` copy in either case. Alternative: hold 0.54.0 and ship both together, so the remaining user-level gap is never public while still open. Note that the exemption itself is already readable in the guard's public source.
  - **Resolved 2026-11-25 (owner): the alternative.** 0.54.0 is held; P-0141 joins it, with no version bump. All local commits are pushed at that release.
- **OQ1 and OQ2: resolved 2026-11-25 (owner), defaults.** Protect `CLAUDE.md` and `output-styles/`; the override does not apply.

## Alternatives & Rationale

- **(a) Allow list of user data (chosen).** Unknown or future harness state is protected by default. A missed legitimate path fails loudly and is fixed by one list entry.
- **(b) Add the execution trees to `CRITICAL_PATH_PATTERNS`.** This is a smaller diff, but it repeats P-0140's lesson: every listing so far has missed locations (shell snapshots, session env, daemon keys). A deny list stays one Claude Code release behind.
- **(c) Leave it to P-0140's guards.** Those cover only business agents in multi-agent projects; core and single-agent sessions stay open.

## Guardrails

- boundary-guard is the component being changed. Live dogfooding needs the owner's `!` install, because the agent's own write to `~/.claude/hooks/` is what this blocks.
- command-guard / danger-guard: unchanged.
- edit-write-guard / scope-guard: unchanged; P-0140's user-level check stays as a second layer for business agents.
- Publication: neutral wording until the release (P-0135 precedent).

## Phases

### Phase 1: Guard and tests

- Deliverables: `USER_DATA_ALLOW`, `user_claude_rel`, the new `check_target` order, the two new critical patterns, test cases, contract §7, the Art.12 line, the core-manual install step, and the version.
- Validation:
  - New cases: an agent write to `~/.claude/agents/x.md`, `hooks/x.py`, `plugins/x`, `shell-snapshots/x.sh`, `.credentials.json` and `~/.claude.json` is blocked, also with the override set.
  - Memory, plans, cache (including the repo-health alarm `rm`) and keybindings stay allowed.
  - The new block cases fail on the current guard (calibrated with `git show`).
  - Full suite; the script-style boundary test; doctor.
- Exit criteria: committed; /wrap-up.
- **As-built (2026-11-25).**
  - Guard: `USER_DATA_ALLOW` as designed. `user_claude_rel` resolves both the target and `~/.claude` and compares them with `os.path.normcase`, so `..`, links, Git Bash `/c/...` and other casings cannot step around it. `is_user_data` treats an entry ending in `/` as that directory plus everything below it; any other entry is one exact file. The block reason, the critical note and the repo-health alarm text are updated. The docstring no longer points at a bootstrap installer that does not exist.
  - Tests: 21 new script cases (58-78).
    - 14 block cases, all run with the override set and required to report CRITICAL: agents, hooks, plugins, shell snapshots, `.credentials.json`, `~/.claude.json`, `CLAUDE.md`, output styles, skills, a `..` traversal, `cp` and `cd && cp` in Bash, PowerShell `Set-Content`, a redirect onto `~/.claude` itself.
    - 1 case-variant block.
    - 6 allow cases: plans, the alarm `rm`, keybindings, todos, agent memory, `cd ~/.claude/projects`.
    - Calibration against the HEAD guard: all 15 block cases fail there, the 6 allow cases pass on both. A side effect: running the old guard with the override set added 2 records to `~/.claude/cache/boundary_override_audit.jsonl` (targets `~/.claude.json` and `~/.claude`). Nothing was written to either target.
  - Docs. Beyond the planned §7 line, the contract gets a new §1.2 with the allow table, because it is now the guard's contract. Also updated:
    - `knowledge_governance/scope-enforcement-mechanism.md` (critical list, user data, install step), because Art.12 points to it for the critical list;
    - the Art.12 line;
    - core-manual §19, plus two §18 lines.
  - Validation: 752 pytest (unchanged count; the boundary test is script-style), boundary 78/78, command-guard 42/42, doctor OK, audits clean. The 0.54.0 wheel carries the new guard and contract.

### Phase 2: Install and live check

- Deliverables: the owner copies the hook with `!` (the exact command is given in the hand-off); `cmp` against the package source.
- Validation (live, in this session): a Write to `~/.claude/agents/p0141-probe.md` is blocked; a memory write and the alarm `rm` pass.
- Exit criteria: owner confirms; completed; archived after the release.
- **As-built (2026-11-30).**
  - The owner ran `! cp governance_core/tools/session-boundary-guard.py ~/.claude/hooks/session-boundary-guard.py`.
  - `cmp` found the installed guard identical to the package source; `derive_session_boundary.py` was identical already, so it needed no copy.
  - Live checks through the installed copy:
    - the Write to `~/.claude/agents/p0141-probe.md` was blocked as SESSION CRITICAL with the P-0141 reason, and no file was created;
    - a memory write (a real update of the memory `session-boundary-guard-enforced-from-user-global`) passed;
    - `rm -f ~/.claude/cache/repo_health_alarm.json` passed.

## Approval Criteria

> Each item pairs a plain-language acceptance with ONE discriminating check token
> (`cmd: <exit 0 = pass>` / `agent-rubric: <ref>` / `human-verify: <sentence>`; see
> contracts/proposal_gate_schema.md). An item with no check token is prose, not an
> acceptance signal.

- [ ] Every Field Dictionary entry names its governing `contracts/` file (or is N/A) — human-verify: the Field Dictionary is N/A with a reason
- [ ] Every user-facing capability / mutation has a named realizer — human-verify: the block is performed by the user-global hook, installed by the owner's `!` copy
- [ ] All Open Questions are resolved or explicitly deferred — human-verify: the owner has ruled on OQ1-OQ3
- [ ] Agent writes to user-level configuration are blocked and user data stays writable — cmd: python tools/test_session_boundary_guard.py
- [ ] No regressions — cmd: python -m pytest tools/ maintainer/ -q
- [ ] The enforcing copy equals the package source — human-verify: cmp of ~/.claude/hooks/session-boundary-guard.py against governance_core/tools/session-boundary-guard.py after the owner's install

## Validation Plan

- Script-style boundary test with the new cases; calibration of the block cases against the current guard.
- Full suite (`tools/` + `maintainer/`), command-guard script suite, doctor.
- Phase 2 live check through the installed user-global copy.

## Rollback / Recovery

- Copy the previous hook (`git show <ref>:governance_core/tools/session-boundary-guard.py`) back to `~/.claude/hooks/` with `!`.
- No data changes.

## Risks

- **A legitimate harness write is blocked** (medium probability, low impact). Some Claude Code feature may write under `~/.claude/` through a tool call that is not on the list. Mitigation: a loud reason, and a one-line list change.
- **The owner forgets the install** (medium). Mitigation: Phase 2 is a "waits on you" item, and the guard's docstring names the install step.
- **The agent can no longer self-update user-global hooks** (intended). Updates go through the owner's `!`, as settings.json already does.

## State Log

- 2026-11-20: draft created by core agent (P-0141)
- 2026-11-20: draft → pending (submit for review (owner: 按默认 on the user-level card, part b)) by core
- 2026-11-25: pending → approved (owner: 1. 等 P-0141 一起。2. 批准 P-0141 (OQ1/OQ2 defaults, OQ3 hold 0.54.0 and ship together)) by core
- 2026-11-25: approved → in-progress (Phase 1 start) by core
- 2026-11-30: in-progress → implemented (Phase 2 live check passed after the owner's ! cp install; reconcile: the 2 untouched tokens are path patterns, the extra knowledge doc is recorded in the Phase 1 as-built; archive held until 0.54.0 ships) by core
