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

### 2026-11-30 — P-0143 第 1 阶段：core 按哈希登记业务 agent 的执行文件（0.56.0，本地提交）

- owner 说"批准 P-0143"，OQ1–OQ4 全部按默认。已通知 deva-vani core。
- **`_guard_common`**：新增 `execution_file_pins` 和 `pinned_blob`。
  - 可登记的种类只有 agent、command、skill、workflow、mcp；hooks、settings 和嵌套 `.claude/` 不能登记。
  - 路径不区分大小写；git blob id 必须是小写十六进制。
- **check_scope**：
  - 提交检查和分支审计都从 core ref 已提交的 config 读登记表，业务分支无法给自己登记。
  - 暂存或分支上的 blob 等于这个 agent 的登记值就放行。
  - 登记表格式不对时，审计 exit 2，提交检查 exit 1。
- **sync_infra**：
  - 新增 `pin-mismatch` FAIL：登记过的文件不见了，或内容变了。
  - `execution_file_allow` 停用，只报一条 `allow-retired` WARN。
  - 另加 `pins-uncommitted` WARN：登记表还没提交到 core 的 HEAD，或和已提交的不一致。
- **文档**：契约 `execution_files.md` 升到 1.1.0；core-manual §18 写了登记流程；版本号 0.56.0。
- **测试**：
  - 新增 `test_execution_file_pins.py` 29 个；`test_sync_infra_check.py` 改写并扩充到 42 个。
  - 校准：pins 测试在 HEAD 上 23/29 失败，通过的 6 个是"不该放行"的防护测试；sync_infra 测试 21/42 失败，通过的 21 个是没改动的旧测试。
  - 全套 858 个通过，command-guard 42/42，boundary 78/78，doctor 正常，audit 0/77，knowledge 正常，wheel 检查通过。
- **只读回放**（在 `artifacts/` 下建临时 clone，用完已删，源仓库没有任何改动）：
  - deva-vani：加登记前正好是他们报告的 4 个角色文件违规；加登记后三个分支全部干净。
  - trade：回放跑不起来，原因是 trade 把 `.governance/config.json` gitignore 了（`.gitignore:27`），core ref 上没有 config，登记永远不会生效。所以加了 `pins-uncommitted` 提示，契约也写明了。
  - trade 有两条路：把 config 纳入 git（P-0132 之后 config 里已经没有密钥），或者像它另外 7 个角色文件一样，把 `data-specialist.md` 放进 master。这要 owner 在 trade 的会话里决定。

### 2026-11-30 — 发布 0.55.0（P-0142）；起草 P-0143（角色文件登记，待批）

- owner 说"确认发布"。
  - 推送 00c0b7f。GitHub Release v0.55.0 从 master 打 tag，CI 成功。
  - 核对：v0.55.0 为 Latest；PyPI latest=0.55.0，有 wheel 和 sdist。
  - release notes 里写了一个"已知问题"（从 0.54.0 起就有）：业务 agent 自己的角色文件过不了分支审计。
- **这个问题是 deva-vani core 预览 0.54.0 时发现的**（只读预览，他们的升级在等我们）。
  - P-0140 规定执行文件只许 core 改，却没说业务 agent 自己的角色文件放在哪里才算 core 的内容。分支审计只认 core 历史里出现过的版本，而这些文件只在各自的业务分支上。
  - 受影响的项目（只读查看各分支）：
    - deva-vani 4 个文件（其中 `content-inspiration.md` 带 Playwright MCP）；
    - trade 1 个（`feature/data-analysis` 上的 `data-specialist.md`，其余角色文件都在 master 上）；
    - auto-tax 不受影响。
- **P-0143**（待批，在 shared_state，关联 P-0140）：core 在 config 的 `execution_file_pins` 里按 agent、路径和 git blob 哈希登记。登记过、且内容一致的文件，在提交检查、分支审计和 sync_infra 里放行，只限这个 agent 的 clone；内容不一致报 `pin-mismatch`。
  - 默认：废掉 `execution_file_allow`；hooks 和 settings 不能登记；auto-tax 现在升 0.55.0，deva-vani 和 trade 等 0.56.0。
  - 已告诉 deva-vani：继续等升级，不要把文件放进 master，也不要加 `execution_file_allow`。
- 他们核对了另外 4 个快速批准：P-0026、P-0050、P-0055 是 owner 真写了"批准 P-NNNN"；P-0041 是对决策卡的真实回复，按旧规则算数，不再追查。

### 2026-11-30 — P-0142 第 2 阶段：审计 Check 23（0.55.0，本地提交）

- owner："等 0.55.0 一起升，继续做第 2 阶段"。trade、auto-tax 不升 0.54.0，等 0.55.0 一次升完。
- **Check 23**（只报 WARN）：从 2026-11-30 起的批准（更早的不追查）。
  - (a) 在途和已归档提案 State Log 里的 `pending → approved` 行，要带本提案编号的批准句；用的是和 approve 门同一个判定函数。config 缺这一项时只报一条 WARN。
  - (b) 只在多 agent 项目里查：从 shared_state 日志里找出提交后 120 秒内就批准的提案。
- **测试**：新增 14 个。在 HEAD 上测试文件收集阶段就失败。另做了一个对照（HEAD 加上常量和一个什么都不报的空检查）：7 个该报 WARN 的测试失败，7 个检查不误报的测试通过。
  - 全套 817 个通过，command-guard 42/42，boundary 78/78，doctor 正常，hub audit 0/76 无 WARN，knowledge 正常，wheel 检查通过。
- **文档**：契约 §4 补 Check 23（仍是 1.3.0，还没发布）；core-manual §20；`/proposal` 加一句。
- **只读回放 deva-vani 的真实日志**（临时放宽截止日期；他们的工作区前后无改动）：
  - P-0070 到 P-0077 全部被标出，都是提交后 0–1 秒就批准；
  - 另标出 P-0026、P-0041、P-0050、P-0055（58–115 秒），可能是 owner 很快回复的，交他们核对。
- 之前有一条命令误写了 `cd` 进 deva-vani，被边界守卫拦下，什么都没执行，已改用 `git -C`。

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
