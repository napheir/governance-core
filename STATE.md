# STATE — governance-core

Session-bridge log. `/wrap-up` Step 1 prepends a dated entry under
"Updates in This Session"; `tools/rotate_state.py` archives entries older
than 7 days to `STATE_ARCHIVE.md`; `session-context.py` surfaces recent
entries at SessionStart.

This file is committed (authored governance record). Adopted by P-0068
Phase 3c — single-agent governance-core still needs a session-state bridge,
so the STATE.md capability is provided by the package (the installer seeds
an initial copy; `rotate_state.py` ships in `tools/`).

## 1. Updates in This Session

<!-- Newest entry on top. Format:
### YYYY-MM-DD — <short title>
- 改动摘要 / 涉及文件 / 关键决策 / 测试结果
-->

### 2026-11-25 — P-0141 第 1 阶段：用户级 `~/.claude/` 只放行用户数据（并入 0.54.0，本地提交）

- owner 裁定："1. 等 P-0141 一起。2. 批准 P-0141"。
  - OQ1、OQ2 按默认。
  - OQ3 选备选方案：0.54.0 暂不发布，P-0141 并入，两者一起发，不另升版本。
  - P-0141 已转为 approved，再转 in-progress。
- **session-boundary-guard**（用户全局守卫）：
  - `~/.claude/` 下只放行 `USER_DATA_ALLOW`：`projects/`、`plans/`、`cache/`、`todos/`、`agent-memory/`、`file-history/`、`keybindings.json`、`hook-payload-debug.log`。
  - 其余位置按 critical path 处理，override 也不放行，`~/.claude.json` 和 `.credentials.json` 也加入 critical。
  - 路径两边都先解析再比较，Windows 上不区分大小写。
- **文档**：
  - 契约新增 §1.2（放行清单），§7 改写；
  - Art.12 加一行；
  - 机制说明更新 critical 清单和安装步骤（原来指向一个不存在的安装脚本）；
  - core-manual 新增 §19。
- **测试**：boundary 脚本测试新增 21 个用例（58-78）。对照修复前的守卫跑，15 个拦截用例全部失败，6 个放行用例两边都过。
  - 全套 752 个通过，boundary 78/78，command-guard 42/42，doctor 正常，audit 0/75，knowledge 正常。
  - wheel 检查通过。
- 校准时，旧守卫在 override 下往 `~/.claude/cache/boundary_override_audit.jsonl` 写了 2 条测试记录（目标 `~/.claude.json`、`~/.claude`），两个目标文件本身没有被写。
- **待办**：第 2 阶段由 owner 用 `!` 把新守卫复制到 `~/.claude/hooks/`，我对比并做现场检查；之后发布 0.54.0（需 owner 确认），本地提交随发布一起推送。

### 2026-11-23 — fix：跨 clone drift 提示按 config 找 clone（并入 0.54.0，本地提交）

- deva-vani core 报告：SessionStart 的 `[DRIFT WARN]` 在他们那里从不出现。原因是 `session-context.py` 把 clone 名写死成另一个项目的四个名字。classify：NO_PROPOSAL（一个函数，复现清楚，契约不变）。
- **修法**：
  - clone 列表改为从 `.governance/config.json` 的 `agents[].clone_dir` 取（去掉 core），定位规则与 sync_infra 一致；
  - 缓存改为每个项目一个文件（按路径哈希，同 repo-health 的做法）。原来全机共用一个文件：一个项目的提示会出现在另一个项目里，没有 clone 的项目会一直返回旧提示；
  - 单 agent 项目直接返回，不读写缓存；
  - 去掉了 `.get(k, default)`。
- 同类问题一并改：`/update-skill` 第 4 步的循环、`/audit` 第 2 步也写死了旧名字。现在都从 config 取，并用各 clone 自己的 hook（P-0137）。
- **测试**：新增 4 个，用真实 git clone 跑整个 hook。对照修复前的 hook，3 个失败（业务 clone 不做检查那条两边都过）。全套 752 个通过，command-guard 42/42，boundary 57/57，doctor 正常，audit 0/75。
- **只读验证 deva-vani**：修复后能找到 3 个 clone（原来是 0 个）。他们今天 13:00 已同步，现在不落后，不报警，符合预期。
- 版本仍是 0.54.0（未发布），本修复随 0.54.0 一起发。机器上旧的共用缓存 `~/.claude/cache/drift_check.json` 不再被读，可以删。

### 2026-11-20 — P-0140 第 2 阶段：检测与候选检查（0.54.0，本地提交，未发布）

- **sync_infra**（core 的 `/wrap-up` 第 5 步运行）新增三项检查：
  - `hook-integrity`：业务 clone 的 hooks 目录（含 `_gc_auth/`）与 core 的不一致，或缺文件，报 FAIL；
  - `hook-extra`：多出的 `.py` 报 FAIL，多出的其他文件报 WARN；
  - `exec-content`：定义文件里带执行内容、或 settings 里有不是 gc 安装器写法的 hook，且 owner 没有在 `execution_file_allow` 里认可时，报 FAIL。
- **candidate.py promote**：payload 带执行内容的候选拒绝提升。
- 契约 §4、§7 与实现对齐；core-manual 新增 §18；版本号 0.54.0。
- **与设计的两处偏差**（已记入 P-0140）：
  - 多出的 `.py` 报 FAIL 而不是 WARN；
  - settings 按 gc 的确切写法核对，伪造 `_managed` 标记也能查出。
- **测试**：新增 27 个。对照 0.53.0 的代码跑，22 个失败（说明测到了新行为）。全套 748 个通过，command-guard 42/42，boundary 57/57，doctor 正常。
- **只读检查 deva-vani**：只有 1 个 FAIL，就是预期的 `content-inspiration.md`（带 `mcpServers`），要等第 3 阶段把它加进允许清单。
- **待办**：发布 0.54.0 需要 owner 确认（core-A3），发布时把本地提交一起推送。

### 2026-11-20 — P-0140 第 1b 阶段：用户级目录（本地提交，未推送）；起草 P-0141

- owner 对决策卡说"按默认"，按两部分执行：
  - **P-0140 第 1b 阶段**：业务 agent 同样不能写用户级 `~/.claude/` 下的执行文件；记忆、plans 等用户数据照常可写。
    - 两个守卫共用同一个判定函数，契约加 §1.1。
    - 比决策卡多拦了同类的三处：插件、shell 快照、会话状态。已记入 P-0140，交 owner 知悉。
    - 新增 47 个测试。对照 0.53.0 的代码跑，21 个拦截测试全部失败（说明测到了新行为）。
    - 全套 721 个通过，command-guard 42/42，doctor 正常，原探针 12/12 被拦。
  - **P-0141**（待批，在 shared_state）：收窄用户全局守卫对 `~/.claude/` 的豁免，覆盖本机所有会话，安装需要 owner 用 `!` 执行一次。
- 提交留在本地，到 P-0140 发布时再推送。

### 2026-11-20 — P-0138 现场验证通过；P-0135、P-0136、P-0138 归档

- **P-0138 重放**（deva-vani，0.53.0，新开的 platform 会话）：
  - 结果：platform 先用 `sed -i` 改自己的 todo，再用 Edit 改回。日志多了两行（`via bash`、`via edit`），链完整，之后 platform 没有任何新通知（已确认的也没有）。
  - 起作用的检查在 Edit 这一步：写入时会核对 agent 上次记录的状态。0.52.0 的 sed 不进日志，这次 Edit 会当场报 "actor unknown"。
  - 之后的 SessionStart 什么也没测，因为文件回到了起始状态。这一点是 deva-vani core 指出的，已在 P-0138 里更正。
- **归档**：owner 说"按默认"。三份提案按 152f8a1、e84d887、6618faf 标为 implemented，并归档到 `proposals/_archive/2026/`。归档前做了密钥扫描：没有发现授权码，也没有其他命中。
- 本提交与 P-0140 的提交一起留在本地，到 P-0140 发布时再推送。
- **owner 已决定**（"按默认"）：
  - P-0140 扩展到用户级 `~/.claude/` 下的执行文件（只对业务 agent）；
  - 收窄 session-boundary-guard 对 `~/.claude/` 的豁免，另起 P-0141 草稿给 owner 审。

### 2026-11-19 — P-0140 第 0、1 阶段（本地提交，未推送）

- **第 0 阶段**：新契约 `contracts/execution_files.md` 1.0.0；Art.12 条款第 2、3 款更新；`shared_state_ownership.md` 升到 1.4.0。
- **第 1 阶段**：更多决定 agent 工具和行为的文件改为只许 core 修改。
  - 两个守卫和 check_scope 共用 `_guard_common` 里的同一个判定函数。
  - 新测试 `test_execution_files.py` 100 个，分支审计测试加了 5 个。
  - 对照 0.53.0 的代码跑，82 个新测试失败（说明测到了新行为）。
  - 全套 674 个通过，command-guard 42/42，doctor 正常。
- 这几个提交在发布前都不推送，细节在 P-0140。
- 实施中发现一个超出已批范围的相关问题，已交 owner 决定。

### 2026-11-19 — P-0139 结案归档；P-0140 批准

- **P-0139**：owner 在本会话亲口确认决策卡"好用"。按实施提交 d9e4256 标为 implemented，并归档到 `proposals/_archive/2026/`。对照检查：范围内的文件都改到了，范围外只多了版本号和 STATE。
- **P-0140**：owner 说"批准 P-0140"，按决策卡的默认执行：
  - OQ1：角色文件只许 core 改；
  - OQ2：hook 被改报 FAIL；
  - OQ3：MCP 工具调用这次不处理；
  - OQ4：嵌套的 `.claude/` 一律拦；
  - 以 0.54.0 发布。
- **P-0133**：之前我说"恢复会话时没有出现 [WARN]，所以检查通过"，这是错的。本会话的 PATH 前面没有 `.venv/Scripts`，所以不是用 gchub 启动的；在本会话里手动运行检查，确实会报 WARN。gchub 只定义在 Git Bash 的 `~/.bashrc` 里。

### 2026-11-19 — deva-vani 升到 0.53.0；起草 P-0140（待批）

- deva-vani 四个 clone 都已升到 0.53.0（四个 clone 都有 owner-decision-card 指南）。
- **P-0139 第 2 阶段**：那边的 core 会话转达 owner 的反馈，决策卡"好用"。已记入 P-0139。按本项目规则，转达不算确认，退出条件等 owner 在本会话亲口确认。
- **P-0140**（待批，在 shared_state）：业务 agent 可写的文件中，有些会决定 Claude Code 执行什么。提案把这些文件也归为只有 core 能改。由 deva-vani core 提出，本会话用文档和探针核实。细节在提案里，修复发布前不公开。
- P-0138 的重放还没做：deva-vani 的日志里还没有 `via: bash` 的记录。
- **仍在进行**：
  - P-0138 第 2 阶段（重放）；
  - P-0139 第 2 阶段（owner 确认）；
  - P-0140 审批；
  - P-0133（owner 确认两种启动方式）。

### 2026-11-18 — P-0136 现场验证通过（deva-vani，0.52.0）

- deva-vani 的 core 会话（agent-core-ee）报告第 1–3 步全部通过。我只读核对了他们的文件，结果一致：
  - 第 1 步：两条 info 通知（dea220、b593e0）的 `shown` 各有两个不同的会话 id，都以 `shown-2` 确认。期间两次 resume 没有被多算一次。
  - 第 2 步：content 改自己的 P-0047 被记为 `via edit`，没有产生通知。
  - 第 3 步：11-17 已通过。第 4 步测的是 0.51.2 已撤回的拦截，不再适用。
- deva-vani 现在没有任何未确认的通知。结果已写进 P-0136。
- 已回复他们：owner 看过预览后升级到 0.53.0，然后在新开的 platform 会话里做 P-0138 重放（`sed -i` 再 Edit，预期没有新告警），并反馈 owner 有没有看到决策卡。
- 按 P-0138 的退出条件，重放通过后，P-0135、P-0136、P-0138 一起完成并归档。归档会公开，需要 owner 同意。
- **仍在进行**：P-0138 第 2 阶段（重放）；P-0139 第 2 阶段；P-0133（`gchub -c` 确认）。
