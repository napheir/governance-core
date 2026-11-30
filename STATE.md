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

### 2026-11-30 — 发布 0.54.0（P-0140、drift 修复、P-0141）

- owner 说"确认发布"。
- 发布前检查：12 个本地提交的提交信息没有敏感措辞；diff 里没有授权码或密钥（`.governance/auth_code` 仍被 gitignore）。
- 推送 master（f9ed710..d5d582b）。
- GitHub Release v0.54.0 从 fc1d8ee 打 tag（master 已是 0.55.0 开发版），CI release 工作流成功。
- 核对：`gh release list` 显示 v0.54.0 为 Latest；PyPI JSON 显示 latest=0.54.0，有 wheel 和 sdist。
- 已通知 deva-vani core：四个 clone 升级；用户全局守卫本机已装，不要重复复制；他们的 owner 认可后把 `content-inspiration.md` 加进 `execution_file_allow`；做 P-0140 第 3 阶段三项现场检查并回报。
- **消费者现状**（只读查看各 clone 的 config 和 installed_files.json）：三个消费者都是多 agent 项目，P-0140 都适用。
  - deva-vani：4 个 clone，0.53.0。
  - trade-agent：5 个 clone，4 个 0.51.0，`agent-data` 0.23.0。
  - auto-tax-filing：2 个 clone，0.6.0。
- P-0141 的 Current State 曾把 trade、auto-tax 写成单 agent 项目，这是错的，已在提案里更正，结论不变。
- **待办**：
  - trade、auto-tax 升级，由 owner 在各自的 core 会话里跑 `/upgrade`；
  - deva-vani 现场检查回报后，P-0140 complete，P-0140、P-0141 归档（需 owner 同意）；
  - P-0142 第 2 阶段，然后发 0.55.0。

### 2026-11-30 — P-0142 第 1 阶段：批准必须是 owner 的"批准 P-NNNN"（0.55.0，本地提交）

- owner 说"批准 P-0142"，OQ1–OQ5 全部按默认。已通知 deva-vani core：可以把他们的 P-0078 标为 upstreamed，0.55.0 发布后再通知他们。
- **lib**：approve 时检查 `--note` 里有没有本提案编号的批准句，没有就拒绝，不设豁免。批准句从 `.governance/config.json` 的 `proposal_approval_signals` 读，代码里没有默认值。匹配规则：
  - 空格可省；
  - 编号要完全一致；
  - 前面紧挨着文字的不算，比如"不批准"。
- **其他**：
  - skill `/proposal` 与决策卡 skill 写明：只认 owner 本人在本轮写的批准句；转达的不算；不在创建或提交的同一轮批准。
  - 契约 `proposal_gate_schema.md` 升到 1.3.0，core-manual 新增 §20。
  - 新安装默认写入 `["approve {id}"]`。upgrade 不往已有 config 加这一项；缺这一项时 doctor 报 WARN，approve 报错并给出要加的那一行。
  - 本仓库 config 写 `["批准 {id}"]`。版本号 0.55.0。
- **测试**：新增 51 个。对照改动前的代码跑，49 个失败；两边都通过的两个是防护性测试。另有 4 个旧测试改为在 note 里写批准句。
  - 全套 803 个通过，command-guard 42/42，boundary 78/78，doctor 正常，audit 0/76，knowledge 正常，wheel 检查通过。
- **现场检查**：用 CLI approve P-0107，note 写"按你的建议做"和"批准 P-0142"（编号不对），都被拒（exit 1），P-0107 仍是 pending。批准通过的情况没有在 hub 上实跑（那需要 agent 自己写批准句），由单元测试覆盖，第 3 阶段在 deva-vani 实跑。
- **发布注意**：master 已经是 0.55.0。0.54.0 要从 fc1d8ee 打 tag 发布（CI 构建的是 tag 指向的提交）。

### 2026-11-30 — P-0141 第 2 阶段：安装与现场检查通过；起草 P-0142（待批）

- **P-0141 第 2 阶段**：owner 用 `!` 把新守卫复制到 `~/.claude/hooks/`。
  - `cmp` 结果：装好的副本与包源码一致；`derive_session_boundary.py` 本来就一致，不用复制。
  - 现场检查（走装好的用户全局副本），三项都符合预期：
    - 写 `~/.claude/agents/p0141-probe.md` 被拦为 SESSION CRITICAL，原因是 P-0141 那句，文件没有生成；
    - 写记忆放行（顺带更新了记忆 `session-boundary-guard-enforced-from-user-global`：从现在起 agent 不能写这个副本，安装由 owner 用 `! cp`）；
    - `rm -f ~/.claude/cache/repo_health_alarm.json` 放行。
  - P-0141 已按 baafd42 标为 implemented。提案留在 shared_state，等 0.54.0 发布后再归档。
- **P-0142**（待批，在 shared_state）：deva-vani core 转来他们 owner 的请求（他们的 P-0078）：只有 owner 写出"批准 P-NNNN"（编号对得上）才算批准提案。
  - 提案内容：skill 只认这一种说法；lib 在 approve 时检查 `--note`，不设豁免；说法在 `.governance/config.json` 的 `proposal_approval_signals` 里配置；审计事后检查。
  - 默认以 0.55.0 单独发布。
  - 转达不算批准，等 owner 在本会话里批。
  - OQ2 新线索：别的会话发来的消息也会触发 UserPromptSubmit hook（会话记录里标为 `turnOrigin: peer`）。所以以后如果用 hook 记录 owner 原话，必须排除这类消息。已记入 P-0142。
- **待办**：
  - 发布 0.54.0（P-0140、drift 修复、P-0141），需要 owner 确认，发布时推送本地提交；
  - P-0142 审批。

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
