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

### 2026-11-17 — 发布 v0.53.0（P-0139 决策卡）

- **发布**：owner 说"发布 0.53.0"。
  - 推送 951b6a6..d9e4256。
  - GitHub Release v0.53.0（Latest），CI run 44006532167 成功。
  - PyPI 的 simple 索引已有 0.53.0 的 wheel 和 sdist；JSON API 还停在 0.52.1，是 CDN 延迟。
- **通知 deva-vani**（会话 agent-core-14）：按 owner 的要求，请他们在自己的会话里取得 owner 亲口确认，再确认那 7 条误报告警。我这边转达的消息不能算作确认。
  - 他们回复：7 条早已确认，都有 owner 的原话。platform 6 条于 11-16 在 platform 会话里确认；experience 1 条于 11-17 在 core 会话里确认（owner 说"两条 alert 确认 ack"）。
  - 同一句话也确认了 P-0136 第 3 步探针产生的告警 9c47aa。
  - 现在 platform 和 experience 都没有未确认的通知。
- **P-0136 现场验证**：
  - 第 3 步通过：告警写着"before edit:Edit by content; actor unknown"，和预期一致。
  - 第 1、2 步在等两个新开的 content 会话。
- 他们要等 P-0136 现场验证结束，再一次升级到 0.53.0（已包含 0.52.1）；之后我再发 P-0138 的重放步骤。
- **仍在进行**：
  - P-0136 现场验证（deva-vani）；
  - P-0138 第 2 阶段（重放）；
  - P-0139 第 2 阶段（owner 在 deva-vani 看到决策卡）；
  - P-0133（`gchub -c` 确认）。

### 2026-11-17 — 发布 v0.52.1（P-0138）；P-0139 Phase 1：决策卡成为 gc 自带能力（0.53.0，未发布）

- **发布 0.52.1**：owner 说"确认发布"。
  - 推送 b35b5ec..951b6a6。
  - GitHub Release v0.52.1（Latest），CI run 44003631124 成功。
  - PyPI 上 0.52.1 有 wheel 和 sdist。
  - deva-vani 正在 0.52.0 上做 P-0136 现场验证，验证完再升级。
- **P-0138 目录处理**：owner 说"保留"。
- **P-0139**：owner 说"批准"，默认值照卡执行：始终开启、不加配置项；只警告不拦截；加每次提醒；0.53.0。
  - 新增通用 skill `skills/owner-decision-card.md`（theme: universal）。
  - `constitution-reminder.py` 每次提醒加一句，指向这份 skill。
  - `proposal_lib`：
    - 提案模板开头加"决策卡"一节；
    - 新增 `decision_card_adequacy`；
    - submit/approve 时缺卡、仍是占位符或超过 8 行只警告；
    - `--allow-no-card` 可关掉警告。
  - `/proposal`、`/upgrade` 第 4 步、core-manual §6 和 §17 都已更新；合同 `proposal_gate_schema.md` 升到 1.2.0；版本 0.53.0。
  - 测试：新测试 11 个，全套 569 通过，command-guard 42/42，doctor OK，audit_knowledge 健康，wheel 干净。
  - P-0139 自己也加上了"决策卡"一节，检查通过。
- **待办**：0.53.0 发布要 owner 确认；P-0136 现场验证结果在等 deva-vani。

### 2026-11-17 — P-0138 Phase 1：shell 写入也记入日志（0.52.1，未发布）

- **owner 说"批准P-0138"**，三个默认值照卡执行：所有分区目标都记；命令失败也记；版本 0.52.1。
- **改动**：
  - 解析 shell 写入目标的代码从 scope-guard 移到 `_guard_common.shell_write_targets`。拦截和记日志用同一个函数，scope-guard 的行为不变（`test_shared_state_partitions.py` 46 个照过）。
  - `ownership.py`：VIAS 加 `bash`；新增 `shell_targets`；`capture_before` 和 `journal_edit` 处理 Bash。
  - `own-write-capture.py`：Bash 命令里没有 shared_state 目标时，不导入包直接退出。
  - 新 hook `own-write-journal-failure.py`（PostToolUseFailure），已登记为 fail-open importer。
  - manifest：两个 own-write hook 的 matcher 加 Bash，并加入新 hook。
  - 合同 `shared_state_ownership.md` 升到 1.3.0；core-manual §15；版本 0.52.1。
- **核实**：本机 Claude Code 2.1.286 有 PostToolUseFailure 事件，查的是二进制，公开 changelog 里没写。按 settings 文档，不认识这个事件的旧版客户端只跳过这一条。
- **和批准时不同的一处（已请 owner 裁定）**：目标是已存在的目录时（`mv a.md done/`），会记录目录下第一层的文件。更深层的仍然会报警。
- **测试**：新测试 15 个，全套 558 通过，command-guard 42/42，doctor OK（hooks=25、hooks_registered=24），wheel 干净。
- **待办**：owner 确认后发布；然后请 deva-vani 重放这次的现场情形。

### 2026-11-13 — 发布 v0.52.0（P-0137 + 撤回标题提示）

- **发布**：owner 说"发布"。
  - 推送 f73ed4f..e84d887。
  - GitHub Release v0.52.0（Latest），CI run 43353850530 成功。
  - PyPI 上 0.52.0 有 wheel 和 sdist。
- **通知 deva-vani**（会话 agent-core-a2）：请他们升级，然后在 core 跑 `python tools/sync_infra.py` 并回报结果，这是 P-0137 的消费者检查。
  - 发布时只读查看了他们的通知：platform 5 条未确认；experience 1 条未确认、1 条已确认；content 0 条未确认、3 条已确认。
  - owner 说"没有显示了"。
- **P-0133**：owner 用的是 WezTerm 里的 Git Bash，`gchub` 别名就在那里。
  - 这个会话是用普通的 `claude` 恢复的，所以出现了 `[WARN]`。
  - 下次用 `gchub -c` 或 `gchub --resume` 恢复，确认不再出现 `[WARN]`，然后就可以结案。
- **仍在进行**：
  - P-0136：等现场验证第 1–3 步；
  - P-0137 Phase 3：等各消费者跑检查；
  - P-0135：和 P-0136 一起结案。

### 2026-11-13 — 撤回会话标题提示（并入 0.52.0，未发布）

- **现场发现**（deva-vani 升到 0.51.3 后）：
  - ListAgents 里的会话名变成了 "[ALERT 5] platform" 和 "[ALERT 1] experience"。
  - 会话标题同时也是会话之间互发消息的地址，所以 platform 原来的名字 agent-platform-f2 不再能收到消息。
  - alert 数量每变一次，名字就跟着改一次；把 agent 名放在前面也一样会改地址。
- **撤回内容**：
  - 删掉 `notice-title.py`、它在 manifest 和 FAIL_OPEN 里的登记、`ownership.title_update` / `alert_title`，以及 `foreign-change-notice` 里设置标题的代码。
  - 删掉 7 个标题测试，新增 1 个防回归测试：确认没有通知类的 UserPromptSubmit hook，SessionStart 也不设标题。
  - 契约改为 1.2.1，core-manual §15 同步更新。
  - 保留 `notice_title.json` 的忽略规则。
  - upgrade 时会删掉已经装上的 notice-title.py（在 hub 上验证过）。
- **已通知 deva-vani**：
  - 发消息前先用 ListAgents 重新查名字；
  - 已被改掉的标题会一直保留，可以用 /rename 改回来或开新会话；
  - 在 0.51.3 下确认 alert 会再改一次名字。
- **教训**：两次想借 Claude Code 自带的渠道逼 owner 注意，都弄坏了 agent 依赖的东西：输入里会夹着同伴消息，标题又是同伴的地址。以后的提示只能放在没有 agent 依赖的地方，候选有可选的状态栏片段或待办台。
- **测试**：全部 543 个通过，command-guard 42/42，doctor 正常（注册了 23 个 hook）。
