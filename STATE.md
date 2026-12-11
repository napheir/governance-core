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

### 2026-12-11 — P-0146 第 1 阶段：落后提示和未推送提示（0.59.0，本地提交）

- deva-vani 在 #152 确认两个方法都能对上（第 0 阶段退出）：
  - `behind()` 走一个只返回计数器的新接口，有自己的短超时、不重发；他们自己的推送会扣掉，不会显示"落后 1"；
  - `unpublished()` 用每台电脑一份的基线在本地比较。
- 实现：
  - `shared_sync.behind_note()` 和 `unpublished_note()`：没有后端、没有该方法、返回 0 或 None、抛异常时，都不显示；
  - `proposal_lib` 的 `list`、`show`，`notices.py list`，`session-context.py` 显示落后提示；
  - 新增 `hooks/sync-status.py`（UserPromptSubmit），每轮显示未推送提示，已登记到 manifest 和 `FAIL_OPEN_GC_IMPORTERS`；
  - doctor 两项都以 WARN 显示。
- 测试：新增 15 个，全套 952 通过；maintainer 5、command-guard 42/42、边界守卫 85/85、导入审计 14/14。
  - 校准：后端报落后 3 时，HEAD 的 `list` 不显示，新代码显示。
  - wheel 里有新 hook 和它的 manifest 条目。
- OQ3（rev 56）：可能是钩子推送失败（只写到 stderr），也可能根本没尝试推送（PreToolUse 没有记录到那次写入）。他们的服务器当时不记被拒的推送，事后无法确定。从 0.59.0 起，两种情况都会显示未推送提示。
- 手册 §22 已补；版本 0.59.0。
- **待办**：发布 0.59.0 要 owner 确认；第 2 阶段等 deva-vani 实地核对。

### 2026-12-11 — P-0146 获批；第 0 阶段：同步契约 1.1.0

- owner："批准 P-0146"（三个待定问题按默认）。已转为 approved，再转为 in-progress。
- `contracts/shared_state_sync.md` 1.1.0：
  - §2 新增两个可选方法 `behind()` 和 `unpublished()`，都按整台电脑回答；抛异常视同 None；
  - §3 新增调用点：读命令和会话启动的提案列表调 `behind()`，每轮对话调 `unpublished()`，doctor 两个都调；
  - 已知限制里补上"读命令不拉取"一条。
- 推到 master 后在 #152 发给 deva-vani，请他们对照后端核对，确认后才进入第 1 阶段写代码。
- core-manual §22 第一行还写着契约 1.0.0，第 1 阶段一并改。

### 2026-12-11 — #152：P-0146 起草并提交评审

- owner："接#152，按你的建议来做"。
- P-0146 的设计：
  - 同步契约 1.1.0 加两个可选的后端方法：`behind()` 只问存储现在第几版、不下载；`unpublished()` 只查本机、不联网。后端不实现就和现在一样。
  - `behind()` 落后时，proposal_lib 的 `list`、`show`，`notices.py list`，以及会话启动的提案列表都显示一行。
  - `unpublished()` 有内容时，新增的 UserPromptSubmit hook `sync-status.py` 每轮显示一行，doctor 两项都报。
  - 替 owner 定的：没推上去的编辑由后端报，不由 gc 在 clone 里另记，因为同一台电脑上的几个 clone 共用一份副本；先出契约，再写代码。
  - OQ3：查清 rev 56 那次编辑为什么没推，放在第 1 阶段做。
- 提交前各检查命令都试跑过（runtime import audit 是脚本式测试，命令已改对）；audit 0/80。
- #152 已回复计划（issuecomment-7617700937）。
- **待办**：owner 批准 P-0146 后，先在 #152 发契约草稿。

### 2026-12-10 — P-0145 第 3 阶段：deva-vani 实地测试通过；同步契约 1.0.2（本地提交）

- deva-vani 在 #151 报告第 6、7 步完成（0.58.0，两台电脑都已打开同步）：
  - 各人在自己的电脑上为自己的 agent 建、批、实施、归档提案（dv-1：P-0093 等；dv-2：P-0094）；
  - 同时建的两份提案拿到相邻的编号（存储 rev 46、47），没有重号；
  - dv-1 试批 core 的 P-0094 被拒（exit 1），什么都没写；
  - 两台电脑 audit 都是 0/98 失败，doctor 都打出 person 和同步后端。
  第 3 阶段的退出条件满足，中间过渡用的说明作废。
- 他们提了两点，都写进 `shared_state_sync.md` 1.0.2：
  1. `pull` 代为发布的遗留编辑被记在当时正在运行的操作名下。契约现在规定要记成原来那次编辑的。
  2. 释放锁失败时不能抛错，靠租期自然释放。他们的后端本来就是这样做的，已读代码核实。
- core-manual §22 加了一段：线路慢或丢包时，后端该怎么设计（他们的线路丢包 30–40%）。
- 0.58.1 的发布说明已更新。下一步请 owner 确认发布 0.58.1，并同意归档 P-0145。

### 2026-12-09 — 归档 P-0140、P-0141、P-0142；知会 deva-vani core 切换顺序

- owner 同意归档。三个都是 implemented，修复早已随 0.54.0、0.55.0 发布，所以 P-0140 和 P-0141 "发布前不归档"的条件已经满足。
  - 归档前查过：没有个人账号、授权码或网络地址。
  - 归档后 audit 0/79。
- owner 让我知会本机的 deva-vani core 会话：通过会话消息转达了切换顺序（"关掉所有会话"放在撤只读之前），并注明只是转达，不构成批准。
- 本地提交，随 0.58.1 一起推送。

### 2026-12-09 — 核对 deva-vani #5 的同步切换步骤；同步契约去掉两处行尾空格（本地提交）

- owner 让处理 deva-vani 的 #5。最新两条是 Mac 上的 core 写给旧电脑（本机）的同步切换步骤，由本机的 deva-vani core 会话和 owner 执行，gc 不代做。
- 只读核对：
  - 从本机访问对方的存储服务，返回 200，所以第 1 步能通；
  - agent-core 在 19a7b7b，config 里还没有 `shared_state_sync`。
- 步骤符合契约：保留 `state_seen.json`，日志解释得了的改动只出 info 提醒。
  - "关掉所有会话"只需要放在撤只读（第 4 步）之前。
  - 先趁只读期间让各 clone 都拿到同步配置，再撤只读、跑 `init`，这样不会有不带同步的 clone 写到可写的副本。
- 他们合并时，`git diff --check` 报出 gc 的 `contracts/shared_state_sync.md` 第 47、74 行只有空格。已改成空行，内容不变，契约版本不动，随 0.58.1 发布。包里其他文件没有行尾空格。

### 2026-12-09 — 吊销 deva-vani 的两份旧码；本机守卫重装已核实

- #151：两台机器的八个 clone 都已换上带 holder 的新码。对方请求吊销两份旧码（都没有 holder），owner 同意。
  - 吊销前核对：Mac 旧码的指纹与留存的码算出来的一致；本机四个 clone 用的都是新码；两份新码都不在吊销范围内。
  - `revoke_consumer.py` 按码吊销两条（`dc2c618a…`、`f142af01…`），consumer 本身仍然有效。核对 feed：两份旧码判为已吊销，两份新码有效，consumer 整体没有被吊销。
  - 只推送这一个提交。为了不把尚未发布的 0.58.1 修复一起推上去，先把修复停到一个分支、把 master 退回 origin/master。这一步触发了 repo-health 警报，由 owner 清除。之后修复用 cherry-pick 放回本地 master 顶上（sha 会变，仍不推送）。
- 本机用户级守卫已由 owner 重装：两个文件与包源 cmp 一致；实测写桌面被拦（BLOCKED，不是 FATAL）。P-0144 第 1 阶段的收尾条件全部满足。
- owner 后续确认（同日）：
  - deva-vani 的治理权给 dv-2 是本意；
  - `artifacts/` 里的三份 .code 已删，码现在只存在于各 clone 的 gitignored `.governance/auth_code` 中。
- **待办**：0.58.1 等 P-0145 全部完成后一起发布。

### 2026-12-08 — #151 多人多机协同：P-0145 起草并提交评审

- 起因：hub issue #151。一个多 agent 消费者现在有两个人、两台机器（macOS + Windows），shared_state 只有一份、只有一台机器能写。对方提议在一台常开主机上跑服务，并按人分角色。
- owner 的决定：
  1. **按授权码认人，不做复杂方案**：每人手上本来就有自己的授权码。签发时写进 `holder` 名字，项目配置 `people` 写明每人负责哪些 agent、有没有治理权。
  2. **分开做**：gc 只做必须改 gc 文件的部分，即认人、批准时核对角色、记录带上人名、同步接口。服务器后端由消费者在自己仓库另开提案来做。
  3. **不做**守卫端到端检查（deva-vani 的建议 1）。Check 12 并进 P-0145 第 1 阶段：撤掉，换成按人核对批准角色的 Check 24。
- P-0145 设计要点：
  - 本机文件夹仍是工作副本（agent 直接 Edit 提案正文）。gc 在每次 lib 修改、Edit/Write 记日志、SessionStart 时调用配置里的同步模块：`pull`、`lock`、`push`。
  - 不配同步模块就是现在的行为；gc 不自带任何远程后端。
  - 第一版设计（SSH 签名密钥 + gc 自带 git 存储）已按 owner 意见撤下。
- 草稿过了提交前各项格式检查，已提交（pending），audit 0/79。
- #151 的回复草稿在 `artifacts/p0145/issue_151_reply.md`，等 owner 同意后再发。
- **待办**：owner 评审并批准 P-0145；发 #151 回复；第 0 阶段先出契约，发给消费者确认能对上。

### 2026-12-08 — P-0144 第 2 阶段：§21 按 Mac 的实际过程补全；deva-vani 的两条建议

- deva-vani 新成员的答复已经齐了（同伴报告）。
  - runbook 第 1–6 节没有报错；doctor 只多了第一次运行时的 revocation feed 提示。
  - 通用的部分补进了 core-manual §21：
    - 第 0 步：`gh auth login --web` + `gh auth setup-git`；
    - Python 从哪来；底层 Python 被删或被换后要重建 venv；
    - 授权码文件放在仓库外、权限 600，用 `"$(cat ...)"` 传入；
    - shared_state 按原字节拷贝，用 sha256 清单核对；
    - 第一次跑 doctor 时的 revocation 提示；
    - 哪些拦截属于正常现象。
  - node 和 corepack 是他们项目自己的需要，没写。只改了文档，随下次发布带出；推到 master 后他们可以直接复核。
- 两条建议，都超出 P-0144 的范围，交 owner 决定：
  1. **守卫的端到端检查**。venv 的底层 Python 消失时，settings.json 里写的绝对路径守卫命令会以非 2 退出，什么都不拦，而 doctor 不检查这条命令。建议新开一个提案：doctor 和 SessionStart 用实际配置的守卫命令跑一次关键路径写入探测，必须看到 exit 2，同时核对两个守卫文件和项目副本是否一致。
  2. **Check 12**（`audit_proposals`）。它拿 git 作者邮箱的前缀和 agent 名比较；gc 模型里所有 clone 用同一个人的 git 身份，永远比不上，只靠包里写死的 hub owner handle 保持安静（违反第四条）。deva-vani 新成员的每次归档都会报 WARN。归档归属在写入时已由 `archive_proposal` 强制检查（P-0057/P-0135）。建议撤掉。

### 2026-12-08 — 发布 0.57.0（P-0144 第 2 阶段）

- owner 说"确认发布"。
- 发布前：fetch 后远端没有新提交；doctor 正常，打出 `hook interpreter: python -> ...\.venv\Scripts\python.EXE (governance_core 0.57.0)`。
- 推送 4b201ba，打 tag v0.57.0，CI 成功。核对：v0.57.0 为 Latest；PyPI `/0.57.0/json` 有 wheel 和 sdist。
- 这次没改用户全局守卫，不用重装。
- deva-vani 的跟进（同伴报告）：
  - Mac 上的用户级守卫已改用 venv python 的完整路径；PATH 只剩 `/usr/bin:/bin` 时，写项目外被拦（exit 2），写项目内放行（exit 0）；
  - 他们自己的依赖写进了 `tools/requirements.txt`；
  - 全套检查重跑后全部通过。
- **待办**：
  - 第 2 阶段的收尾条件：deva-vani 新成员对照 §21 复核（已通知他们）；
  - 第 3 阶段：提案之间的引用改用 P-NNNN；
  - 第 4 阶段：需要 owner 签发 CI 专用授权码。
