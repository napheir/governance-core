---
clause_id: art_12_scope_enforcement
clause_class: constitution-clause
extracted_from: agent-core CLAUDE.md (9f31024b)
source_constitution: constitution/total.md
generic_status: generic
phase_2_action: ready-to-use
---

## 第十二条：跨 Agent 协作与 Scope 执行


### 第1款 Agent Scope 定义

每个 agent 的可修改文件范围由 `agent_rules/{agent}.allow.txt` 定义。
Scope 外的文件对 agent 为**只读**（可通过 Read/Grep/Glob 访问，但不得通过 Write/Edit/Bash 修改）。

### 第2款 跨仓库写入禁止

当多个仓库作为 Claude Code 的 working directories 挂载时：
- **每个 agent 只能修改其启动 clone 内的文件**：从 `agent-<x>/` 启动的业务 agent 不得修改任何兄弟 clone
  （其他 `agent-*/`，含 `agent-core/`）中的文件
- 唯一例外：core agent 从 `agent-core/` 工作目录启动时，可按需修改所有仓库
- **agent 身份**由其 clone 目录对照 `.governance/config.json` 的 `agents[].clone_dir` 确定，与检出的分支无关；
  身份无法解析时，写操作一律拦截（P-0129）
- 非 core agent 不得修改**执行文件**，即决定 Claude Code 为它执行什么的文件。用 Edit/Write 或 shell 写都不行，允许清单也放行不了。这些文件包括：
  - 自身的守卫与接线：`.claude/hooks/**`、`.claude/settings.json`、`.claude/settings.local.json`；
  - Claude Code 会加载并可能执行的定义：`.claude/agents/**`、`.claude/commands/**`、`.claude/workflows/**`、任何 `SKILL.md`、`.mcp.json`、嵌套的 `.claude/` 目录；
  - 用户级 `~/.claude/` 下的同类文件，以及那里的插件和 Claude Code 自己的 shell 与会话状态。`~/.claude/` 下的其余文件（如项目记忆）照常可写。

  完整清单、检测和例外配置见 `contracts/execution_files.md`（P-0140）。业务 agent 的角色文件由 core 代改。

### 第3款 技术执行机制（四层 + 一层）

防御分两层语义：

- **项目内 scope 防御**保证各 clone 互不串写，分为事前拦截和事后检测（P-0135）：
  - **事前拦截**：
    - Layer 1 git pre-commit / pre-merge-commit hook；
    - Layer 2 Bash PreToolUse hook（`scope-guard.py`，另外拦截 `--no-verify` / `commit -n` / `core.hooksPath`）；
    - Layer 3 Edit/Write PreToolUse hook（`edit-write-guard.py`）；
    - Layer 4 settings.local.json hook 注册。
  - **事后检测**：Layer 6 由 core 运行的分支审计（`check_scope.py --audit-branch`）。允许规则取自 core ref，审计在 core 仓库内进行，被审计的 agent 无法影响结果。
  - 所有 agent 以同一个 OS 用户运行，本地 hook 拦不住执意写文件的进程。因此本条的保证是：常规路径事前拦截，绕过者必被查出并通知受影响的 agent。
    shared_state 的分区与通知见 `contracts/shared_state_ownership.md`。
  - 执行文件另有一道检测：core 的 `/wrap-up` 运行 `sync_infra`，发现守卫被改、或定义文件带执行内容而未经 owner 认可时报 FAIL（`contracts/execution_files.md` §4）。
- **会话边界防御**（1 层用户全局）保证任何 cwd 启动的 Claude session
  不能跨项目越界写：Layer 5 session-boundary-guard hook
  (`~/.claude/hooks/`)，default-deny 边界外路径，critical paths
  （`~/.ssh/`、`~/.aws/` 等）永不豁免。
  - `~/.claude/` 下只放行用户数据（项目记忆、plans、cache 等，`contracts/execution_files.md` §1.2）；其余用户级配置和 `~/.claude.json` 按 critical path 处理，任何会话都不能写，由 owner 用 `!` 修改（P-0141）。

两组互补——前者管 intra-project scope，后者管 extra-project boundary。

逐层 hook 文件路径 / 边界探测三规则 / override 通道
（`CLAUDE_BOUNDARY_OVERRIDE=1`）/ critical paths 清单 / bootstrap installer
执行约束详见 `knowledge/governance/scope-enforcement-mechanism.md`。

决策依据见 `proposals/project_boundary_guard_for_extra_project_writes.md`
（v2，approved 2026-05-01）+
`knowledge/decisions/adr-session-boundary-guard.md`。

### 第4款 不可豁免条款

以下规则即使在宪法修正案流程中也不得被豁免：
- **本条（第十二条）的修改**必须通过 `proposals/` 提案流程，经人工审批后由 core agent 执行
- **agent 不得自行扩大其 scope**（修改 `agent_rules/*.allow.txt` 中自身的条目）
- **技术执行机制（第3款）的移除或弱化**必须经人工审批

### 第5款 提案流程

任何需要跨 scope 修改的需求，必须：
1. 在发起仓库的 `proposals/` 目录创建提案文件（.md 格式）
2. 提案包含：问题描述、修改方案、影响分析、验证步骤
3. 等待人工审批
4. 由有权限的 agent（通常是 core agent）执行修改

---
