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

### 2026-12-09 — #151 后端评审的 6 个问题；同步契约 1.0.1；0.58.1 修复（本地提交）

- deva-vani 的 Mac 使用者（s）对照契约核对了他们的设计（私网 HTTP 服务、带过期的租约、整体推送、按基线 sha 校验），提了 6 个问题。逐条对照代码核实后回复：
  1. 推送失败留在本地的改动，可以在 `pull` 时先发布，前提是服务器上还是它的基线，有冲突才报错。gc 不另加重试点。
  2. 后端锁永远在最外层：带同步的函数只从命令行入口调用，进入后才拿本地文件锁。hook 和 SessionStart 的拉取都不拿后端锁。
  3. 持锁时间：拉取 + 本地处理 + 推送。本地处理最坏约 30 秒（台账锁 10 秒、日志锁 10 秒、转 implemented 时两次 git 各 5 秒），租约 60 秒加上他们自己的收发时间就够。
     - **缺陷**：`lock()` 失败时异常没包成 SyncError，命令行会打出 traceback（不过什么都没改动）。0.58.1 已修，有测试；校准结果：HEAD 抛 OSError，新代码抛 SyncError。
  4. 授权码不能发给任何人，用私网节点身份认人是对的。`actor.person` 是不验签读出来的，只是一个声称；没有名字时是 `unknown`。gc 不打算做持码证明。
  5. 第二台机器整体拉取后，保留 `state_seen.json`，第一次扫描时核对差距。日志解释得了的改动，它们的通知已经随拉取一起到了；解释不了的才报 actor-unknown。不要重置这个文件。
  6. 日志只追加。例外：5 MB 时轮转；推送被拒后在本地恢复，只会退回到服务器上已有的内容。所以只发追加部分是安全的。新增测试验证这一点。
- `shared_state_sync.md` 1.0.1 写进上述各条，core-manual §22 补了一句，版本号 0.58.1。
- **待办**：发布 0.58.1 要 owner 确认。

### 2026-12-09 — 发布 0.58.0（P-0145 第 1、2 阶段）；给 deva-vani 签带持有人名字的码

- owner 说"确认发布"。
  - 发布前：fetch 后远端没有新提交；推送 e5b82a8 和 fa5f91b，打 tag v0.58.0（target fa5f91b），CI 成功。
  - 核对：v0.58.0 为 Latest；PyPI `/0.58.0/json` 有 wheel 和 sdist。
- owner 说可以直接签码：
  - 给 consumer `deva-vani` 签了 holder 为 `dv-1` 和 `dv-2` 的两份新码，`--out` 写进 gitignored 的 `artifacts/`，没有打印。用内置公钥验证通过，到期日 2027-12-09。
  - 签发登记 `maintainer/consumer_registry.json` 只更新了日期，不记 holder。
  - 交接由 owner 私下完成。哪个码给谁、旧码的指纹，记在 gitignored 的交接说明里。
- #151 跟帖：0.58.0 已上 PyPI；先升级再装新码；装好后回帖，我们逐个吊销旧码（Windows 旧码请对方贴指纹）。
- **待办**：
  - owner 交接两份码，然后删掉 `artifacts/` 里的三个 .code 文件；
  - 两台机器都换上新码后，逐个吊销旧码；
  - 第 3 阶段等 deva-vani 实地测试的报告。

### 2026-12-09 — P-0145 第 1、2 阶段：认人、批准角色、同步接口（0.58.0）

- **认人**：
  - 新增 `governance_core/people.py`，按授权码里的 holder 认人。写记录时只解码不验签：验一次签要约 0.9 秒，太慢，而 auth-guard 每次工具调用都会验码。批准和 doctor 时完整验签。
  - `issue_auth_code.py` 加 `--holder`。
- **批准**：在批准信号检查之后核对批准人的角色。State Log 记成 `by <agent> (<person>)`；日志带上 person，按人分文件。
- **审计**：撤掉 Check 12（包里写死的 handle 一并去掉），新增 Check 24。doctor 打出人和同步后端两行。
- **同步**：新增 `governance_core/shared_sync.py`。
  - proposal_lib 的各个修改操作和 `notices.py ack` 都按"锁、拉、改、推"执行，推送被拒时把本地文件恢复原样。
  - 记日志的 hook 推送失败不阻断；SessionStart 先拉取。
  - 不配置后端时什么都不做。
- **和批准文本的出入**（已写进提案的 As-built）：
  - 日志按人分文件，否则两台机器的哈希链会分叉；
  - 记录不验签；
  - 同步模块不算执行文件；
  - 公开的签发登记里不记 holder；
  - 同步模块路径必须在项目内。
- **测试**：
  - 新增 `test_person_roles.py` 38 个、`test_shared_state_sync.py` 15 个，`test_auth_codec.py` 加 3 个（其中一个用 v0.57.0 的 codec 验证带 holder 的码）。
  - 校准：同一个越权批准，HEAD 上通过、新代码拒绝（`artifacts/p0145/calibrate_roles.py`）。不配同步时两台机器分到相同的 id。
  - wheel 里新文件齐全，`maintainer/` 没有混进去。
- 文档：core-manual §22。版本号 0.58.0。
- **待办**：
  - 发布 0.58.0 要 owner 确认；
  - 给 deva-vani 的两个人按席位重签带 holder 的码；
  - 第 3 阶段等 deva-vani 实地测试。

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
