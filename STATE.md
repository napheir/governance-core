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

### 2026-11-30 — deva-vani 现场检查通过，P-0140 完成；Check 23 截止日期修正（0.56.1，本地提交）

- **deva-vani 已升到 0.56.0**（他们的 P-0082，master 09fb033）：
  - 4 个 clone 的 doctor 正常，他们的测试 971 个通过、5 个跳过；
  - config 里登记了 4 个角色文件，批准句是 `["批准 {id}", "approve {id}", "agree {id}"]`。
- **现场检查**：
  - P-0140 三项全部通过：业务 agent 改自己的角色文件被拦（exit 2）；往 hooks 目录 cp 文件被拦（exit 2）；sync_infra 0 FAIL 0 WARN，三个业务分支的审计都没有违规。
  - P-0142 两半都通过：不带批准句的被拒；之后 owner 在下一轮写了"……批准 P-0083"，夹在长消息中间也能识别，approve 通过（scratch P-0083）。
  - 他们的 P-0078 已标为 upstreamed，指向 hub 的 P-0142；他们 core 的 P-0081 回链。P-0142 的退出条件已全部满足。
- **P-0140** 按 0b0f54c 标为 implemented；归档要等 owner 同意。
- **Check 23 的 bug**：截止日期定成了 2026-11-30 当天，可是 content 的 P-0072 到 P-0077 是当天、在他们升级之前批的，结果报了 12 条 WARN，违背了"不追查旧批准"的设计。
  - 截止日期改为 2026-12-01；"提交后很快就批准"的 WARN 文字补一句"也可能是 owner 很快回复"。
  - 新增 1 个测试，改了 1 个测试；对照 HEAD，正好这两个失败。
  - 只读跑 deva-vani 的真实数据：WARN 从 13 条变成 0 条。
  - 版本号 0.56.1。
  - 验证：全套 859 个通过，command-guard 42/42，boundary 78/78，doctor 正常，knowledge 正常，wheel 检查通过。发布要等 owner 确认。
- **待 owner 决定**：120 秒的阈值会把 owner 很快的真实回复也报成 WARN（真实回复 58–115 秒；同一轮批准都在 0–1 秒）。建议改成 30 秒（改的是 owner 批过的 OQ5）。

### 2026-11-30 — 发布 0.56.0（P-0143，含 P-0142）

- owner 说"确认发布"。
- 推送 250ca81。GitHub Release v0.56.0 从 master 打 tag，CI 成功（publish-pypi 17 秒）。
- 核对：v0.56.0 为 Latest；PyPI 的 `/pypi/governance-core/0.56.0/json` 有 wheel 和 sdist（总览接口当时还显示 0.55.0，是缓存延迟）。
- 已通知 deva-vani core 升级步骤：
  - 4 个 clone 直接升 0.56.0；
  - owner 审角色文件后，core 登记 4 个文件，提交并 `/sync-repos`；
  - 加 `proposal_approval_signals`；
  - 回报 sync_infra、分支审计、P-0140 和 P-0142 的现场检查结果。
- trade、auto-tax 等 owner 在各自会话里升级。owner 已接受的默认：auto-tax 直接升 0.56.0；trade 把 `data-specialist.md` 放进 master。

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
