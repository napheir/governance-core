---
title: Scope Enforcement Mechanism (Constitution Article 12 §3 detail)
status: active
created: 2026-05-07
updated: 2026-11-25
owner: core
carrier_class: reference
tags: [governance, scope, security, art12, hooks, boundary]
---

# Scope Enforcement Mechanism — Operational Detail

> **Example content disclaimer**: The specific examples in this document (domain terminology, pipeline names, external API references, stock or asset identifiers, etc.) are drawn from the upstream project where governance-core was first developed. The patterns and principles are project-agnostic; downstream projects should substitute their own domain examples when applying the principles described here.


Originally Constitution Article 12 §第3款 技术执行机制（四层防御）.
Migrated here on 2026-05-07 per `proposals/prefix_cost_optimization.md`
Phase C1 (extraction commit: see git log). The constitution keeps:

- §第1款 Agent Scope 定义
- §第2款 跨仓库写入禁止
- §第3款 简化：四层防御 + 一层会话边界 count + 不可豁免声明 + pointer
  to this file
- §第4款 不可豁免条款
- §第5款 提案流程

This file contains:
- §1 — Two-tier defense semantics (intra-project scope vs session boundary)
- §2 — Intra-project scope defense (4 layers within each clone)
- §3 — Session boundary defense (1 layer at user-global level)
- §4 — Override channel + bootstrap installer notes
- §5 — Cross-references

These remain CONSTITUTIONAL constraints — the inline residue declares the
invariant ("4 layers + 1 boundary"); this file enumerates the
implementation.

---

## 1. Two-tier defense semantics

防御分两层语义：

- **项目内 scope 防御**（3 层 + 配置，前 4 项）保证 5 clone 互不串写——
  即使多 clone 都挂在同一 Claude Code working-directories 列表，agent
  也不能从一个 clone 改另一个 clone 的文件。
- **会话边界防御**（1 层用户全局，第 5 项）保证任何 cwd 启动的 Claude
  session 不能跨项目越界写——即使 agent 跑出本 project 之外想改 ~/.ssh
  或 system 文件也被拒。

两组互补：前者管 intra-project scope（multi-clone monorepo 内部边界），
后者管 extra-project boundary（用户机器上不同 project 之间）。

## 2. 项目内 scope 防御（仓库内）

### Layer 1: Git pre-commit hook

文件：`.git/hooks/pre-commit`

机制：在每 clone 的 `.git/hooks/pre-commit` 安装白名单脚本，commit 时
扫描 staged files 与 `agent_rules/<agent>.allow.txt` 比对，越权文件
拒绝 commit。

豁免：`git commit --no-verify` 一次性绕过（用户授权层）。非 core agent
的 Bash 调用不能用 `--no-verify` / `commit -n` / `core.hooksPath` 绕过
（Layer 2）；即使被绕过，事后的 Layer 6 分支审计也会把这些改动查出来。

### Layer 2: Claude Code PreToolUse hook (Bash)

文件：`.claude/hooks/scope-guard.py`

机制：拦截 Bash 工具调用，越权 → exit code 2 = block。拦截三类：

- 命令字符串中出现其他非 core clone 的路径（跨 clone 路径匹配，不是逐个路径对照 scope）；
- 跳过或改写 commit hook 的写法：`--no-verify`、`commit -n`、`core.hooksPath`，引号内的文字不算；
- `python -c` 中的写文件操作。

shell 的其他写法（重定向、`cp`、`sed -i` 等）不在这一层判断 scope，交给 Layer 3 和 Layer 6。

### Layer 6: 分支审计（事后检测，P-0135）

文件：`tools/check_scope.py --audit-branch`

机制：core 在自己的仓库里把业务 clone 当前检出的提交拉取到 `refs/gc-audit/<agent>`，
检查它与 core ref 的 merge-base 以来的全部净改动（含 merge 时的冲突解决）。
允许规则来自 `git show <core ref>:agent_rules/<agent>.allow.txt`。
一个改动通过的条件是以下三者之一：在允许规则内；内容是 core 历史里的某个版本；
随 core 一起删除。其余改动都会报出，附相关提交和文件属主。
`/sync-repos`、`/audit`、`/publish-knowledge` 都会执行它。
被审计的 agent 无法改动 core 的 ref 和规则，所以绕过事前拦截的改动一定会在这里被查出。

### Layer 3: Claude Code PreToolUse hook (Edit/Write)

文件：`.claude/hooks/edit-write-guard.py`

机制：拦截 Edit/Write 工具调用，scope 检查 + 多层 entry-point 检查
（L1 path scope, L2 size, L3 knowledge entry-point, L4 secrets,
L5 constitution entry-point）。越权 → exit code 2 = block。

### Layer 4: settings.local.json

文件：`.claude/settings.local.json`

机制：在 hooks.PreToolUse 注册 scope-guard.py / edit-write-guard.py /
data-source-guard.py / sensi-guard.py 等，确保 Claude Code 每次工具
调用前运行 hook。

## 3. 会话边界防御（用户全局）

### Layer 5: Session-boundary guard hook

文件：`~/.claude/hooks/session-boundary-guard.py`（用户全局，非 project repo）

注册：`~/.claude/settings.json` 的 PreToolUse（用户全局 hook）

机制：每个 Claude session 启动时按 `derive_session_boundary.py` 三规则
探测会话边界：
1. **声明式 `projectRoot`** — `<cwd>/.claude/settings.json` 的
   `projectRoot` 字段（trade-agent 在 5 clone 各自声明 `projectRoot: "../"`，
   把边界扩展到 `<install-root>/` 覆盖全部 clone）
2. **git toplevel** — 走 `git rev-parse --show-toplevel`
3. **cwd** — fallback to current working directory

所有 Bash/Edit/Write 工具的目标路径若在边界外则 default-deny。

### 关键路径（critical paths，永不豁免）

即使一次性 override 也不豁免：
- `~/.ssh/`
- `~/.aws/`
- `/Windows/`
- `~/.claude/settings.json` 自身
- `~/.claude/settings.local.json`
- `~/.claude.json`、`~/.claude/.credentials.json`
- `~/.claude/` 下用户数据以外的一切（P-0141）：agents、commands、skills、hooks、plugins、shell 快照、`CLAUDE.md`、output styles 等
- 其他 vendor 内置敏感路径

`CLAUDE_BOUNDARY_OVERRIDE=1` 不能解锁这层（hard-block layer）。

`~/.claude/` 不在任何项目边界内，所以 Claude Code 工具正常写入的用户数据不论边界一律放行：`projects/`（记忆与会话记录）、`plans/`、`cache/`、`todos/`、`agent-memory/`、`file-history/`、`keybindings.json`、`hook-payload-debug.log`（守卫里的 `USER_DATA_ALLOW`，契约见 `contracts/execution_files.md` §1.2）。清单是 default-deny：Claude Code 以后新增的位置在列入之前一律被拦。

## 4. Override channel + bootstrap

### One-shot override

环境变量：`CLAUDE_BOUNDARY_OVERRIDE=1`

约束：
- **必须 inherited from parent shell**（hook 从 sibling 进程注入的不识别）
- 不能解锁 critical paths（见 §3）

审计：用法写入 `~/.claude/cache/boundary_override_audit.jsonl`，每次
override 留痕（时间、命令、目标路径）。

### 安装与更新

用户全局副本由 user 自己安装：把项目里已安装的 `tools/session-boundary-guard.py` 和
`tools/derive_session_boundary.py` 复制到 `~/.claude/hooks/`。可以在终端里做，也可以在
Claude Code 里加 `!` 前缀做，例如在项目根目录运行：

```bash
cp tools/session-boundary-guard.py tools/derive_session_boundary.py ~/.claude/hooks/
cmp tools/session-boundary-guard.py ~/.claude/hooks/session-boundary-guard.py && echo same
```

agent 不能代做：`~/.claude/hooks/` 是用户级配置，守卫会拦（P-0141）。
`governance-core upgrade` 只更新项目里的副本，不碰这份；升级后如果守卫有变化，要再复制一次。

## 5. Cross-references

- Constitution 第十二条 §第3款 (slim residue + pointer to this file)
- Constitution 第十二条 §第4款 不可豁免条款 (本条修改 + scope 扩展 + 弱化机制都需人工审批)
- `proposals/project_boundary_guard_for_extra_project_writes.md` (v2,
  approved 2026-05-01)
- `agent_rules/<agent>.allow.txt` (Layer 1+2+3 实际白名单)
- `tools/check_scope.py` (Layer 1 实现，pre-commit 调用)
- `proposals/prefix_cost_optimization.md` §4.2 / audit §2.2 (extraction rationale)
