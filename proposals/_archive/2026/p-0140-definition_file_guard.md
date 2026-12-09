---
id: P-0140
agent: core
status: implemented
created: 2026-11-19
approved_at: 2026-11-19
started_at: 2026-11-19
implemented_in: 0b0f54c
implemented_at: 2026-11-30
owner: core
---

# Proposal P-0140: Treat Claude Code definition files as execution mechanism

## Decision Card

- **改什么**：业务 agent 不能再写会让 Claude Code 执行命令的文件，用 Edit/Write 或 shell 都不行。这些文件是：自己的守卫（hooks、settings）、子角色文件、命令文件、技能 `SKILL.md`、`.mcp.json`。core 不受限。另加两项事后检查（core 每次 wrap-up 跑一次），候选管道也拒收这类文件。
- **代价**：两个实施阶段，发布 0.54.0。业务 agent 改自己的角色文件要请 core 代改。
- **风险**：会挡掉业务 agent 现在能做的写入（例如 content 改 content-inspiration.md）；不在 gc 名单里的新文件形式仍可能漏掉，靠事后检查兜底。
- **撤销**：回退到 0.53.0，或删掉新的判定函数。不涉及数据迁移。
- **你怎么发现**：被挡的写入会显示原因；core wrap-up 时 sync_infra 报 FAIL。
- **替你选的默认**：角色文件只许 core 写（OQ1）；hook 文件被改报 FAIL（OQ2）；MCP 工具调用这次不管（OQ3）；业务目录里嵌套的 `.claude/` 一律拦（OQ4）。
- **公开**：本提案留在 shared_state，修复发布、deva-vani 验证通过并经你同意后才归档。

## Trigger

- deva-vani's core (session agent-core-75, 2026-11-19) reported:
  - Role-file frontmatter can carry `hooks`, inline `mcpServers` and `permissionMode`.
  - Business agents may edit their own role files.
  - The gc guards never see a frontmatter hook command or an MCP tool call.
- Checking it on the hub (below) found a wider gap:
  - Business agents can write every Claude Code definition file in their clone, not only their own role file.
  - They can rewrite their own guard scripts through shell.
- This is a security change to the guard sources and the Art.12 clause, so it needs a proposal.

## Current State (read, not assumed)

**What Claude Code executes from definition files** (docs fetched 2026-11-19: code.claude.com/docs/en/sub-agents.md, hooks.md, skills.md):
- **Subagent frontmatter:**
  - `hooks`: all hook events, `type: command` (shell).
  - `mcpServers`: an inline server is started when the subagent starts.
  - `permissionMode`: ignored when the main session is in bypass, acceptEdits or auto.
  - Project agents' hooks and inline servers run only once the folder is trusted. deva-vani's clones are trusted.
- **Skill frontmatter:**
  - `hooks` are "registered when the skill is invoked and keeps running for the rest of the session".
  - `allowed-tools` pre-approves tools.
  - The body may contain ``!`cmd` `` injections, which "run shell commands before the skill content is sent to Claude". They are checked against permission rules. Nothing in the docs says they pass PreToolUse hooks.
- **Discovery:**
  - Skills are found only as `.claude/skills/<name>/SKILL.md`, or nested `<subdir>/.claude/skills/<name>/SKILL.md`.
  - gc's flat learned skills (`.claude/skills/learned/<x>.md`) are not discovered.
  - `.claude/skills/learned/SKILL.md` would be discovered, as a skill named "learned".
  - `.claude/commands/*.md` "supports the same frontmatter except `name` and `paths`", which includes ``!`cmd` ``.
- **MCP tool calls** reach PreToolUse as `mcp__<server>__<tool>`. No gc guard matches them; auth-guard's `*` only checks authorization.

**What gc protects today:**
- `governance_core/hooks/edit-write-guard.py:80-81`: the self-protected set for non-core agents is `.claude/hooks/` and `.claude/settings{,.local}.json`.
  - These are compared case-sensitively (`:122-123`).
  - `:802-803` makes the rest of `.claude/` writable by any agent: "The rest of .claude/ is writable by the agent working in this repo".
- `governance_core/hooks/scope-guard.py:195-233` covers shell commands with four checks: cross-repo, `--no-verify`, `python -c` writes, shared_state partitions. It does not check `.claude/` targets, although `_guard_common.shell_write_targets` (P-0138) already parses them.
- `governance_core/clauses/art_12_scope_enforcement.md:26-27` names only hooks and settings as execution-mechanism files.
- `governance_core/tools/sync_infra.py:24,206`: `copy-drift` is a WARN, and only for `always_copy_files`.
- Package source: no shipped agent, command or skill has `hooks`, `mcpServers`, `permissionMode`, `allowed-tools` or ``!`cmd` `` (grep 2026-11-19).

**Probe on 0.53.0** (`artifacts/p0140/probe_definition_files.py`, the partitions test fixture). Platform's allow list is `services/platform/`, `.claude/agents/platform-specialist.md` and `.claude/skills/learned/**`.
- Write is ALLOWED for:
  - `.claude/agents/platform-specialist.md`;
  - `.claude/agents/content-specialist.md` (not in its allow list);
  - `.claude/commands/wrap-up.md`;
  - `.claude/skills/learned/SKILL.md`;
  - `services/platform/.claude/skills/x/SKILL.md`.
- Write is BLOCKED for `.claude/settings.local.json` and `.claude/hooks/scope-guard.py`.
- Bash is ALLOWED for all five probes:
  - `echo {} > .claude/settings.local.json`;
  - `sed -i ... .claude/hooks/scope-guard.py`;
  - `cp` onto its own and onto content's role file;
  - `printf x > .claude/skills/learned/SKILL.md`.
- On this machine the user-global session-boundary-guard lists `/.claude/settings.local.json` as a critical path (`~/.claude/hooks/session-boundary-guard.py:90-91`). That catches the settings write, but not the hook rewrite, and consumers elsewhere may not have it.
- A guard script that fails to run exits non-zero but not 2. Claude Code treats that as non-blocking, so a corrupted guard is an open guard.

**deva-vani (read-only, 2026-11-19):**
- `agent-core/agent_rules/{platform,experience,content}.allow.txt` grant each business agent its role file and `.claude/skills/learned/**`; content also has `content-inspiration.md` (P-0066).
- `agent-content/.claude/agents/content-inspiration.md:19-33` starts an inline stdio server: `npx -y @playwright/mcp@0.0.86 ...`.
- No `SKILL.md` and no nested `.claude/` exist in any clone. No other definition file has `hooks`, `mcpServers` or `permissionMode`.
- deva-vani core's interim check (2026-11-19, read-only, platform/experience/content):
  - `.claude/hooks/*.py` matches core in every clone (CRLF-only byte differences; identical git blobs);
  - no tracked or untracked changes under `.claude/`;
  - no `SKILL.md` and no `.mcp.json`.
  - This is the clean baseline before the fix.
- Their mitigations stay prompt-level, not enforced:
  - content-inspiration's role text forbids the `filename` parameter on every tool (`browser_snapshot` takes one too);
  - content runs a post-run `git status`.
  - Whether the interim check joins every core wrap-up, and whether `browser_take_screenshot` stays, are their owner's calls.

## Scope

- New contract `governance_core/contracts/execution_files.md` 1.0.0:
  - the path set;
  - the execution-capable content markers;
  - the config key `execution_file_allow`.
- `governance_core/hooks/_guard_common.py`: `execution_file_kind(rel)`.
- `governance_core/hooks/edit-write-guard.py`: use it in place of `_SELF_PROTECTED_*`; the `.claude/` exemption keeps only non-definition files.
- `governance_core/hooks/scope-guard.py`: a new layer that checks each `shell_write_targets` target.
- `governance_core/tools/check_scope.py`: the branch audit reports a business commit that touches an execution file.
- `governance_core/tools/sync_infra.py`: two FAIL checks:
  - `hook-integrity`: an installed hook differs from the clone's install manifest;
  - `exec-content`: execution-capable content outside `execution_file_allow`, or a `SKILL.md` or nested `.claude/` that core's ref does not have.
- `governance_core/tools/candidate.py`: promote refuses a payload that is an execution file with execution-capable content.
- `governance_core/clauses/art_12_scope_enforcement.md` §2: the full set, citing the contract.
- `docs/core-manual.md`: a new section, plus §15.
- Tests: `governance_core/tools/test_execution_files.py`.
- Version 0.54.0.

## Design & Contract

### Interfaces, I/O & Realization

- **`_guard_common.execution_file_kind(rel: str) -> str | None`**
  - Input: a clone-relative path with `/` separators. It is compared case-insensitively.
  - Output: one of `guard`, `agent`, `command`, `skill`, `mcp`, `nested`, or None:
    - `guard`: `.claude/hooks/**`, `.claude/settings.json`, `.claude/settings.local.json`;
    - `agent`: `.claude/agents/**`;
    - `command`: `.claude/commands/**`;
    - `skill`: any `SKILL.md` under `.claude/skills/`;
    - `mcp`: `.mcp.json`;
    - `nested`: any `.claude/` path segment below the clone root.
  - Realizer: the shared module; all three guards and the audit import it.
- **edit-write-guard** (PreToolUse Edit|Write|MultiEdit|NotebookEdit): a non-core role and a non-None kind -> exit 2, naming the kind and "ask core". This runs before the allow rules.
- **scope-guard** (PreToolUse Bash): each parsed write target with a non-None kind -> exit 2 for a non-core role. Unparsed writes are a residual that detection covers.
- **check_scope branch audit**: a business commit touching an execution file is reported like an out-of-scope file, with the commits.
- **sync_infra** (core, read-only, all clones; run by /wrap-up Step 5):
  - `hook-integrity` FAIL: an installed hook's sha differs from `installed_files.json`.
  - `exec-content` FAIL, in either of two cases:
    - a definition file has frontmatter `hooks`, inline `mcpServers`, `permissionMode` or `allowed-tools`, or a body ``!`cmd` `` (an exclamation mark not preceded by a backtick, followed by a backtick span), and its path is not in config `execution_file_allow`;
    - a `SKILL.md` or nested `.claude/` exists in a business clone.
- **candidate promote** (hub): refuses an envelope whose payload target is an execution file with execution-capable content. Exit non-zero; the reason names the marker.

### Field Dictionary

| field | type | meaning | producer | consumer | constraints / allowed values |
|-------|------|---------|----------|----------|------------------------------|
| kind | str or None | execution-file class of a path | `execution_file_kind` | the guards, check_scope, sync_infra, candidate | guard/agent/command/skill/mcp/nested; new: contracts/execution_files.md |
| execution_file_allow | list[str] in `.governance/config.json` | clone-relative paths whose execution-capable content the owner approved | owner (via core) | sync_infra `exec-content` | optional, default empty; new: contracts/execution_files.md |
| markers | set | execution-capable content | contract | sync_infra, candidate | frontmatter keys hooks, mcpServers (inline), permissionMode, allowed-tools; body ``!`cmd` ``; new: contracts/execution_files.md |

### Flow

- Prevention: business tool call -> edit-write-guard / scope-guard -> `execution_file_kind` -> block with the reason.
- Detection:
  - core /wrap-up Step 5 -> sync_infra -> each clone's hooks vs the install manifest, plus definition-file content vs `execution_file_allow` -> FAIL in the checklist;
  - check_scope -> a business branch commit -> report.
- Supply chain: a consumer candidate -> hub `candidate.py promote` -> marker check -> refuse.

## Non-Goals

- **Guarding MCP tool calls (`mcp__.*`).** Deferred (OQ3).
  - Tool inputs are server-specific and gc cannot parse them generically.
  - Which servers exist is set in files this proposal makes core-only.
  - deva-vani gets advice instead. Playwright's `browser_take_screenshot` `filename` resolves against the workspace root and can overwrite any file in it, including a guard.
- **Writes that interpreters other than the parsed shell forms make** (`node -e`, PowerShell). These are a residual; `hook-integrity` and `exec-content` detect their effect.
- **The hub itself.** It is single-agent, and core is unrestricted.

## Open Questions

- **OQ1 Role files:**
  - (a) core-only (default);
  - (b) a business agent may Edit its own allow-listed role file, but the guard computes the resulting frontmatter and allows only safe keys (name, description, tools, disallowedTools, model, effort, maxTurns, color, skills, memory, background). Shell writes stay blocked.
  - Default (a): simpler and sound. (b) can follow if the requests get frequent.
- **OQ2 `hook-integrity`:** FAIL (default) or WARN. Default FAIL, because a changed guard is an open guard.
- **OQ3 MCP tool calls:** defer (default), or add a config deny list enforced by a `mcp__.*` PreToolUse hook in this proposal.
- **OQ4 Nested `.claude/` in a business agent's own directories:** block all (default); nothing legitimate needs them today.

## Alternatives & Rationale

- **A: Prevention by path, plus detection (chosen).**
  - One predicate serves the guards, the branch audit and the audit.
  - It closes both the Edit/Write and the shell route without parsing YAML out of edit fragments.
- **B: Content checks only (the peer's suggestion a).**
  - It needs the post-edit file for every Edit/MultiEdit.
  - It cannot check a shell write before it runs.
  - It must track Claude Code's frontmatter schema, which keeps growing (17+ fields today).
  - It also leaves `.claude/hooks/**` open to shell writes.
- **C: Detection only (the peer's suggestion b).**
  - Hooks run before the next wrap-up sees them. Kept as the second layer of A.

## Guardrails

- The new block rules are fail-closed: an import failure of `_guard_common` already exits 2.
- Core is unrestricted (`role == "core"` returns first in both guards).
- command-guard and session-boundary-guard are unchanged.
- Publication:
  - commit subjects and release notes describe "more files that define an agent's tools are core-owned", without exploit detail;
  - this proposal stays in shared_state until deva-vani's field check passes and the owner agrees to archive.

## Phases

### Phase 0: Contract

- Deliverables: `contracts/execution_files.md` 1.0.0 (path set, markers, `execution_file_allow`); Art.12 clause §2 text.
- Validation: owner reads the path set.
- Exit criteria: committed.

### Phase 1: Prevention

- Deliverables:
  - `execution_file_kind`;
  - edit-write-guard and scope-guard layers;
  - check_scope branch report;
  - `test_execution_files.py` (every probe row above flips to BLOCKED for a business role and stays ALLOWED for core; flat learned skills and other `.claude/` working files stay writable; case variants are blocked).
- Validation: the new tests fail on 0.53.0 (calibrated with `git show`); full suite; command-guard script suite; upgrade; doctor.
- Exit criteria: committed; /wrap-up.

### Phase 2: Detection and supply chain

- Deliverables:
  - sync_infra `hook-integrity` and `exec-content`;
  - candidate promote refusal;
  - a test that no shipped agent, command or skill carries a marker;
  - core-manual section.
- Validation: tests calibrated as in Phase 1; sync_infra on a fixture with a changed hook and a role file with `hooks` -> FAIL; with the path in `execution_file_allow` -> no FAIL.
- Exit criteria: committed; /wrap-up.

### Phase 3: Release and field check

- Deliverables: with owner confirmation, release 0.54.0 (wheel content check). Tell deva-vani; they add `content-inspiration.md` to `execution_file_allow` on their owner's word.
- Validation at deva-vani:
  1. a business Edit of its role file is blocked;
  2. a business `cp` onto a hook file is blocked;
  3. core's sync_infra is clean after the allow entry.
- Exit criteria: field report; completed; archived after the owner's go-ahead.
- **As-built (2026-11-30).**
  - **Releases.**
    - 0.54.0 was released from fc1d8ee with P-0141 and the drift fix.
    - deva-vani's 0.54.0 preview found the design gap: a business agent's own role file lives only on its branch, so the branch audit rejected it. P-0143 fixed this with per-agent pins and shipped in 0.56.0 (250ca81).
    - It also retired `execution_file_allow`, so the planned `content-inspiration.md` allow entry became a pin.
  - **Field report.** deva-vani core, agent-core-63, upgraded all 4 clones 0.53.0 -> 0.56.0 (their P-0082, master 09fb033). doctor is OK in each clone, and their tools tests show 971 passed, 5 skipped.
    1. A business Edit of its own role file through the clone's edit-write-guard (platform and content) exits 2; the in-scope control exits 0.
    2. A business `cp` onto `.claude/hooks/zz-probe.py` through scope-guard exits 2; the control exits 0; no probe file remains.
    3. Core's sync_infra shows 0 FAIL and 0 WARN after the 4 pins were committed. The branch audits of platform, experience and content show 0 violations.
  - **Reconcile.** `reconcile @ 0b0f54c` covers one commit only. The "in scope, not touched" files (`_guard_common`, both guards, `check_scope`, the Art.12 clause, the tests) changed in e53762c, 28bafb2 and 90e43df. The extra files are STATE, the version, the learned skill and the new tests.

## Approval Criteria

> Each item pairs a plain-language acceptance with ONE discriminating check token
> (`cmd: <exit 0 = pass>` / `agent-rubric: <ref>` / `human-verify: <sentence>`; see
> contracts/proposal_gate_schema.md). An item with no check token is prose, not an
> acceptance signal.

- [ ] Every Field Dictionary entry names its governing `contracts/` file (or is N/A) — human-verify: each row cites contracts/execution_files.md
- [ ] Every user-facing capability / mutation has a named realizer — human-verify: prevention, detection and supply-chain checks each name the hook or tool that performs them
- [ ] All Open Questions are resolved or explicitly deferred — human-verify: the owner has ruled on OQ1-OQ4
- [ ] A business agent cannot write any execution file through Edit/Write or the parsed shell forms, core can, and ordinary `.claude/` working files stay writable — cmd: python -m pytest tools/test_execution_files.py -q
- [ ] The new tests fail on the 0.53.0 guards — human-verify: the calibration run in the Phase 1 as-built notes shows them failing there
- [ ] No regressions — cmd: python -m pytest tools/ maintainer/ -q
- [ ] Installed layer healthy — cmd: governance-core doctor
- [ ] Field check at deva-vani passes steps 1-3 — human-verify: deva-vani's report lists results 1-3
- [ ] Nothing about the gap is published before the release — human-verify: commits and release notes use neutral wording; this proposal is not archived before the field check

## Validation Plan

- Per phase:
  - calibrated tests (fail on 0.53.0, pass after);
  - full suite (`tools/` + `maintainer/`);
  - command-guard script suite;
  - `governance-core upgrade --project-root .`;
  - doctor.
- Rerun `artifacts/p0140/probe_definition_files.py`: every business row reads BLOCKED.
- Phase 3: wheel content check; deva-vani's field check.

## Rollback / Recovery

- **Phase 1:** revert the commit; the guards return to the 0.53.0 rule. No data changes.
- **Phase 2:** remove the two sync_infra checks and the promote check; `execution_file_allow` is optional and ignored by older code.
- **Release:** consumers can pin 0.53.0.

## Risks

- **Blocks a legitimate workflow** (content edits content-inspiration.md). Mitigation: core edits it on request; OQ1 (b) is available later.
- **A path form the predicate misses** (a future Claude Code definition location). Mitigation: the contract is the single list; `exec-content` and `hook-integrity` catch the effect at the next wrap-up.
- **False FAIL in `exec-content`** from prose such as "a `!` command". Mitigation: the injection marker requires `!` not preceded by a backtick; there is a test with the shipped owner-decision-card text.
- **Disclosure.** Covered by the publication guardrail.

## As-built notes

**Phase 0 (2026-11-19).**
- Contract `contracts/execution_files.md` 1.0.0; Art.12 clause §2 and §3; `shared_state_ownership.md` 1.4.0 (branch audit rule, `kind` field).
- Committed locally, not pushed. The contract describes the gap, so nothing is pushed until the release (P-0135 precedent).
- **Path set refined while writing the contract:**
  - `workflow` (`.claude/workflows/**`) added.
  - The `.claude` and `.claude/skills` directories themselves are listed, for shell targets such as `mv x .claude/skills`.
  - A skill directory's contents (`.claude/skills/<d>/**`, `<d>` not `learned`) count as `skill`, so a core-approved skill's scripts are covered too.
  - `learned/` stays writable except `SKILL.md`, because gc's hooks write `learned/.usage.json` there.
- **Markers:** any `mcpServers` key counts, not only inline entries. This is stricter than the design; an owner-approved file is listed in `execution_file_allow`.

**Phase 1 (2026-11-19).**
- `_guard_common`:
  - `execution_file_kind(rel)`: case-insensitive; on Windows it drops trailing dots and spaces;
  - `execution_target_kind(target, root)`: realpath on both sides, so symlinks and short names resolve;
  - `execution_markers(text, kind)`.
- edit-write-guard: the execution check runs before shared_state and the allow rules, and replaces `_SELF_PROTECTED_*`. The `.claude/` exemption now covers only non-execution files.
- scope-guard: Layer 5 checks every parsed write target.
- check_scope: the pre-commit gate gives `EXECUTION_FILE(<kind>)` unless the file is identical to the core ref (merge imports from core pass as before); the branch audit never passes an execution file by the allow rules, and the violation carries `kind`.
- `test_agent_identity.py`: the F8 test now expects "execution file" in place of "self-protection".
- **Tests:** `test_execution_files.py` has 100 tests; `test_check_scope_branch_audit.py` gains 5.
- **Calibration against d9e4256** (0.53.0 guards, `artifacts/p0140/calibrate.py`): 82 of the new tests fail there.
  - Edit/Write: all 22 block cases fail. The 4 hook/settings ones were already blocked; there they fail only on the new message.
  - Shell: all 12 block cases fail.
  - Unit tests fail too: the functions don't exist in 0.53.0.
  - Branch audit: 2 of the 5 new tests fail.
  - These pass on both versions as regression guards: the ordinary-write, read and core cases, and 3 of the 5 branch audit tests.
- Full suite 674 passed; command-guard 42/42; doctor OK. Every row of the original probe now reads BLOCKED.
- **Found while implementing, outside the approved scope (raised with the owner):**
  - edit-write-guard (`:752-757` before this change) exits 0 for any target under the user-level `~/.claude/`.
  - The user-global session-boundary-guard exempts `~/.claude/` except the two settings files.
  - So any agent, in any project, can write `~/.claude/agents/`, `~/.claude/skills/`, `~/.claude/commands/` and `~/.claude/hooks/` (including the boundary guard's own script). User-level agents' hooks run without folder trust (sub-agents doc).

**Phase 1b: user level (2026-11-20).**
- **Owner's ruling: "按默认"** on the decision card. (a) P-0140 also covers user-level execution files, for business agents. (b) Narrowing session-boundary-guard's exemption becomes a separate draft, P-0141, for the owner to review.
- **Scope added beyond the card, same class.** Listing `~/.claude/` on this machine showed three more places Claude Code runs from:
  - `plugins/` (plugin hooks, MCP servers and agents);
  - `shell-snapshots/` (a snapshot is sourced before every Bash command);
  - `session-env/` and `daemon/` (session state).
  - They are kinds `plugin` and `harness` (contract §1.1). The card named agents, commands, workflows, hooks and SKILL.md.
- `_guard_common`:
  - `user_execution_file_kind(rel)` covers the clone kinds under `.claude/`, plus `USER_EXECUTION_TREES`;
  - `execution_target_kind(target, repo_root, home)` checks the clone first, then `home` (default: the user's home);
  - `_norm_parts` is shared by both.
- **edit-write-guard:** the execution check now runs before the exit for `~/.claude/` working files. Memory, plans and logs stay writable.
- **scope-guard:** no logic change. `shell_write_targets` already expanded `~`. `$HOME/...` is not expanded, so it lands under the clone as a `nested` path and is blocked too.
- **Contract:** §1.1 (user level), §2 wording, and three new §7 limits: core and single-agent sessions are not covered (P-0141); the user-level set is a list; there is no detection at user level. It stays at 1.0.0, because it is unreleased.
- **Art.12 clause §2:** one line for the user level.
- **Tests:** `test_execution_files.py` gains 47 (147 in total).
  - Unit: user-level kinds, non-kinds, and an absolute-target case.
  - Write/Edit: 7 user-level paths blocked; memory, plans and the hook log allowed; core allowed.
  - Shell: 6 command forms blocked, plus an absolute path; a memory write allowed.
- **Calibration against d9e4256:** all 21 user-level block tests fail there, and the unit tests fail because the functions don't exist. The 5 allow cases pass on both versions.
- **Validation:** full suite 721 passed; command-guard 42/42; doctor OK; the original probe still reads 12/12 BLOCKED.

**Phase 2: detection and supply chain (2026-11-20).**
- **sync_infra** (`check_hooks`, `check_exec_content`; `_guard_common` loaded by path, as check_scope does):
  - **`hook-integrity`** also FAILs when one of core's hook files is missing. A deleted guard is an open guard, because Claude Code treats a hook that fails to start as non-blocking.
  - **The comparison is recursive,** so the vendored `_gc_auth/` (public key, revocation) is covered.
  - **Skipped:** `__pycache__/` (compiled per clone), and dotfiles other than `.py`. deva-vani's `.direction_check_ts` is hook runtime state and differs per clone.
  - **Deviation: `hook-extra` is FAIL for a `.py` file, WARN otherwise.** The design had WARN for all. A planted `.py` in a hooks folder can shadow a stdlib module that a guard imports after putting its folder on `sys.path`.
  - **Deviation: `exec-content` checks hook entries in both settings files against gc's exact installer form.** The design had "an unmanaged group in settings.local.json", but a forged `"_managed"` tag would pass that. An entry pointing outside the clone stays `foreign-hook-ref` (no double report).
  - **Nested `.claude/`** is reported once as a directory and not walked into.
  - **Bug caught by the tests:** `check_clone`'s existing local `allow` (`permissions.allow`) shadowed the new parameter. It is now `exec_allow`.
- **candidate.py promote:** `--decision promoted` refuses any `.md` payload with a marker (`execution_markers(text, "command")`: frontmatter and injection), for every kind. Nothing is copied or recorded. `--decision rejected` still records.
- **Contract §4** now matches the as-built checks; **§7** adds settings keys other than hooks, and bytecode. **core-manual §18** is new, and §16 points to it.
- **Version 0.54.0** (pyproject + `__init__`). The learned skill `verify-guard-bypass-report-by-probe` step 1 adds "list the live directories".
- **Tests:**
  - `test_sync_infra_check.py` gains 20 (30 in total);
  - `test_candidate_promote_execution.py` is new, with 7 (the CRLF fixture is written as bytes).
- **Calibration against d9e4256** (`artifacts/p0140/calibrate2.py`): 22 of the new tests fail there. The 15 that pass on both versions are the 10 old tests plus 5 regression guards: line endings, runtime state, plain definitions, plain promote, reject.
- **Read-only run at deva-vani** (installed hub tool, `--project-root ../deva-vani/agent-core`): exactly one FAIL, `content-inspiration.md` with `mcpServers`. This is the expected baseline before Phase 3's allow entry. No hook-integrity or extra findings, and every settings hook entry is in gc form.
- **Validation:**
  - full suite 748 passed; command-guard 42/42; boundary-guard 57/57;
  - doctor OK; `governance-core version` 0.54.0;
  - audit_knowledge exit 0; audit_proposals 0/75.

## State Log

- 2026-11-19: draft created by core agent (P-0140)
- 2026-11-19: draft → pending (submit for review) by core
- 2026-11-19: pending → approved (owner: 批准 P-0140 (decision-card defaults: OQ1 role files core-only; OQ2 hook-integrity FAIL; OQ3 MCP tool calls deferred; OQ4 nested .claude blocked; ship as 0.54.0)) by core
- 2026-11-19: approved → in-progress (start Phase 0 (contract)) by core
- 2026-11-30: in-progress → implemented (deva-vani field checks 1-3 passed on 0.56.0 (agent-core-63, their P-0082); role-file gap fixed by P-0143 (250ca81); archive waits for the owner's go-ahead) by core
