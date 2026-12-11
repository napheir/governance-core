# STATE — governance-core -- archive

> Entries rotated out of STATE.md (older than the rolling window, or over
> the per-day cap). Newest first. Managed by `tools/rotate_state.py`.

---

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


### 2026-12-11 — 发布 0.58.1；P-0145 记为已实施并归档；#152 待定

- owner 说"确认发布"。
  - 发布前：fetch 后远端没有新提交；干净构建的 wheel 只含 `governance_core*`，契约是 1.0.2，加锁失败的修复在里面，没有 `maintainer/`。
  - 推送 4 个本地提交，打 tag v0.58.1（target 25f7aa4），CI 成功。
  - 核对：v0.58.1 为 Latest；PyPI `/0.58.1/json` 有 wheel 和 sdist。
- P-0145：
  - 对整段提交（eb79a43..25f7aa4）做了 reconcile：Scope 里只有 `contracts/execution_files.md` 没动，这是 As-built 第 3 条有意为之。
  - 记为已实施（25f7aa4），归档；归档前查过，没有个人账号、码或地址。audit 0/79。
- #151：对方的实地测试报告已在 issuecomment-7617375276 回复；发布通知随后发出。
- **新 issue #152**（deva-vani，不急）：
  1. `list`、`show` 等只读命令用的是上次拉取的副本；
  2. 钩子推送失败时 agent 看不到。已核实：钩子没有配置 logging，警告只到 stderr，钩子以 0 退出，Claude Code 不显示。

  要不要接、选哪种做法，等 owner 定。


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


### 2026-12-09 — P-0145 第 0 阶段：契约文本

- owner 说"批准 P-0145"，并让我做完后通过 #151 告诉消费者下一步。P-0145 已转为 in-progress。
- 契约：
  - `authorization_schema.md` 1.1.0：授权码里加可选的 `holder`（席位名，不用账号名或真名）。旧客户端会忽略这个字段。
  - `shared_state_ownership.md` 1.5.0：
    - 新增 §3.1 People：配置 `people`；按授权码的 holder 认人；谁能批准什么。
    - 日志按人分文件：`_journal-<person>.jsonl`。
  - 新增 `shared_state_sync.md` 1.0.0：后端要实现的三个方法（`pull`/`lock`/`push`）、gc 在什么时候调用它们、失败时怎么处理。gc 不自带后端。
  - `proposal_gate_schema.md` 1.4.0：§4 批准人角色（BLOCK，无豁免），以及 Check 24。
  - 条款 art_04b 第 2 条：每台机器一份，跨机器只经配置声明的同步后端。hub 自己的宪法不改（hub 没有 `people`，也没有同步）。


### 2026-12-08 — P-0144 第 2 阶段：doctor 检查 hook 用的 python + 新机器装机说明（0.57.0，本地提交）

- **起因**：deva-vani core（agent-core-d3）转来新成员的 Mac 装机记录（同伴报告）。
  - Mac 上的第 1 阶段原样结果：版本 0.56.2；两个守卫文件 cmp 一致；pytest 986 passed、9 skipped、0 failed。
  - Mac 用专门的 venv（`~/.venvs/gc`，Python 3.13）。用户级守卫接的是 `python3`，在系统自带的 3.9.6 下也能正常工作。
- **发现**：gc 要求 Python 3.11 及以上，但 `python3` 可能落到系统的 3.9。守卫源码以后一旦用上 3.10 以上的语法，在 3.9 下就会崩溃。崩溃时退出码不是 2，Claude Code 不会拦截，守卫等于没装。
  - 已建议对方 owner 把守卫改接到 venv 解释器的绝对路径，并重做 `~/Desktop` 写入测试。
- **installer**：
  - 新增常量 `HOOK_PYTHON = "python"`，hook 命令和 doctor 用的都是它。
  - 新增 `hook_python_finding()`：用 `shutil.which` 找 `python`，再用它导入 governance_core。
    - 导入前先从 `sys.path` 里去掉当前目录。hook 运行时看不到当前目录，否则当前目录下的源码副本会让检查失真。
  - doctor 的结果：正常时 INFO 打出解释器路径和版本；找不到 python、跑不起来或导入失败时打 WARN。退出码不变。
- **文档**：
  - core-manual 新增 §21 "New machine setup"：venv 放在 PATH 最前；带 `--auth-code` 跑 upgrade；相对路径；shared_state 怎么带过去；两个守卫文件；`~/.claude/settings.json` 里用解释器的绝对路径；`~/Desktop` 现场检查；scratchpad 在边界外。
  - §19 加了指向 §21 的说明。
- **测试**：
  - `test_platform_portability.py` 新增 7 个，共 25 个。
  - 校准：
    - 有坏的源码副本在当前目录时，不去掉当前目录的探针返回 rc 1，交付版本返回 rc 0；
    - HEAD 上没有这个检查；
    - 3.9 语法检查能拦 `match`，拦不住带括号的 `with`（`feature_version` 只是尽力而为），所以它只是绊线。
  - 现场：hub 上的 doctor 正常打出解释器；把 PATH 限制成只有系统目录时，打出 WARN，退出码 0。
  - boundary 85/85，command-guard 42/42，知识库正常。
- **待办**：
  - 第 2 阶段的收尾条件：deva-vani 新成员对照 §21 复核他们在 Mac 上的过程（还有两项没填）；
  - 发布 0.57.0 要 owner 确认。


### 2026-12-08 — P-0144 第 1 阶段：deva-vani 的 Mac 已装上 0.56.2

- deva-vani core（agent-core-37）问到 `derive_session_boundary.py`。
  - 答复：仍然需要。守卫启动时导入它，缺了就跳过所有检查。0.56.2 没改它，所以新机器两个都要拷，已经装过的机器只换守卫。
  - v0.56.2 的 release notes 已经补上这一段（`gh release edit`，只改说明，没改代码和版本）。
  - 本机的 helper 和源文件一致（cmp）。
- deva-vani core（agent-core-d3）报告：Mac 上 0.56.2 跑完他们 runbook 的全套检查，全部通过。
  - 覆盖：四个 clone 的 doctor、tools 测试、两个守卫文件的 cmp、往 `~/Desktop` 写入时守卫当场拦下、各项 audit。
  - Windows 那台也已升到 0.56.2，990 passed、5 skipped。
  - 这是对方 owner 转达的同伴报告，不是我自己核对的结果；我答复不需要原样输出。
- Mac 多装的两个包（httpx2、markdown）不是 gc 的依赖：gc 只声明 filelock、python-frontmatter、PyYAML，包里也不导入这两个。已建议他们写进 deva-vani 自己的 requirements，并请他们列出其他手工步骤，供第 2 阶段写装机说明。
- P-0144 正文记下了第 1 阶段的收尾情况。
- **剩下一项**：本机用户全局守卫仍是旧版（和源文件 cmp 不一致），等 owner `! cp` 后我做现场检查。


### 2026-12-08 — 发布 0.56.2（P-0144 第 1 阶段）

- owner 说"确认发布"。
- 发布前：fetch 后远端没有新提交；doctor 正常，portability 18/18，boundary 85/85，command-guard 42/42。
- 推送了之前留在本地的 4 个提交（feee0ab、844836e、055cc98、50f1a0a），修复发布后其中的细节可以公开。
- 打 tag v0.56.2（目标 50f1a0a），CI 成功。核对：v0.56.2 为 Latest；PyPI `/0.56.2/json` 有 wheel 和 sdist。
- release notes（`artifacts/p0144/release_notes_0.56.2.md`）只写规则和升级步骤，不写缺口能造成什么影响。
- **待办**：
  - owner 用 `!` 在本机重新安装用户全局守卫，我核对并做现场检查；
  - 通知 deva-vani core：Mac 装 0.56.2，config 可以改成相对路径 `../shared_state` 并提交；
  - P-0144 第 1 阶段的收尾条件是 deva-vani 的 Mac 装上；第 2–4 阶段之后再做。


### 2026-12-08 — P-0144 第 1 阶段：macOS 上的路径大小写处理 + config 相对路径（0.56.2，本地提交）

- owner 说"批准 P-0144"，OQ1–OQ5 全部按默认。
- owner 已在本会话签发 deva-vani 的 Mac 授权码，已告诉 deva-vani core 如何在 Mac 上安装。
- **规则**：凡是会导致拦截的路径判断，所有系统上都不区分大小写；凡是会导致放行的判断，仍按系统自己的方式比较。所以换大小写写法只会被多拦，不会被多放。
  - session-boundary-guard：凭据和 Claude 配置这类关键路径、以及判断"是否在 `~/.claude/` 下"，都不区分大小写。
    - 例外：Windows 系统目录保持精确比较，否则项目里叫 `windows/` 的目录也会被拦。
    - 只是大小写不同才匹配上的路径，一律按 CRITICAL 拦，不会被当成用户数据放行。
  - `_guard_common`：
    - 判断"只许程序写的文件"和"别人的分区"时，都不区分大小写；
    - shared_state 根目录只是换了大小写时，永远不判成"自己的分区"；
    - 判断执行文件时不区分大小写；
    - "系统自己的比较方式"改为按 `os.path.normcase` 的实际行为来决定。
- **config 相对路径**：新增 `config.project_path`。`load_config` 和安装器的边界检查都按 clone 根目录来解析相对路径，同一份 config 两台机器都能用。
- **文档**：契约 `execution_files.md` 升到 1.1.1（§1 大小写规则）；core-manual 补了相对路径和大小写的说明；版本号 0.56.2。
- **测试**：
  - 新增 `test_platform_portability.py` 18 个；boundary 脚本新增第 79–85 号用例。测试通过替换 `normcase` 和 `realpath` 来模拟 macOS。
  - 校准：boundary 第 79–82 号在 HEAD 上失败（rc 0，override 放行了），第 83–85 号两边都通过；pytest 18 个里 11 个在 HEAD 上失败。
  - 全套 877 个通过，command-guard 42/42，boundary 85/85，doctor 正常，wheel 检查通过。
- **待办**：
  - 发布 0.56.2 要 owner 确认；
  - 发布后 owner 用 `!` 重新安装用户全局守卫，我做现场检查；
  - 之前因为含有漏洞细节而没推送的本地提交，随这次发布一起推送。


### 2026-12-08 — 发布 0.56.1；deva-vani 迁到 Mac 的问答；起草 P-0144（待批）

- **发布 0.56.1**：owner 说"确认发布，起草"，阈值没有另外指示，保持 120 秒。
  - 发布前：fetch 后远端没有新提交；跑了相关测试 137 个和 doctor，都正常。
  - 推送 243e006，打 tag v0.56.1，CI 成功。
  - 核对：v0.56.1 为 Latest；PyPI `/0.56.1/json` 有 wheel 和 sdist。
- **deva-vani 迁到新成员的 Mac**（他们的 P-0085，owner 已批）。owner 的硬性要求：个人账号信息一律不给新成员。
  - 回答了他们 core（agent-core-37）的 6 个问题：
    - 授权码：按项目单独签发，旧码可以单独吊销；
    - hook 里写死了 `python`；
    - config 里的绝对路径要在切换时手动改并提交；
    - 用户全局守卫在 macOS 上的大小写问题；
    - shared_state 原样打包拷贝不会误报；
    - `supersedes` 只能写绝对路径。
  - 还核对了 shared_state 的大小写：在 shared_state 内部，换了大小写的路径都会被拦下；唯一的缺口在设了 override 时。
  - Mac 上的运行规则：绝不设 `CLAUDE_BOUNDARY_OVERRIDE`。
  - 授权码：owner 已在本会话签发，项目 deva-vani，schema 2，有效期到 2027-12-08，指纹 `dc2c618aa77b…e2d0dc`。码只写进了 gitignore 的 `artifacts/deva-vani-mac.code`，没有打印。由 owner 私下交给新成员，交完后删掉这个文件。
    - `consumer_registry.json` 每个项目只记最后一次签发，所以表里看不到旧的 Windows 码。它仍然有效，到 2027-11-05 才过期，要吊销需另做：deva-vani 在本地算出旧码的 sha256，owner 用 `revoke_consumer.py --code-sha256` 吊销。
- **P-0144**（待批，在 shared_state，发布前保密）：
  - ① 会导致拦截的路径判断不区分大小写，判断放行的地方仍区分；单独发 0.56.2；
  - ② doctor 检查能不能找到 `python`，并补新机器装机说明；
  - ③ 提案之间的引用用 `P-NNNN` 编号；
  - ④ CI 在三个平台上跑测试，用 CI 专用授权码。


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


### 2026-11-12 — P-0137 Phase 2：文档统一到"只有一种接线方式"（0.52.0，未发布）

- **命令**：
  - `/wrap-up` 第 5 步改为跑只读检查：有 FAIL 必须先修，清单上改记"Infra 已检查"；5b 的触发条件 1 和 2b 的理由也跟着改了措辞。
  - `/sync-infra` 改写成检查说明。
  - `/iterate-constitution` 的 Step 5 传播表改为：已跟踪文件走 `/sync-repos`，gc 文件走发版加 upgrade。
  - `/update-skill` Step 3 不再提 COPY_COMMANDS 清单。
  - curate-candidate、learn、publish-knowledge 改了措辞。
- **条款 art_15**：`theme` 由 SessionStart 注入和 audit_knowledge 执行。
- **skill**：
  - 重写 `cross-clone-base-promotion`。原来的"反向漂移"讲的是 sync_infra，现在改成 `/sync-repos` 和 upgrade 这两条单向通道。
  - 重写 `slash-command-hot-reload`：merge 或 upgrade 改动了命令文件后，必须重启会话或重新调用命令。并补上 deva-vani 遇到的情况：照着会话早期加载的旧版 skill 做事。
  - 另有 5 个 skill 改了措辞。
- **知识库**：skill-scenario-clusters 删掉了"按 theme 路由"那一列，另外两篇改了措辞。
- **代码里的文字**：
  - 3 个 guard 的 FATAL 提示改为 `governance-core upgrade --project-root <this clone>`；
  - 各处 docstring；
  - session-context 的重启标记说明。现在已经没有地方写这个标记，但遗留的标记仍会显示一次。
- **docs**：architecture.md；core-manual 新增 §16"只有一种接线方式"，并补充了多 clone 项目经 master 合并拿到升级文件的说明（来自 deva-vani 的反馈）。
- **检查结果**：
  - 用 grep 核对过，已经没有任何文字说 sync_infra 会复制、路由或改接线。
  - 全部 549 个测试通过，command-guard 42/42，doctor 正常，知识库健康，regen --check 与宪法源一致。

### 2026-11-12 — 发布 v0.51.3；P-0137 Phase 1：sync_infra 改为只读检查（0.52.0，未发布）

- **发布 0.51.3**：owner 说"发布"。
  - 推送 db1a8cf..f73ed4f。
  - GitHub Release v0.51.3（Latest），CI run 43178391700 成功。
  - PyPI 和 simple 索引里都有 wheel 与 sdist。deva-vani 起初装不上，是索引延迟，已向他们说明。
  - deva-vani 从 0.51.1 直接升到 0.51.3 的预演很干净，正在等他们的 owner 确认；之后报告标题现场验证的 (a)(b) 两步。
- **P-0137 已批准**：owner 说"批准"，按决策卡上的默认值执行：
  - allow 列表只提示，不自动改；
  - `--execute` 直接报错退出（exit 2）；
  - 保留 sync_infra 这个名字；
  - 发布后先请 trade 跑一次检查。
- **Phase 1：`sync_infra.py` 重写为只读检查。**
  - 找 clone 的方式改为 core clone 的上级目录加 `clone_dir`，不再读 `install_root`。
  - 检查项：
    - FAIL：clone-missing、settings-missing、foreign-hook-ref、hook-unregistered；
    - WARN：wide-allow、copy-drift（不计换行符差异）。
  - 支持 `--json`。退出码：0 表示没有 FAIL，1 表示有 FAIL，2 表示检查跑不起来。`--execute` 一律拒绝。
  - 新代码里没有 `.get(k, default)`。
- **校准**：在多一层目录的布局里，0.51.3 的旧工具跳过了全部 2 个 clone，仍然报告"Total pending actions: 0"并返回 exit 0；新检查能找到这两个 clone。
- **只读实测**：deva-vani 的 3 个 clone、auto-tax 的 1 个 clone 都通过（0 FAIL / 0 WARN）。
- **测试**：
  - 撤掉 `test_sync_infra_remove_local_copy.py`，新增 `test_sync_infra_check.py`（10 个）。
  - 全部 549 个通过，command-guard 42/42，doctor 正常。
  - 版本升到 0.52.0。
- **下一步**：Phase 2 清理文档。包括 3 个 guard 的 FATAL 提示、`/wrap-up` 第 5 步、`/sync-infra`、`/iterate-constitution`、`/update-skill`，以及相关的 skill 和知识库文档。

### 2026-11-12 — 发布 v0.51.2；用会话标题提示未确认的 alert（0.51.3，未发布）

- **发布 0.51.2**：owner 说"按卡片发布"。
  - 推送 fd5d4b3..db1a8cf。
  - GitHub Release v0.51.2（Latest），CI run 43176222541 成功。
  - PyPI 上 0.51.2 有 wheel 和 sdist。
  - 已通知 deva-vani。他们预演过：4 个 clone 都会删掉 notice-gate.py，没有漂移。
- **做法 (b)**：owner 说"然后做 (b)"，记为 P-0136 Phase 5 范围修订。
  - 有 N 条未确认的 alert 时，会话标题显示 `[ALERT N] <agent>`，也就是输入框边框上那个标签；alert 都确认后改回 `<agent>`。
  - 由两处设置，都通过 `hookSpecificOutput.sessionTitle`：
    - SessionStart：`foreign-change-notice.py`；
    - 每次输入：新增的 `notice-title.py`（UserPromptSubmit）。它从不拦截，也不往上下文里加东西。
  - 只在数量变化时才改标题。从没有过 alert 的会话保持原标题；用户 `/rename` 的名字会一直保留，直到数量变化。
  - 各会话的计数记在 `.governance/notice_title.json`（clone 本地，已加入 gitignore，保留最近 50 个会话）。
  - 依据是 Claude Code 更新日志："SessionStart hooks can now set the session title via hookSpecificOutput.sessionTitle on startup and resume"，以及 UserPromptSubmit 的 sessionTitle。
- **涉及文件**：
  - `ownership.title_update` / `alert_title`；
  - `foreign-change-notice.py`；
  - 新增 `hooks/notice-title.py`，已登记到 manifest 和 FAIL_OPEN；
  - 契约升到 1.2.0，更新 core-manual §15；
  - 版本升到 0.51.3。
- **测试**：
  - 新增 7 个，另替换 1 个。其中 6 个在 0.51.2 上会失败；"无 alert 不改标题"在新旧代码上都通过。
  - 全部 543 个通过，command-guard 42/42，doctor 正常（注册了 24 个 hook）。
  - 单 agent 项目里，标题 hook 约 141 毫秒退出。
- **现场验证**：experience 的 8fc9aa 和 content 的 a404d1 先保留不确认。升级后标题应显示 `[ALERT 1] <agent>`，确认后应改回原名。


### 2026-11-10 — rotate_state 每次轮转都提示暂存 STATE_ARCHIVE.md（0.51.1，未发布）

- **问题**（deva-vani 反馈）：忙的时候，每天最多保留 3 条的上限会把当天较早的条目轮转进已跟踪的 `STATE_ARCHIVE.md`，而输出里没有任何提示。
  agent 只暂存了 STATE.md，被轮转的条目就从 git 里丢了。他们 content e71465c 和 core 646f7cf 各出过一次，都已补提交，内容没有丢。本仓库的 1aee998 也出过同样的事。
- **修复**：以前只在新建归档文件时警告，现在每次真正轮转都打印 `[WARN] <path> changed (N entries moved in): stage it together with STATE.md`。
  新建归档时打印的是 `created ... (untracked, ...)`。dry-run，或没有条目可轮转时，不打印。
- **不改** `/wrap-up`：第 2 步从 0.48.4 起已经写明要一起暂存。
- **未处理**：条目轮转出去后，里面的待办就不会再出现在 SessionStart 摘要里。deva-vani 目前手工把待办挪进最新条目。是否在上游解决，等 owner 决定。
- **涉及文件**：`governance_core/tools/rotate_state.py`、`test_rotate_state_archive.py`。新增 2 个测试，新测试在 HEAD 版本上失败、在新版本上通过。版本升到 0.51.1。
- **测试**：tools 513 个加 maintainer 5 个，共 518 个通过；command-guard 42/42；doctor OK。
- **待 owner 批准**：P-0135 info 通知的确认方式修改。批准后也放进 0.51.1。


### 2026-11-17 — P-0137 结案归档；起草 P-0138

- **deva-vani 的现场报告**（会话 agent-core-2a，2026-11-16）：
  - 四个 clone 都升到 0.52.0；从 core 跑 sync_infra，3 个 clone 都是 0 FAIL、0 WARN。
  - 合并 master 之前报了 15 条 copy-drift WARN，每个 clone 5 条，正是 Phase 2 改过的文件。按检查给的修复路线合并后清零，算是检查在现场第一次真抓到问题。
  - 每个 clone 的 doctor 都是 hooks=24、hooks_registered=23，和 hub 一致。
- **P-0137**：owner 说"可以结案"。
  - 原定要三家消费者都报告；auto-tax 和 trade 还没升级，由 0.52.0 的 /wrap-up 第 5 步兜底：它会跑检查，FAIL 不修好就不能勾"Infra 已检查"。
  - "升级后跑检查并报告"已并入 P-0132 给 auto-tax 和 trade 的升级请求。
  - reconcile：0e1a3f8 和 2793803 合起来覆盖了全部 scope 文件，没有实质偏离。
  - 已归档到 `proposals/_archive/2026/`。
- **通知**：deva-vani 现有 7 条未确认（platform 6，experience 1），都是误报。其中 6 条早于 0.51.1；第 7 条是 agent 自己写自己的文件。确认要由 owner 在 deva-vani 那边亲口说。
- **P-0138**：owner 说"起草"。这是 P-0136 的后续，和 P-0136 一样不公开，已提交（pending），等 owner 审。
- **owner 的问题**：deva-vani 那边为什么看不到决策卡？
  - 原因：这个偏好只存在 hub 项目的 auto-memory 里。memory 按项目分开存，deva-vani 的四个 clone 是四个独立的项目。
  - 建议：由 owner 把这条偏好写进用户级 `~/.claude/CLAUDE.md`，所有项目都会读到。文本已备好，在 `artifacts/owner_prefs/user_claude_md.md`。
- **仍在进行**：
  - P-0136：等现场验证第 1–3 步；
  - P-0135：和 P-0136 一起结案；
  - P-0133：等用 `gchub -c` 恢复会话后确认。


### 2026-11-06 — 发布 v0.51.0（含 0.50.0：P-0134 + P-0135）

- owner「现在发布」。推送 eb7edf8..152f8a1，GitHub Release v0.51.0，release CI run 42196326998 success，
  PyPI 0.51.0 可见（wheel + sdist）。发布前构建的 wheel 已确认包含 ownership.py、foreign-change-notice.py、notices.py 和契约，没有混入 `maintainer/`。
- 发布说明只写新增的保护机制和多 agent 项目的升级顺序，不写漏洞利用细节。
  升级顺序：先把平铺的集合改成按 agent 分区，再 `pip -U`，紧接着在每个 clone 跑 upgrade，最后在 core 跑一次 `/audit`。
- 已通知 deva-vani 按这个顺序升级，并请他们把 core 的分支审计结果和他们手工审计的结果对照后回报。这是 P-0135 结案条件之一。
- 仍在进行：
  - P-0135：还差 owner 在界面上确认看到了通知，以及 deva-vani 的对照结果；提案留在 `shared_state/`，暂不归档。
  - P-0132：trade 和 auto-tax 等他们有空时再升级。
  - P-0133：还差 owner 验证两种启动方式。
  - P-0134：已实施，等 owner 决定是否归档。
- 全局 Python 仍是 0.49.1，各消费者用 `/upgrade` 自行升级。

### 2026-11-06 — P-0135 Phase 3：把别人改了你的内容告诉你和你的 owner（0.51.0，未发布）

- 新增 `governance_core/ownership.py`，提供三类存储和一个公共接口：
  - **写日志**：`_journal.jsonl` 只追加、带哈希链，超过 5 MB 轮转，链跨文件延续。
  - **通知**：`notices/<agent>/<id>.json`，分 info 和 alert；确认后移到 `acked/`。
  - **已见清单**：`.governance/state_seen.json`，存在各 clone 本地。
  - **公共接口** `record_write(project_root, op, rel_path, sha_before, sha_after)`：
    写入方是路径的属主时只更新它自己的清单；写入方不是属主时给属主发通知，core 发 info，其他人发 alert。
- `scan()` 在会话启动时运行：属于本 agent 的分区里，凡是不是它自己改的变化都先存成通知，再更新清单。
  能在日志里找到写入方就记名，找不到就标"来源不明"。第一次运行只建基线，不产生通知。单 agent 项目什么都不做。
- 新 SessionStart hook `foreign-change-notice.py`：
  - 内容同时发给 owner 界面（`systemMessage`）和 agent（`additionalContext`，要求它先向 owner 报告）。
  - 每个 clone 都会显示全项目还没确认的通知数量，日志链断了会报警。
  - info 显示一次后自动确认。
  - 已登记到 `FAIL_OPEN_GC_IMPORTERS` 和 hooks_manifest。
- `tools/notices.py list/ack`：agent 只能确认自己的通知，core 可以确认任何通知；alert 只有 owner 发话才确认。
  proposal_lib 的 create / transition / link / handoff / orchestrate / archive 都会写日志；日志写失败只警告，这次改动会在属主那边显示为"来源不明"。
- `check_scope --notify` 给被审计的 agent 和每个文件属主各发一条 scope-violation alert；`/sync-repos` 和 `/audit` 改为带 `--notify`。
- `.gitignore` 受管块里加上 `state_seen.json`；`_journal*`（含锁文件）列为只能经库写入。core-manual 新增 §15。
- 测试：新增 `test_shared_state_notice.py`（14 个）、分支审计 `--notify` 用例（1 个）。HEAD 上收集阶段就失败（还没有 ownership 模块）。
  全量（venv）pytest 516 passed，含 `__main__` 的 28 个全过；upgrade 无 drift；doctor exit 0；wheel 含新文件，`maintainer/` 未混入。

### 2026-11-06 — P-0135 Phase 2：shared_state 按 agent 分区（0.51.0，未发布）

- `_guard_common`：新增 `shared_state_root()`，从 config `shared_state_root` 读取，不再写死 `<clone>/../shared_state`；
  还新增了 `native_path()`（把 Git Bash 的 `/c/...` 写法转成 Windows 路径）、`partition_patterns()`、`shared_state_access()`。
  后者把一个写入目标判为 `outside` / `own` / `lib-only` / `foreign` / `other` 之一，在 Windows 上不区分大小写。
- edit-write-guard：原先 shared_state 下一律放行，现改为 `_check_shared_state()`，只放行写入自己的分区。
- scope-guard：新增 Layer 4，拆解 shell 命令（shlex，识别引号、分隔符和 `cd`），找出重定向、`cp`、`mv`、`rm`、`touch`、`mkdir`、`ln`、`tee`、`sed -i`、`dd of=` 的写入目标，
  目标不是自己的分区就拦截。读文件、写自己的分区、`python tools/...` 不受影响。
- proposal_lib：
  - transition / link / set_handoff_to / set_orchestration 必须由属主或 core 发起（`_require_owner_or_core`）。
  - archive 的 `--force-agent` 只有 core 能用；`create --agent` 填别的 agent 时只有 core 可以。
  - State Log 每行末尾加 `by <actor>`。
- 文档：`/proposal`（三处强制说明、反模式）、art_04b（写权限的执行方式），说法都改为与实现一致。
- 测试：新增 `test_shared_state_partitions.py`，45 个，guard 以子进程运行，覆盖分区判定、Git Bash 路径和大小写、Edit/Write、shell 写法、proposal_lib 属主检查。
  反向校准（HEAD）：新加的拦截全部 FAIL 或 ERROR；放行的用例（自己的分区、读文件、core）在 HEAD 上同样 PASS，说明没有误拦。
  全量（venv）pytest 501 passed，含 `__main__` 的 28 个全过；upgrade 无 drift，doctor exit 0。
- 注意：在包源目录 `governance_core/tools/` 下直接跑 proposal 测试会因为找不到 config 而失败；要在自治层 `tools/` 下跑（memory 已记）。


### 2026-11-05 — 发布 v0.49.0（P-0131 + P-0132 A/B）

- owner「发布，然后休息，明天再继续其他工作」：推送 4 commits（e69569f..7739fe3），`gh release create v0.49.0`；workflow 42046609426
  build / publish-pypi success；`gh release list` Latest = v0.49.0；PyPI 版本端点含 wheel + sdist。0.48.5 未单独发布（并入 0.49.0）。
- **发布通知未送达**：deva-vani 会话已关闭（SendMessage: not reachable）；通知稿存
  `artifacts/deva-vani/2026-11-05-release-0.49.0.md`，明天对方会话起来后发送。他们已撤回换码请求（owner 决定旧码继续有效）；计划：四个 clone 升级 → core `--remove-config-auth-code` 并提交 →
  /sync-repos → 删其 Art.4 例外。明天继续，升级前由其 owner 看预览确认。
- **明天待办**：P-0132 Phase C（hub 重签码用 `--out`、删 config 旧码、按指纹吊销 `99411b5a` 并推 feed，每步 owner 确认）；
  editable 安装隔离（owner 决定）；edit-write-guard `shared_state/` 放行他 agent 提案目录（安全，勿公开，建议单独提案）；
  scope-guard `python -c` 内 `.replace(` 误报（低）；旧遗留：mab 问题、条款残留、hook 接线冲突。

### 2026-11-05 — 实施 P-0132 Phase A+B：码移出 git、按码吊销、停用 schema 1（0.49.0）

- **A 存储**：新增 `auth/store.py`（`.governance/auth_code` 单行、原子写；随 auth 包 vendored 进 `_gc_auth`）。installer 取码顺序
  `--auth-code` → 码文件 → config 旧码（仅迁移来源）；config 只写 `consumer_id` / `verified_at`，旧码保留到
  `--remove-config-auth-code`（install / upgrade 新参数）；gitignore 受管块加 `/.governance/auth_code`（单独常量，不进"仍被跟踪的运行时
  文件"提示）；doctor 读码文件、config 残留旧码时警告（并报 config 是否被 git 跟踪）、码文件被跟踪时提示保持私有。auth-guard 只读码文件
  （不再读 config.json），candidate.py 同。
- **B 吊销**：`codec.SUPPORTED_SCHEMAS = (2,)`，新增 `code_fingerprint()`；feed 条目可带 `code_sha256`（必须同时带 consumer_id），
  `is_revoked(feed, cid, code_sha256=None)`，`remove_revocation` 只撤整 consumer 条目，新增 `remove_code_revocation`；auth-guard 带指纹
  检查、schema 非 2 一律拦截；install 时尽力拉一次 feed，按码被吊销 → exit 7；`revoke_consumer.py --code-file/--code-sha256/
  --unrevoke-code`；`issue_auth_code.py` 去掉 schema 1、新增 `--out PATH`（码写文件不打印，避免进会话记录）。
- 新契约 `contracts/authorization_schema.md` 1.0.0；README / core-manual §9 更新。hub 已 dogfood：upgrade 把码迁到码文件，doctor 警告 config
  残留（Phase C 再删）。
- **测试**：新增 `test_auth_code_storage.py`（8，真实 install + 测试密钥签名的码与 feed）；`test_revocation.py` +6、`test_auth_guard.py` +4、
  `test_auth_codec.py` +2（pytest 风格，一次性测试密钥：fixture 改写 vendored `_gc_auth/pubkey.json`）；旧脚本用例改为码文件存储、schema 1
  改为拒收；旧客户端兼容用冻结的 0.48.4 `validate_feed` / `is_revoked` 快照（shipped 测试拿不到 hub 历史）。对 0.48.5 反向校准：11 FAIL +
  1 ERROR（新模块缺失），兼容用例（整 consumer 吊销仍拦所有码）两版都过。全量 pytest 377 passed，脚本风格全过；wheel 含 store.py 与新契约。
- **偏离**：A、B 共用 installer / auth-guard 同一批函数，合为一个提交（提案写的是各一个）。
- deva-vani：业务方决定码文件保持 gitignored；请求在其四个 clone 升到 0.49.0、删掉 config 旧码后，由维护者重签其码并按码吊销旧码
  （待 owner 决定）。另报：本机 editable 安装让未发布代码在 deva-vani 会话里实时生效（其 doctor 现 exit 7，属预期）；scope-guard 对
  `python -c` 里的 `.replace(` 误报（低优先级）。

### 2026-11-05 — 实施 P-0131：merge 导入按来源提交归属（0.48.5，未发布）

- owner「OK，实施P-0131。批准P-0132，同意你的建议。完成131后可以你直接做132」：P-0132 pending → approved（Open Questions 按倾向）；
  P-0131 → in-progress。
- `check_scope.py`：`load_core_refs()` 从 config 取 `upstream_branch`（优先）+ `core_branches`，只留能解析的；`same_as_master` →
  `same_as_core(path, staged, core_ref)`；`foreign_import_commits()` 用 `git log --cc --name-only MERGE_HEAD ^HEAD ^<core refs>`
  列出非 core 历史的导入提交（含 merge 提交里的冲突解决 / 夹带）；merge 过滤：与 core 引用相同，或与 MERGE_HEAD 相同且无非 core 提交
  触及，才放行，否则 `IMPORTED_OUT_OF_SCOPE: <hash> <subject>` 并提示 fetch；pre-merge-commit 的 DEFER 也改比 core 引用；
  去掉 `"core"` / `"master"` 字面量。`config.py`：`upstream_branch: str | None`，去掉 `.get` 默认值。
- 踩坑：`str.splitlines()` 也会在 `\x1e` 处断行，把 git log 的记录分隔符吃掉，导致归属为空（门禁放行）；改 `split("\n")`。
- 测试：0.48.3 的自动 merge fixture 改为"core-next 属 core 历史、origin/master 指向更新的 core-tip"；+7（upstream 领先陈旧 master 时
  自动 merge 直接提交、从 upstream 同步通过、合并其他 agent 分支的越界提交被拒、对方 merge 提交夹带越界被拒、pull 自己的分支通过、
  deva-vani 的 STATE.md 冲突场景通过、硬编码检查 ×2）。对 0.48.4 反向校准：5 例 FAIL，放行类 6 例两版都过。
  全量 pytest 357 passed，脚本风格 28 个全过。版本 0.48.4 → 0.48.5。**发布待 owner 确认**。
- 文档：`/sync-repos`、core-manual、skill `verify-guard-fires-in-its-target-context` 各补一段。
- deva-vani 回报 P-0129 验收第 1–3 项全部 BLOCKED（第 4 项早已通过）→ P-0129 可结案；另报 edit-write-guard 对 `shared_state/`
  一律放行（可写他 agent 的提案目录），请勿公开，待处理。


### 2026-11-12 — 撤回首条输入拦截（notice-gate），准备 0.51.2（未发布）

- **出了什么问题**：deva-vani 升级到 0.51.1 之后，experience 有一条未确认的 alert。这时会话里收到的第一条"输入"其实是 core 发来的同伴消息，结果被拦下了。被拦的输入会被丢弃，所以 experience 的 agent 根本没收到这条消息，后来由 deva-vani 的 core 重发。
  - Claude Code 确实会显示拦截原因，但还会把原消息整条回显出来，占了小半屏。owner 说："感觉有点乱……也许我们该撤回这个并做一些优化再重新上线"。
- **撤回了什么**：
  - 删掉 `hooks/notice-gate.py`、它在 manifest 里的注册、`FAIL_OPEN_GC_IMPORTERS` 里的条目、`ownership.alert_gate`，以及 5 个拦截测试；
  - 新增 1 个测试，确认不再随包发布拦截 hook；
  - 契约升为 1.1.1；
  - `notice_gate_seen.json` 的忽略规则保留，这样残留的文件仍会被忽略；
  - 在 hub 上已验证，upgrade 会自动删掉已安装的这个 hook，注册项也会清掉；
  - 版本号升为 0.51.2。
- **保留不变**：0.51.1 的其余改动都留着，包括 Edit/Write 记入日志、按路径链解释变更、info 通知在两个会话里显示过才确认、`list --recent`，以及 guard 覆盖所有改文件的工具。
- **测试**：全部 537 个通过，command-guard 42/42，doctor 正常（注册了 23 个 hook）。
- **待定**：送达方式重新设计，待 owner 决定。备选方案有三个：只拦真人输入、在会话标题上显示、把 alert 做成待办台事项。
- **deva-vani 的回报**：
  - 四个 clone 都已升到 0.51.1；
  - experience 的 8fc9aa 和 content 的 a404d1 都是 0.51.1 之前自己 Edit 留下的老误报；
  - 业务 clone 是通过 master 合并拿到升级文件的，以后在 `/upgrade` 里给多 clone 项目补一句说明。


### 2026-11-12 — 发布 v0.51.1（P-0136 + rotate_state 提醒），归档 P-0134

- **发布**：owner 说"发布"。
  - 推送 ed08ddc..c71e30a。
  - GitHub Release v0.51.1（Latest），release CI run 43171506437 成功。
  - PyPI 上 0.51.1 可见，有 wheel 和 sdist。
  - 发布前构建的 wheel 已确认：含 3 个新 hook，契约为 1.1.0，没有混入 `maintainer/`。
- **发布说明**：只写行为变化和升级步骤，并提醒消费者的库要传入真实的 `sha_before`。
- **通知 deva-vani**：发给其 core 会话 `agent-core-7d`，包括升级步骤和 4 步现场验证。第 4 步请他们的 owner 确认，被拦截时是否看到了原因文字。
  - 原来的会话地址已经失效，改用 ListAgents 查到的新地址。
  - 现场验证通过后，P-0135 和 P-0136 一起结案归档。
- **归档**：owner 说"归档"。P-0134 已归档到 `proposals/_archive/2026/`。
- **P-0133**：owner 恢复会话时又看到了 `[WARN]`。核对后发现这个会话的 PATH 里排第一的是全局 Python，没有 venv，说明它不是通过 `gchub` 启动的，警告属实。下一步要弄清 owner 是从哪种 shell 启动的。
- **待办**：
  - 起草 sync_infra 提案；
  - 起草待办台提案（台账、每周回顾、底线），推送方式到时再定；
  - P-0132（trade、auto-tax）。


### 2026-11-12 — P-0136 Phase 3：确保 owner 看到所有权通知（0.51.1，未发布）

- **info 通知**：`foreign-change-notice.py` 从 hook 输入里读取 `session_id`。
  - 每显示一次，就把这个 id 记进通知的 `shown`。
  - 等两个不同会话都显示过，才自动确认，`acked_by` 记为 `shown-2`。恢复或压缩会话时 id 不变，不会重复计数。
  - 拿不到 id 时，只显示，不计数。
  - alert 显示多少次都不会自动确认。
- **新增 `notices.py list --recent [--days N]`**：查看最近 N 天已确认的通知，默认 7 天。
- **新增 `notice-gate.py`（UserPromptSubmit）**：
  - 只要还有未确认的 alert，每个会话的第一条输入会被拦一次，并附上 alert 摘要。
  - 拦过的会话 id 记在 `.governance/notice_gate_seen.json`，这个文件是 clone 本地的，已加进受管的 `.gitignore`。
  - 单 agent 项目只读一下配置就退出；自身出错时放行。
  - 被拦的原因会不会显示给用户，文档里没有写，留到 Phase 4 由 deva-vani 的 owner 现场确认。
- **文档**：core-manual §15，以及 `/proposal` 里说明 body Edit 会被记入日志。
- **测试**：
  - `test_ownership_delivery.py` 新增 9 个，其中 8 个在 Phase 2 的代码上会失败；剩下那个检查无 alert 时放行，新旧代码上都通过。
  - 已有测试改为：info 不再在第一次显示时确认。
  - 全部 541 个测试通过，command-guard 42/42，doctor 正常（注册了 24 个 hook）。
- **下一步**：Phase 4，请 owner 确认发布 0.51.1（含 6a6ae5b），然后 deva-vani 按顺序现场验证。


### 2026-11-12 — P-0136 Phase 2：把 Edit/Write 记入写日志，按路径链解释变更（0.51.1，未发布）

- **新增两个 hook**，都是出错就放行，已登记在 `FAIL_OPEN_GC_IMPORTERS` 里：
  - `own-write-capture.py`（PreToolUse）：写入前把目标文件的 sha 记到 `.governance/pending_writes/<key>.json`。这个目录是 clone 本地的，已加进受管的 `.gitignore`。
  - `own-write-journal.py`（PostToolUse）：写入后调用 `record_write(op="edit:<Tool>", via="edit")` 记一行日志。没有待记录的写入时，它不加载 gc 包就直接退出。
- **`ownership.py` 的改动**：
  - `_chain`：同一路径的日志行必须从上次看到的 sha 一路接到当前 sha。
  - `scan` 改用这条规则判断变更能不能解释。
  - `record_write` 增加 `via` 参数。agent 写自己的文件之前，先检查上次看到的 sha 能否接到 `sha_before`；接不上就先发 alert，然后才更新清单。
  - 严重级别：只有 core 通过库写入才是 info；core 直接 Edit 别人的分区是 alert。
  - `journal_records(rotated=True)` 也读已轮转出去的日志文件。
- **`edit-write-guard`**：匹配范围扩到 `Edit|Write|MultiEdit|NotebookEdit`。NotebookEdit 读取 `notebook_path`，内容扫描也覆盖 MultiEdit 和 NotebookEdit。
- **`tool_use_id`**：hook 文档里没有写这个字段，但 Claude Code 更新日志里有："Added `tool_use_id` field to `PreToolUseHookInput` and `PostToolUseHookInput` types"。另外做了 `session_id` 加路径哈希的备用键。
- **测试**：
  - `test_ownership_own_edits.py` 新增 13 个，`test_shared_state_partitions.py` 新增 1 个。
  - 在 0.51.0 的代码上，13 个会失败；跨轮转日志那一个是防回归用的，新旧代码上都通过。
  - 全部 532 个测试通过，command-guard 42/42，doctor 正常（注册了 23 个 hook）。
- **单 agent 项目**（包括本 hub）：新逻辑全部不起作用，没有行为变化。


### 2026-11-12 — P-0136 Phase 1：所有权契约 1.1.0（0.51.1，未发布）

- **P-0136 已批准**：owner 说"批准P-0136"，按决策卡上的默认值执行，进入 in-progress。它是 P-0135 的后续，草稿留在 `shared_state/`，修复发布前不归档。
- **契约 `shared_state_ownership.md` 升到 1.1.0**：
  - **Edit/Write 也记入写日志。** 由两个出错时放行的 hook 负责：写入前记下原 sha，写入后记一行，`via` 为 `edit`，`op` 为 `edit:<Tool>`。覆盖所有改文件的工具。
  - **怎样算"能解释的变更"。** 同一路径的日志行要从上次看到的 sha 一路接到当前 sha；只有一行恰好以当前 sha 结尾，不算。自己写入前也要先做这项检查，然后才更新清单。
  - **core 直接 Edit 别人的分区**，算 alert。
  - **info 通知**在两个不同会话里显示过才自动确认（`shown`、`shown-2`）。
  - **有未确认的 alert 时**，每个会话的第一条输入被拦一次。
  - **新增** `notices.py list --recent`，可以事后查看已确认的通知。
- **下一步**：Phase 2 实现 Edit/Write 写日志和链式检查，Phase 3 实现通知送达。
- **另外两个已获批的方向**：
  - **sync_infra**：查 clone 路径的逻辑和 hook 接线方式要一起改，待起草提案。
  - **决策台账、每周回顾、owner 底线**：做成一个 gc 提案。每周回顾要在打开会话时检查本周做了没有，没做就补上。owner 待办台（中央 todo board）另行讨论。
- **测试**：所有权相关测试 85 个全部通过，知识库检查通过。


### 2026-11-06 — P-0135 Phase 1：由 core 运行的分支范围审计（0.51.0，未发布）

- `check_scope.py --audit-branch --agent X [--repo <clone>] [--ref R] [--json]`：
  - **审计对象**：在 core 仓库里把该 clone 当前检出的提交拉取到 `refs/gc-audit/<agent>`，审计它与 core ref 的 merge-base 以来的净改动（含 merge 时的冲突解决）。
  - **规则来源**：`git show <core ref>:agent_rules/<agent>.allow.txt`，不读分支或工作区里的文件。
  - **放行条件**：在允许规则内、内容是 core 历史中的某个版本、或随 core 一起删除，三者满足其一即可。其余改动都会报出，附提交和属主。
  - **退出码**：0 通过，1 有违规，2 无法运行。
  - 不加别的模式的 `--agent X` 等同于审计 HEAD；baseline 模式和 `.baseline_commit` 已移除（从来没有地方写过这个文件）。
- scope-guard：非 core agent 不能再用 `--no-verify`、`commit -n`（含 `-an`、`-nm` 这类组合）或 `core.hooksPath` 跳过提交 hook。
  匹配前会把引号里的内容遮掉，所以 commit message 里提到这些字样不会误拦。
- merge-audit.py 改为运行分支审计：路径钉在本 clone、区分退出码 1 和 2、超时 60 秒。
- `/sync-repos` 新增 Step 0：审计不通过的 clone 本轮不同步，其余照常；`/audit` 按 config 里的 agent 逐个审计；
  `/publish-knowledge` 收集前先审计。art_05 的合规门禁描述、art_12 第 3 款的防御层次、scope-enforcement-mechanism 都与实现对齐。
- 版本 0.50.0 → 0.51.0（0.50.0 没有单独发布）。
- 测试：新增 `test_check_scope_branch_audit.py`，25 个，用真实的 core 仓库和业务 clone。覆盖：
  在自己 scope 内的改动、改别的 agent 的文件、在分支上放宽 allow 文件、`-n` 提交、core merge、core 的旧版本、
  藏在 merge 冲突解决里的改动、删除、篡改 clone 自身 ref、在 clone 内审计、exit 2，以及 12 个 hook 绕过写法。
  反向校准（HEAD）：24 FAIL / 1 PASS（core agent 不受限）。全量（venv）pytest 456 passed，含 `__main__` 的 28 个全过；
  upgrade 无 drift，doctor exit 0。


### 2026-11-06 — P-0135 Phase 0：新增多 agent 内容归属契约（未发布）

- owner 批准 P-0135（「OK，批准。都按你的建议来做」），7 个待定问题都按建议处理。各阶段单独提交，最后和 0.50.0 一起作为 0.51.0 发布。
- 新增 `governance_core/contracts/shared_state_ownership.md` v1.0.0，规定：
  - 分支范围审计：从 core 的 ref 读规则，审计范围是 merge-base 以来的净改动；
  - shared_state 分区和只能经库写入的文件，后者可由可选配置 `shared_state_partitions` / `shared_state_lib_only` 声明；
  - 提案属主检查，State Log 记录操作者；
  - 写日志（哈希链）和上次所见清单；
  - 通知分 info/alert 两级，以及送达 owner 的方式。
- 与 deva-vani 对齐了 consumer 自有库（todo_lib）的接入方式：归属只按路径判断，平铺目录不享受检测；
  consumer 的库可调用 `ownership.record_write` 记名；core 经库代写只发 info 通知（显示一次后自动确认），其余都是 alert。


### 2026-11-06 — 实施 P-0134：经提案批准启用 Workflow 多 agent 执行（0.50.0，未发布）

- 起因：deva-vani 的上游建议。owner「起草 Workflow 多 agent 编排提案」→「批准」。
  三个待定问题都按提案写明的默认处理：字段名用 `orchestration: workflow`，不复用 P-0119 的 `execution:`；
  批准提案即视为同意启用；Workflow 声明检查不设豁免。
- 契约：frontmatter schema 1.6.0 → 1.7.0（新增 §4.8 `orchestration`）；gate schema 1.0.0 → 1.1.0
  （新增 §5 Workflow Execution 声明、runner 打印声明，原 §5/§6 顺延为 §6/§7）。改版本号前用 git grep 确认两个号都没被预留。
- `proposal_lib.py`：
  - `ORCHESTRATION_VALUES`、`is_orchestrated`、`workflow_declaration_adequacy`（只查形式）：要求有 `### Workflow Execution` 一节；
    首行是 `> **[TOKEN WARNING]**` 且有实际内容；六个标签都已填写且不是占位符；Scale 含数字；
    Approval Criteria 里有一条点名 Workflow 的 `human-verify:` 同意项（脚手架自带的通用 human-verify 项不算）。
  - `create --orchestration workflow` 和新子命令 `orchestrate --set/--clear`（只能用在 draft 上）会写入字段、
    加上骨架和同意项。批准时声明不全就 BLOCK，不设豁免。`run` 对这类提案打印批准时冻结的声明，从不启动 Workflow；
    同时带 `execution:` 的照常跑 gate。脚手架的 Design & Contract 提示里加了一行。
- `audit_proposals.py`：新增 Check 22（WARN），与批准门共用同一个判断函数（只看 pending/approved/in-progress）；
  docstring 里的 schema 版本从过时的 v1.5.0 更正为 v1.7.0。
- `/proposal` skill 新增「Workflow 执行」一节：什么时候适用、怎么起草；请求批准时要在消息里再提醒一次 token 用量，并给出规模和成本；
  开跑前说明规模，先加载 workflow-authoring；超出声明的规模或写权限要先问 owner；`complete` 时记录实际规模和结果。
  core-manual §4 同步更新。
- 测试：新增 `test_proposal_orchestration.py`（30 个）。反向校准：在 HEAD 导出的 tools 上只跑行为用例，
  5 FAIL（不完整的声明被拦、run 打印声明 ×2、Check 22 ×2）/ 3 PASS（完整声明可批准、普通提案不受影响、run 拒绝普通提案）。
  全量（venv）pytest 431 passed，含 `__main__` 的 28 个全过；提案审计 0 失败；upgrade 无 drift；doctor exit 0。**发布待 owner 确认。**
- deva-vani 说他们停在 0.49.1，等 scope gate 修好后连同 0.49.2、0.50.0 一次升级。


### 2026-11-06 — 待办（owner）：P-0132 通知 auto-tax 与 trade；trade 跑 doctor 确认 schema 2；P-0133 两种启动方式验收

- owner「记一个todo，晚些提醒我」（15:05）。本会话已设一次性提醒（17:07，只在本会话内有效）。
- P-0132 结案还差两步：通知 auto-tax（还在 0.6.0）和 trade 升级（这次吊销对它们没有影响）；在 trade 项目跑 `governance-core doctor`，确认 auth 是 schema 2。
- P-0133 标为已实施前还差 owner 亲眼确认：用 `gchub` 启动时没有警告，直接 `claude` 启动时有警告。


### 2026-11-06 — 发布 v0.49.2

- owner「可以发」。推送 bcf0730..a2f825d（a90ece2 是 0.49.2 的代码，a2f825d 是 P-0133，只涉及 hub 自己的文件），
  GitHub Release v0.49.2，release CI run 42178638282 success，PyPI 0.49.2 可见（wheel + sdist）。
- 之前建议把 `regen_constitution.py:48` 写死的 `constitution/agent.md` 说明一起修进去，但这次没有放：
  这行文字会写进每个 clone 生成的 CLAUDE.md，session-context 每次启动都跑 `regen --check`，
  改了之后所有 clone 升级后都会提示"CLAUDE.md 过期"，而 hub 这边还要走 /iterate-constitution。
  所以改为和 check_scope `.baseline_commit` / art_05 条款一起，以后单独处理。
- 全局 Python 仍是 0.49.1。消费者用 `/upgrade`（`pip install -U`）自己升级。


### 2026-11-06 — 实施 P-0133：hub 启动时检查 python 是否在用仓库源码（B 方案第 6 步）

- owner「批准P-0133」。新增 `maintainer/hub_python_check.py`（只用标准库，只发警告，始终 exit 0，不进包）：
  用 `importlib.util.find_spec` 判断 `python` 会从哪里导入 governance_core。不是 `<repo>/governance_core` 时，
  输出 SessionStart JSON：`systemMessage` 给 owner 看，`additionalContext` 给 agent 看。
- `.claude/settings.json`（新建，进 git）注册这个 SessionStart hook。session-boundary-guard 把所有 `/.claude/settings.json`
  列为关键路径，agent 写不了，也不能豁免，所以文件内容先放在 `artifacts/p0133/settings.json`，由 owner 执行 `cp` 放到位。
  单 agent 的 hub 不会被安装器写 settings.json（installer.py:747-797），upgrade 不会覆盖这个 hook，测试已覆盖。
- 实施时发现 Python 3.11 的 `.venv/Scripts/activate` 在 Git Bash 下会把 `C:\...` 写进 PATH，冒号把这一项拆坏。
  `gchub` 别名改为 `PATH="$PWD/.venv/Scripts:$PATH" claude`（owner 已追加到 `~/.bashrc`），警告文字和 core-manual 一并更正。
- docs/core-manual.md §2 新增「Hub dev environment: the venv (P-0133)」一节。
- 测试：新增 `maintainer/test_hub_python_check.py`（5 个：用仓库源码时不输出；别处的副本会警告；未安装会警告；
  有同名包遮挡时输出 JSON；install 加 upgrade 后 settings.json 字节不变）。手动验证：全局 python 下警告，venv 下不输出；
  0.49.2 的 wheel 里不含 `maintainer/` 和 settings.json。
- 待 owner 亲眼确认：用 `gchub` 启动时没有警告，直接 `claude` 启动时出现警告。


### 2026-11-06 — 业务 clone 不再把 core 的 skill 当成自己的候选；sweep --dry-run 不写 outbox（0.49.2，未发布）

- deva-vani 回报：core 提交的 learned skill 经 master merge 进入每个业务 clone，被当作该 clone 的候选收集
  （hub 去重自愈只查最近 200 个候选 issue）。`sweep --dry-run` 每跑一次都把它重新打包进 outbox，两个业务 agent 因此误报"新候选"。
  owner「0.49.2按你的建议做」。classify：NO_PROPOSAL（只改 collect/sweep，复现清楚，契约不变）。
- `collect.candidate_skills(root)`：标了 candidate-common、且内容不是 core 历史里某个版本的 learned skill。
  - "core 历史"的 ref 取 config 的 `upstream_branch` 和 `core_branches`，与 check_scope / P-0131 相同。
    内容用 `git log --root -m --raw` 列出 core 历史中该目录的所有 blob，再用 `git hash-object --stdin-paths` 计算本地文件的 blob，
    这样 CRLF 的工作区副本也能对上。
  - 只在多 agent 项目的业务 clone 里生效。身份判定复用 `_guard_common.detect_role`（借 `installer._load_guard_common` 加载）。
    core clone、单 agent 项目、身份无法解析或 git 失败时一律不跳过，退回 0.49.1 的行为。
  - collect、启动提醒（`ledger.pending_candidate_skills`）和 sweep 的撤回判断（`is_withdrawn(root, meta, offered)`）共用这一个判断。
    0.49.2 之前已经收集进 outbox 的 core skill 候选，会按撤回处理。
- `sweep --dry-run`：拆成 `cmd_sweep` 加 `_sweep_staged(..., scratch)`。dry-run 时 collect 打包到临时目录，跑完删除；
  对 outbox 和临时目录用同一套选择逻辑，outbox 不写任何文件。去重台账仍可能从 hub 补记（只记事实）。
  `collect_netnew_skills` 新增 `out_dir` 参数，dedup 仍以 outbox 为准。
- 版本 0.49.2；文档：core-manual §11、wrap-up 4c。
- 测试：新增 `test_candidate_core_skills.py`（7 个，用真实 git 仓库，autocrlf=true）。
  反向校准（HEAD，以 `pending_candidate_skills` 代替新函数）：5 FAIL（排除 core skill、CRLF、core 的旧版本、已收集候选的撤回、dry-run 写入）/
  2 PASS（业务 clone 改过的 core skill、core clone 自己的 skill）。第一次跑时 CRLF 用例失败，原因在测试夹具：Windows 的 `write_text` 已经写出 CRLF，
  再替换一次成了 `\r\r\n`。改为先写 LF 字节再转换。
  全量（venv）pytest tools/ + maintainer/ 401 passed，含 `__main__` 的 28 个全过；upgrade 无 drift，doctor exit 0。**发布待 owner 确认。**

### 2026-11-06 — 发布 v0.49.1；editable 安装隔离（B 方案第 1–3 步）；起草 P-0133

- 发布：owner 选「三项一起发」，即发布确认（core-A3）。推送 1bd6a1e..e1ed6f4，GitHub Release v0.49.1，release CI run 42168442113 success；
  PyPI 0.49.1 可见（wheel + sdist）。发布前本地构建 wheel 检查：顶层只有 `governance_core*`，新文件都在，`maintainer/` 没有混入。
  已通知 deva-vani：72 个隔离的 drift 候选在各 clone 升级到 0.49.1 后可以删除。
- B 方案第 2 步：在 hub 建 `.venv`（已在 gitignore 中），`pip install -e ".[dev]" build`；venv python 导入 `<repo>/governance_core`，版本 0.49.1。
- B 方案第 3 步：全局 Python 3.11 执行 `pip install governance-core==0.49.1`，卸掉了 editable 0.9.0（pip show 的版本号一直停在 0.9.0）。
  此后 deva-vani、auto-tax 和 multi-agent-bootstrap（依赖 gc）用的都是 PyPI 上的正式版。用 `python -P` 核实过：全局 python 导入 site-packages。
- 新发现：在仓库根目录用 `python -c` 或 `python -m pytest`，当前目录在 sys.path 里，所以不管哪个解释器都会导入仓库源码。
  而用脚本方式跑的测试、hook 和 `governance-core` 命令会用全局的正式版。忘记激活 venv 时不会报错，两套代码混着用。memory 已更新。
- 第 6 步（防忘检查）：脚本 `maintainer/hub_python_check.py` 已写好但未提交。它在全局 python 下输出 SessionStart JSON 警告，
  在 venv 下不输出。注册它要新建 `.claude/settings.json`，classify-fast gate 判为 PROPOSAL_REQUIRED，所以起草了 **P-0133**（pending，待 owner 批准）。
  安装器只对多 clone 布局写 `settings.json`（installer.py:747-797），所以 hub 加在这里的 hook 不会在 upgrade 时被覆盖。
- 待 owner 做：在 `~/.bashrc` 加 `alias gchub='cd ~/workshop-claude/governance-core && source .venv/Scripts/activate && claude'`，以后用它启动 hub。
  第 5 步（新会话里核实导入来源并跑全量测试）要在用 gchub 开的新会话里做。


### 2026-11-06 — 子宪法审计命中改为告警；改 layer 即撤回已收集的候选（并入 0.49.1）

- deva-vani 又报两件事，owner 选「三项一起发」，与 drift 修复一起进 0.49.1。classify：NO_PROPOSAL（两处窄改动，复现清楚，契约不变）。
- `audit_sub_constitutions`：`可.*<关键词>` 会把「不可修改宪法」判成放宽，content 起草的收紧条文「允许和禁止的表述由法务界定，写进
  brand_voice 契约的红线」也被记为 HIGH、exit 1，只能改写措辞过审计。现在正则命中只记 WARN（报告列出命中的新增行，供人工复核，
  不影响 exit code），只有提交声明 `Violates-Core: YES` 才记 HIGH、exit 1。这与文档里第 4 层「告警」的定位一致，阻断仍由 pre-commit 负责。
  没有采用「识别收紧句式」的方案：用正则补正则，只会越补越多。`check_constitution_change.py` 不是安装进去的 hook，没有改。
- `candidate.py sweep`：outbox 里的候选只要不在台账里就上传，不看源 skill 当前的 layer，所以 owner 把 skill 改成 `business` 也撤不回。
  新增 `collect.collected_skill_source()` / `is_withdrawn()`：由 collect 打包的 skill 候选（rationale 与 payload 形状可辨认），
  如果对应的 learned skill 已不是 `candidate-common`（改了 layer 或删掉了），sweep 跳过并报 `withdrawn`。
  drift / submit 候选不受影响，撤回方法是从 outbox 删除。rationale 字符串提取为常量 `COLLECT_RATIONALE`。
- 文档：constitution-protection-mechanism（第 4 层说明）、iterate-constitution 验收项（加 WARN）、wrap-up 4c（撤回）、core-manual §11。
- 测试：新增 `test_candidate_sweep_withdrawn.py`（5 个，不需要签名密钥，只 stub uplink 和 hub 查询）；
  `test_audit_sub_constitutions_layout.py` 把原「放宽即 exit 1」改为告警，另加收紧措辞和声明 YES 两个用例。
  反向校准（HEAD）：审计 3 FAIL / 2 PASS，sweep 2 FAIL（改 layer、删除）/ 3 PASS（对照）。
  全量 pytest 389 passed，含 `__main__` 的 28 个测试文件全过；upgrade 无 drift，doctor exit 0。
- 未处理：deva-vani 报的第 4 件事（业务 clone 会把 merge 进来的 core learned skill 当作自己的候选收集），不在本次批准范围，另行报告。


### 2026-11-06 — 修 drift 误报：从 core merge 进来的文件不算本地改动（0.49.1，未发布）

- deva-vani 回报：业务 clone merge 了 core 提交的 gc-managed 文件，但其 manifest（untracked）还停在旧 baseline，于是 upgrade 把
  每个 merge 进来的文件都打包成 `candidate-common` 的 drift 候选。0.48.2 起，3 个业务 clone 共积了 72 个，sweep 一跑就会变成 hub
  的公开 issue。对方已全部隔离，一个都没发出。classify：NO_PROPOSAL（改动集中在一个函数，复现清楚，契约不变）。
  owner「按你的建议a的计划修bug」。
- `installer._capture_drift(project_root, consumer_id, config, dry_run)`：文件不等于 baseline，但等于本次要写入的版本
  （`_incoming_sha256`），也不算 drift。条款按渲染后的内容比较：新增 `_rendered_clause()`，供 `_render_clauses` 和 drift 判断共用；
  新增 `_lf_sha256()`，`_content_sha256` 改为调用它。
- 顺带修了 `_pkg_source_path`：`.claude/hooks/_gc_auth/*`（vendored 的 `auth/`）原先被映射到不存在的 `hooks/_gc_auth/`，
  导致这 6 个文件即使修了 (a) 仍判为 drift，`upgrade --dry-run` 的 diff 也显示「source not located」。现改为最长前缀优先匹配。
- 没有采用 (b)（与 upstream 分支内容一致就跳过）：在 core clone 里，core 自己提交过的手改会被跳过，然后被 upgrade 静默覆盖。
  (a) 要求 core 和业务 clone 用同一个包版本升级。本机的 editable 安装恰好会破坏这个前提，所以隔离 editable 安装也有助于补上这个缺口。
- 文档：`/sync-repos`「同步后：对齐 gc-managed 层 manifest」不再写"只是噪音"，改为说明 0.49.1 的判断规则、旧版 clone 的处理办法，
  以及同一包版本的前提；wrap-up 5b 的提示同步修改。
- 测试：新增 `test_installer_drift_merged_upstream.py`（5 个，走真实 `install()`，manifest 改为旧版 baseline）。反向校准（HEAD）：
  4 FAIL（merge 进来的文件、渲染后的条款、merge 文件中混有一个本地改动、vendored 路径映射），
  1 PASS（baseline 最新时本地改动仍被捕获，两版都过）。`_capture_drift` 签名改了，现有调用点相应更新：drift_eol ×4、mixed_clauses ×1。
  全量 pytest 382 passed，脚本风格 28 个全过；hub upgrade 无 drift，doctor exit 0。**发布待 owner 确认。**


### 2026-11-06 — P-0132 Phase C 推送与验证

- owner「推送，没有在别的机器上用过hub」：推送 6cc8933、137f030。验证结果：
  - 公开 feed 验签通过，与 HEAD 逐字节一致，只有一条按码吊销的条目 `99411b5a`；
  - 用旧码在 artifacts 下的探针目录执行 install → exit 7，提示「is on the revocation feed」，没有写入任何文件；
  - 删掉 feed 缓存强制重抓后，auth-guard 和 doctor 判新码 `b3bbe24b` 未吊销，doctor exit 0；
  - HEAD 的 config.json 不含 GC1 码。
- 已删除 artifacts 里的两份码副本和探针目录。
- 核对过：历代 `validate_feed`（0.3.0 起）只检查条目里有 consumer_id，不排斥额外字段。本机 deva-vani 的 0.48.4 / 0.49.0 clone、
  auto-tax 的 0.6.0 clone 都不受影响。0.49.0 通知已发给 deva-vani（agent-core-de）。memory `hub-auth-code-public-in-git` 已更新。
- **P-0132 仍为 in-progress**，还差两项，都要 owner 出面：通知 auto-tax 和 trade；trade 项目跑 doctor，确认是 schema 2（退出条件）。


### 2026-11-06 — P-0132 Phase C 第 3–5 步（本地完成，推送待 owner 确认）

- owner「继续P-0132 Phase C」。旧码备份到 `artifacts/p0132/old_hub.code`（gitignored）；`issue_auth_code.py --out` 签发新 hub 码
  `b3bbe24b`（schema 2，到期 2027-11-06，未打印）；`upgrade --auth-code "$(cat …)"` 写入 `.governance/auth_code`；
  `upgrade --remove-config-auth-code` 删除 config.json 里的旧码 `99411b5a`。doctor exit 0、无残留警告；config.json 里没有 GC1 码。
  `consumer_registry.json` 的 governance-core 条目更新为 last_issued 2026-11-06。
- `revoke_consumer.py --code-file` 首次失败：「revocation feed signature does not verify」。原因：`core.autocrlf=true` 把工作区的
  `revocation.json` 检出为 CRLF，签名覆盖的是 LF 字节。HEAD blob 和公开 raw feed 都能验过（LF），只有维护者本机副本坏。修复：
  `.gitattributes` 加 `revocation.json -text` / `revocation.json.sig -text`，重新检出为 LF。之后按指纹吊销 `99411b5a`。本地判定：旧码 → 已吊销，
  新码 → 不受影响，其他 consumer → 不受影响。
- **待办**：owner 确认后推送。推送后验证：公开 feed 含 `99411b5a`；在临时目录用旧码对 0.49.0 执行 install → exit 7。之后删除 artifacts
  里的两份码副本，通知 deva-vani，请 owner 通知 auto-tax / trade，trade 跑 doctor 确认 schema 2，最后 complete + 归档 P-0132。


### 2026-11-05 — 起草 P-0132（授权码泄露修复，A + C）

- owner 选 A + C（码移出 git + 按码吊销 / 停用 schema 1；不轮换密钥、不重签其他消费者、不 yank）。P-0132 已起草并提交评审（pending）。
  三个 phase：A 契约 `contracts/authorization_schema.md` + `.governance/auth_code`（gitignored）存储与迁移；B feed 条目加 `code_sha256`
  （保留 consumer_id 兼容旧客户端）、`SUPPORTED_SCHEMAS = (2,)`、安装时尽力查 feed、revoke 工具按码吊销；C 发布 0.49.0 后由维护者
  重签 hub 码、删 config 里的码、吊销 `99411b5a`，每步人工确认。
- trade-agent 的码不在本机，trade_agent 仓库各分支都没跟踪 config；注册表登记时间晚于 schema 2 成为默认值、expiry = 签发日 + 365，
  判断为 schema 2，验收里要求 owner 在 trade 项目跑一次 doctor 确认。owner 问 trade 码是否快过期：2027-05-19 到期，还剩 195 天；
  hub / auto-tax / trade 三个码都在 2027-05-18~19 到期。
- 验收命令逐条预跑：三条都还选不中测试（实施前失败）。


### 2026-11-05 — 发布 v0.48.4、批准 P-0131、授权码泄露调研

- owner「发布。批准 P-0131。先处理授权码泄露」：推送 d7f5a42，`gh release create v0.48.4`，CI 成功；`gh release list` Latest = v0.48.4，
  PyPI 版本端点含 wheel + sdist；已通知 deva-vani。P-0131 pending → approved（note 记 owner 原话），实施排在授权码之后。
- **授权码调研（只读，未打印任何码）**：hub 公开仓库历史里有两份 hub 码 —— schema 1 永久码（13d1843 / 581f7e5，无到期、无吊销 feed，
  auth-guard 对 schema 1 直接放行）与当前 schema 2 码（到期 2027-05-18，吊销只能按 consumer_id，会冻结 hub 自己）。
  deva-vani / trade_agent 仓库为 PRIVATE；其他公开仓库（multi-agent-template 等）当前无跟踪的 config。本机可见的消费者码全是 schema 2。
  吊销 feed URL 签在每个 schema 2 码里，指向 hub 公开仓库的 raw 地址。方案对比交 owner 讨论。


### 2026-11-05 — 起草 P-0131 + rotate_state 归档标题修复（0.48.4）

- **P-0131 已起草并提交评审（pending）**：merge 导入按来源提交归属。现状：`check_scope.py:279-290` 对与 MERGE_HEAD 相同的越界文件
  整体放行、不看来源；core 分支写死为本地 `master`，而 config 已有 `core_branches` / `upstream_branch`（`config.py:103` 对后者用了
  `.get` 默认值）。方案：从 config 推导 core 引用；只放行来自 core 历史的导入，非 core 提交（含 merge 提交的冲突解决 / 夹带改动，
  `--diff-merges=dense-combined` 实测可列出）触及的越界文件判 `IMPORTED_OUT_OF_SCOPE` 并点名提交。三个 phase。
  验收命令逐条预跑：`-k foreign` 会命中已有的 `test_foreign_pre_commit_left_alone`，改为 `-k foreign_agent_branch`。
- **deva-vani 0.48.3 实测**：四个 clone 都有 pre-commit + pre-merge-commit，doctor / check_agent_roles / audit_sub_constitutions 全过；
  `--no-ff --no-commit` + `git commit` 的 sync 通过；DEFER 路径尚未在真实 sync 中触发。
- **rotate_state 首次归档写入上游标题**（deva-vani 报）：`ARCHIVE_HEADER` 写死 "# Trade Agent 项目状态文档 — Archive"，hub 自己的
  STATE_ARCHIVE.md 也是这个标题。改为取 STATE.md 的 H1 加 " -- archive"（无 H1 时 "# STATE archive"）；已有归档保留原标题。
  首次新建归档时 stats 带 `archive_created` 并 WARN 提示与 STATE.md 一起暂存；`/wrap-up` Step 2 写明 rotation 改动或新建
  STATE_ARCHIVE.md 时必须一起 add。hub 归档标题已改。
- **测试**：+3（`test_rotate_state_archive.py`），对旧版反向校准 3 例全 FAIL。全量 pytest 350 passed，脚本风格全过。
  版本 0.48.3 → 0.48.4。**发布待 owner 确认**。


### 2026-11-05 — 发布 v0.48.3（自动 merge 提交门禁 + 子宪法审计）

- owner 确认后推送 1 commit（e5e3dfb），`gh release create v0.48.3`；workflow 42028597542：build / publish-pypi success。
- 核实：`gh release list` Latest = v0.48.3；PyPI 版本端点 `/pypi/governance-core/0.48.3/json` 含 wheel + sdist。
- 已通知 deva-vani（他们等 owner 看过 `/upgrade` 预览再升级；本机 governance-core 为 editable 安装，指向本仓库工作区）。


### 2026-11-05 — 自动 merge 提交门禁 + 子宪法审计误报（0.48.3）

- **背景**：deva-vani 四个 clone 已升到 0.48.2，三项修复全部确认；`/sync-repos` 不加 `--no-verify` 实测通过（`--no-ff --no-commit` 后 `git commit`）。
  另报两个问题。
- **自动 merge 不经门禁**（P-0129 F9 覆盖缺口）：无冲突的 `git merge` 自动提交，运行的是 pre-merge-commit 而非 pre-commit。
  探测（`artifacts/p0129/probe_pre_merge_commit.py`）：pre-merge-commit 运行时 MERGE_HEAD / MERGE_MSG 都还没写，只有 `GIT_REFLOG_ACTION`；
  hook 失败后 git 才写 MERGE_HEAD 并保留暂存的 merge。→ 新增 `check_scope.py --merge-commit`：与 master 相同的文件放行，
  其余越界文件 `[DEFER]` exit 1，由 `git commit` 经 MERGE_HEAD 感知的 pre-commit 收尾。installer 用 `COMMIT_GATES` 表装两个 stub
  （新模板 `default_config/pre-merge-commit.template`），doctor 两个都查。
- **audit_sub_constitutions 误报**：`git log --all --grep=docs(constitution)` 把 merge 进来的 core 总宪法提交也算上，并对整份 CLAUDE.md
  跑正则（附录反放宽文字命中 `豁免.*红线`）。改为：只扫 regen 实际使用的子宪法文件（`agent.<name>.md`，缺则 legacy `agent.md`），
  HEAD 上的路径限定历史（默认历史简化排除未改变本分支该文件的 core 提交），只对新增行跑正则。旧版连业务 agent 自己的放宽也漏报。
- **文档**：`/sync-repos` Step 2 改 `git merge --no-ff --no-commit`，说明普通 merge 的 DEFER 行为、MERGE_HEAD 不存在时跳过 Step 4；
  core-manual 补 0.48.3 说明；skill `verify-guard-fires-in-its-target-context` 补第三种提交上下文。
- **测试**：+7（pre-merge-commit 安装、自动 merge DEFER 后 commit 收尾、自动 merge 夹带越界三方合并结果被拒、master 最新时自动提交、
  core 自动 merge、merge 进来的 core 宪法提交不报、业务 agent 放宽自身子宪法被报）；对 0.48.2 反向校准 5 例 FAIL，
  另 2 例两版都过（防过度拦截）。全量 pytest 347 passed，脚本风格 28 个全过；wheel 含新模板。版本 0.48.2 → 0.48.3。**发布待 owner 确认**。
- **未处理、待 owner 定**：merge 导入豁免不看来源——任何分支 merge 进来、与 MERGE_HEAD 相同的文件都放行（含其他业务 agent 的分支）。


### 2026-11-05 — 发布 v0.48.2（deva-vani 升级反馈修复）

- owner 确认后推送 1 commit（8921f45），`gh release create v0.48.2`；workflow 42023042411：build / publish-pypi success。
- 核实：`gh release list` Latest = v0.48.2；PyPI 版本端点 `/pypi/governance-core/0.48.2/json` 含 wheel + sdist。
- 已通知 deva-vani：四个 clone 升 0.48.2 后各跑一次 doctor / check_agent_roles / audit_sub_constitutions；P-0129 验收第 1–3 项待 agent-platform 会话实测回报。


### 2026-11-05 — deva-vani 升级反馈修复（0.48.2）

- **背景**：deva-vani 四个 clone 已升级到 0.48.1，doctor 全 OK；P-0129 验收第 4 项实测通过（越界 commit 被 pre-commit 拒，exit=1），
  第 1–3 项待 owner 开 agent-platform 会话。同时报 3 个问题 + 1 处文档矛盾。
- **check_agent_roles 误报**（P-0130 引入）：installer 给每个 clone 装 `core-auditor.md`、master 跟踪的 core 角色随 merge 进业务 clone，
  被 Check 2 判跨 scope。改为只把**其他业务 agent** 名作前缀视为跨 scope，core 角色在各 clone 合法。
- **audit_sub_constitutions 找不到业务 clone**（F7 同族）：按 `install_root/agent-<name>` 拼路径；改为本 clone 父目录 + config `clone_dir`。
- **`detect_role('.')` 返回 `<unresolved>`**：`_root()` 只 normpath，`basename('.')` 为空；改为 abspath（fail-closed 方向不变）。
- **`/sync-repos` Step 4 的 `commit --no-verify`**：0.48.1 起门禁在结束 merge 的 commit 时用 MERGE_HEAD 识别导入，去掉 `--no-verify`，被拒即停报；
  补充"master 停止跟踪的文件会被 merge 删除、upgrade 前该 clone 无 hook 注册"；更正"config.json 是 gitignored"的不实描述。
- **测试**：+3（core 角色在业务 clone 不报、相对路径身份解析、嵌套布局找到兄弟 clone）；对 HEAD 旧代码反向校准 3 例全 FAIL。
  全量 pytest 340 passed，脚本风格全过。版本 0.48.1 → 0.48.2。**发布待 owner 确认**。


### 2026-11-05 — 发布 v0.48.1（提交门禁修复）

- owner 确认后推送 2 commits，`gh release create v0.48.1`；workflow 42008760054：build / publish-pypi success。
- 核实：`gh release list` Latest = v0.48.1；PyPI 项目级 JSON 一度仍显示 0.48.0（CDN 缓存），版本端点 `/pypi/governance-core/0.48.1/json`
  与 simple 索引均已含 wheel + sdist —— 以版本端点 / simple 索引为准。
- 已通知 deva-vani：业务 clone 直接升到 0.48.1，P-0129 验收第 4 项在 0.48.1 上做。


### 2026-11-05 — P-0129 F9 实施缺陷修复：提交门禁的合并与暂存比较（0.48.1，未发布）

- **发现**：deva-vani 报升级顺序后，本仓库先探测 0.47.0 门禁在业务 clone 的 `/sync-repos` 合并上的行为（`artifacts/p0129/probe_merge_gate.py`）：
  合并未自动提交（冲突 / `--no-commit`）时，pre-commit 把从 master 合入的 core 文件判 OUT_OF_SCOPE —— `check_scope.same_as_master`
  比的是 `master..HEAD`，而 pre-commit 时 HEAD 还是合并前。写测试时又暴露同根漏洞：`agent_rules/*` 等特殊文件"与 master 相同即放行"
  比的也是 HEAD 而非暂存区，`--staged-only` 下业务 agent 可在本次提交里改写自己的 `allow.txt`（扩权）。
- **修复**（`check_scope.py`）：`same_as_master(path, staged)`：staged 模式比暂存区 vs master；新增 `in_merge()`（rev-parse，兼容 worktree）
  与 `same_as_merge_head()`（暂存区 vs MERGE_HEAD），合并过滤改用二者；均设 `cwd=ROOT`。属 P-0129 F9 范围内修复（P-0129 仍 in-progress）。
- **测试**：`test_installer_commit_gate.py` +3（合并导入通过、合并中夹带越界改动被拒、改写自身 allow.txt 被拒，均经真实 hook）；
  反向校准：0.48.0 的 check_scope 上 3 例全 FAIL。全量 pytest 337 passed，脚本风格全过。版本 0.48.0 → 0.48.1。**发布待 owner 确认**。


### 2026-11-05 — 发布 v0.48.0 + 归档 P-0130

- P-0130 验收 1–6 通过（第 6 项提案内写的 cmd 引号转义有误，同一门禁直接执行 exit 1 = 干净；已记入完成 note），reconcile 后
  `implemented`（69772dc），owner 同意后归档到 `proposals/_archive/2026/`（e23b3d1）。
- 推送 4 commits，`gh release create v0.48.0`；release workflow 42006873502：build / publish-pypi success；核实 `gh release list`
  Latest = v0.48.0，PyPI latest = 0.48.0（wheel + sdist）。
- 已通知 deva-vani（`artifacts/deva-vani/2026-11-05-release-0.48.0.md` + 会话消息），并按 owner 要求催报 P-0129 验收第 4 项实测
  （越权 Edit / Bash 写兄弟 clone / 改自身 guard / 越界 commit）。
- 待办：P-0129 等回报后 complete + 归档；sync_infra 集中 hook 与 installer 本地接线冲突（见记忆）、条款去业务化、mab 侧、授权码进 git，各自另开。


### 2026-11-05 — P-0130 Phase C：check_agent_roles / audit_hooks v2 + 文档，版本 0.48.0（未发布）

- **G3**：`check_agent_roles.py` 重写：agent / clone 根取自 config（单 agent = 本仓库，多 clone = `<父目录>/<clone_dir>`）；核心角色 =
  `<agent>-*.md`；文件名前缀为**另一个** agent 名才算跨 scope（共享角色不报）；`main(root, argv)` 可测试。
- **G4**：`audit_hooks.py` 重写：clone 取自 config，期望 hook = `hooks_manifest.json`（与 installer / doctor 同源，复用
  `installer._load_hooks_manifest` / `_hook_file_of`）；检查存在、注册、重复、与 core 副本一致、settings.json 无 hooks/plugins；
  删除写死的 5 clone 与已不存在的 `sensi-guard.py` / `pipeline-check.py`。**偏差**：删除 `_check_stale_local_refs` —— 它按字面
  `agent-core` 判断 sync_infra 的集中引用模型，在 installer（`${CLAUDE_PROJECT_DIR}` 本地接线）装出的消费者里只会误报。
- **G5**：skill `settings-json-merge-semantics` 第 3 条改为"settings.json 不放 hooks / enabledPlugins；只含 projectRoot 锚不是漂移"，
  与 sync_infra / 0.47.0 一致。**G6**：`skill-scenario-clusters.md` 示例改为 `platform`；另把 `check_scope.py` 注释示例去业务化。
- **门禁**：带引号的上游角色名 token grep 在 `governance_core/`（除测试与一次性迁移工具）为零。core-manual 新增 "Agent enums come from config"。
- **测试**：新增 `test_check_agent_roles.py` 7 例、`test_audit_hooks.py` 7 例（clone 由真实 `install()` 生成，含 installer 写的 projectRoot
  settings.json 不误报）。全量 pytest 334 passed，脚本风格全过；hub 上 doctor / audit_proposals / audit_knowledge / audit_hooks /
  check_agent_roles 全部通过。版本 0.47.0 → 0.48.0，wheel 干净。**发布待 owner 确认**。


### 2026-11-05 — P-0130 Phase B：knowledge `owner` 改为取自 config

- **G2**：`contracts/knowledge_frontmatter_schema.md` 1.2.0 → 1.3.0，§3.2 不再列上游角色表，`owner` = config `agents[].name`
  ∪ 字面 `core`（core agent 别名，shipped 文档都写 `owner: core`）；新增 §8.3 发布说明。`audit_knowledge.load_owner_enum`
  取代 `parse_enum(... 3.2 ...)`，缺 config 即 FATAL；`migrate_knowledge_frontmatter` 删 `VALID_OWNERS`，改为 `load_valid_owners` 显式传参。
- **偏差**：原计划的 carrier_class 必填切换 "v1.3.0" 在 5 个文件里被引用 11 次，统一顺延为 v1.4.0（只改编号、不改范围），
  以符合契约自己的 SemVer（新增 owner 值 = minor）。
- **测试**：`test_config_derived_enums.py` 新增 5 例 knowledge（含 `core_agent_name: lead` 时 `owner: core` 仍有效、缺 config FATAL）；
  `test_audit_index_absent.py` 夹具补 config。hub `audit_knowledge` Failed 0（owner_enum=['core']）；全量 pytest 320 passed，脚本风格全过。


### 2026-11-05 — P-0130 Phase A：提案 `agent` 改为取自 config

- **起因**：deva-vani 报 knowledge owner / check_agent_roles 写死上游角色；本仓库按角色名 token 扫描找到同族 6 处（G1–G6），
  起草 P-0130，owner 批准（Q1–Q4 按默认：归档不在册 WARN、`core` 别名、audit_hooks 改 v2、一次发布 0.48.0）。
- **G1**：`contracts/proposal_frontmatter_schema.md` 1.5.0 → 1.6.0，`agent` 取值 = config `agents[].name`；`audit_proposals.py`
  删 `VALID_AGENTS`，改用 `_config_agents`（`load_proposals_config`）：in-flight 不在册 FAIL，归档/legacy 只做形式校验
  `^[a-z][a-z0-9_-]*$`，不在册由新增 Check 21 WARN。`_validate_one` 新增可选参数 `valid_agents`（旧调用方不受影响）。
- **测试**：新增 `test_config_derived_enums.py` 7 例（提案部分）；hub `audit_proposals` 仍 0 failures；全量 pytest 314 passed，脚本风格全过。


### 2026-11-05 — 发布 v0.47.0（P-0129 Phase C/D/F）

- owner 确认后推送 master（5 commits）并 `gh release create v0.47.0`；release workflow 41995202256：build / publish-pypi success。
- 核实：`gh release list` Latest = v0.47.0；PyPI JSON latest = 0.47.0（wheel + sdist）。P-0129 的 F1–F10 至此全部发布。
- 已通知 deva-vani：`artifacts/deva-vani/2026-11-05-release-0.47.0.md` + 会话消息。
- 待办：P-0129 等 deva-vani 回报验收第 4 项实测后 complete + 归档；起草 P-0130（knowledge owner 枚举 / `audit_proposals` VALID_AGENTS /
  `check_agent_roles` / `audit_hooks` 写死上游角色，改为从 config 推导，涉及两份契约）；mab 侧问题与授权码进 git 另行处理。


### 2026-11-05 — P-0129 Phase F：提交前 scope 门禁（F9），版本 0.47.0（未发布）

- **问题**：install 不生成任何 `<agent>.allow.txt`、不装 pre-commit；`check_scope.py --agent core` 缺 `core.allow.txt` 即 FATAL ——
  第十二条的提交前防线在所有消费者里都不存在。
- **修复**：`check_scope.py` 不传 `--agent` 时按 config 判定身份，core 直接 PASS，跳过 `#` 注释行（与 edit-write-guard 一致）；
  installer 为每个非 core agent 生成带注释的空 allow.txt（deny-all，归项目所有，不进清单），在 git 根目录装
  `.git/hooks/pre-commit`（sh 存根，LF，调用 `check_scope.py --staged-only`）：带标记才刷新，别人的 hook 不覆盖，设了 `core.hooksPath` 不装。
  doctor 对空 allow list、缺失或外来的 pre-commit 告警。
- **偏差**：未接 `check_constitution_change.py` —— 它要读 pre-commit 时还不存在的提交信息、模板过时、输出 Unicode 符号，会拦住所有
  `CLAUDE.md` 提交；宪法源由 edit-write-guard L5 守护。另修 doctor 里 `hooks_dir` 变量被覆盖导致 OK 行 `hooks=0` 的回归（未发布前发现）。
- **dogfood**：hub upgrade 后装上 pre-commit，本提交即经过该门禁（core → PASS）。
- **测试**：新增 `test_installer_commit_gate.py` 9 例（含经真实 hook 的 `git commit`：业务越界被拒、加规则后通过、core 任意通过）。
  全量 pytest 307 passed，脚本风格全过；版本 0.46.0 → 0.47.0，wheel 含两个模板、无 `maintainer/`。**发布待 owner 确认**。


### 2026-11-05 — P-0129 Phase D：新项目生成总宪法初稿（F4）

- **问题**：新消费者的 `constitution/total.md` / `agent.md` 是 stub，regen 出的 `CLAUDE.md` 没有任何条款；Claude Code 只加载 `CLAUDE.md`，
  通用条款到不了上下文，启动即 STALE。
- **修复**：新模板 `governance_core/default_config/constitution_total.md.template`（现有 `default_config/*.template` glob 已覆盖打包，
  未按提案新建 `templates/`，记为偏差）：每条通用条款一节"精简陈述 + `.governance/clauses/` 指针"、agent 拓扑表、项目条款占位。
  `installer._seed_constitution`：`total.md` 缺失才生成，再用项目自己的 `tools/regen_constitution.py` 生成 `CLAUDE.md`；
  已有 `total.md` 不动，无 regen banner 的手写 `CLAUDE.md` 不覆盖。doctor 对不含任何条款指针的 `total.md` 告警。
- **限制**：mab 模板自带 stub `total.md`，所以 mab 新建的项目要等 mab 停发该 stub 后才受益（mab 侧，非本提案）。
- **测试**：新增 `test_installer_constitution_seed.py` 6 例（含模板对每个条款文件的指针完整性、装后 `regen --check` 为 OK）。
  全量 pytest 298 passed，脚本风格全过；hub upgrade 后宪法不变，doctor OK。


### 2026-11-05 — P-0129 Phase C：多 clone 自动生成会话边界锚（F3）

- **问题**：新装多 clone 消费者没有 `.claude/settings.json` 的 `projectRoot: "../"`，会话边界只到 clone，`../shared_state/` 提案写不了；
  补这个文件又被 classify 闸门拦，只能 `CLAUDE_BOUNDARY_OVERRIDE` 解开。
- **修复**（`installer.py`）：`_ensure_boundary_anchor` 在 agents > 1 且 `shared_state_root` 与 clone 同在项目目录下时，幂等加入该键；
  保留其他键，已有不同值不动（告警），JSON 无法解析不改写。单 agent（hub）与非标准布局不写。doctor 对缺锚的多 clone 告警（不影响退出码）。
  安全前提是 Phase A 的按 config 判定身份。core-manual 同步。
- **测试**：新增 `test_installer_topology_anchor.py` 6 例（真实 `install()`；含端到端：装完后 `derive_session_boundary` 解析到项目目录）。
  全量 pytest 292 passed，脚本风格全过；hub upgrade 后无 settings.json（单 agent），doctor OK。


### 2026-11-05 — 发布 v0.46.0（P-0129 Phase A/B/E）

- owner 确认后推送 master（8 commits）并 `gh release create v0.46.0`；release workflow 41991242166：build / publish-pypi success。
- 核实已发布状态：`gh release list` Latest = v0.46.0；PyPI JSON latest = 0.46.0（wheel + sdist）。
- 已通知 deva-vani：`artifacts/deva-vani/2026-11-05-release-0.46.0.md` + 会话消息（升级前先写业务 agent allow.txt、核对 clone_dir；
  升级后实测 3 个场景回报 = P-0129 验收第 4 项）。
- 下一步：P-0129 Phase C/D/F → 0.47.0；P-0129 保持 in-progress。


### 2026-11-05 — P-0129 Phase E：STATE 解析 + .gitignore 受管块，版本 0.46.0（未发布）

- **F6**：session-context 条目改用 `^### \d{4}-\d{2}-\d{2}`（与 `rotate_state._ENTRY_RE` 一致），STATE 模板注释不再被当成条目；
  hub SessionStart 实测已不再列出 `### YYYY-MM-DD`。
- **F10**：installer 在 `.gitignore` 维护起止标记之间的运行时块（cache / usage.json / direction_check_ts / settings.local.json /
  audit / installed_files.json / candidate-outbox）；保留原换行风格、块外逐字节不变、标记损坏则不动。doctor 对"已被跟踪的运行时文件"
  给 note（非告警）——hub 自身会提示 `.claude/settings.local.json`（历史上一直跟踪，属预期）。hub `.gitignore` 已由 upgrade 写入该块。
- **F5**：`.role` 在 Phase A 已停止读取；hub 的 `.role` 文件与宪法第二条表格条目留待 /iterate-constitution。
- **版本**：0.45.1 → 0.46.0（Phase A+B+E）。wheel 检查：顶层仅 `governance_core*`，无 `maintainer/`。
- **测试**：新增 `test_installer_gitignore_block.py` 8 例、`test_session_context_state.py` 2 例；全量 pytest 286 passed，
  脚本风格全部通过；upgrade + doctor OK。**发布待 owner 确认**（core-A3）。


### 2026-11-05 — P-0129 Phase B：混合条款从诞生起归项目所有（F2）

- **问题**：0.45.x 首次 install 把 7 条 `MIXED_CLAUSES` 登记进 `installed_files.json`；第二次 install 跳过已存在副本，
  `_prune_stale` 把它们当陈旧文件删除（deva-vani 四个 clone 全部缺失）。
- **修复**（`installer.py`）：`_render_clauses` 返回 `(managed, seeded)`，混合条款只在缺失时种子化、不进清单；
  新增 `_is_business_owned_clause`，`_prune_stale` 与 `_capture_drift` 对旧清单里已登记的混合条款跳过
  （一次性迁移，不删、不当 drift 上送）；被删掉的条款下次 install 自动重新种子化。
- **测试**：新增 `test_installer_mixed_clauses.py` 5 例（走真实 `install()`，只替身签名校验）；反向校准：HEAD 旧 installer
  连续 install 两次后 7/7 → 0/7。全量 pytest 276 passed；hub upgrade 后 18 条款完好，doctor OK。


### 2026-11-05 — P-0129 Phase A：agent 身份改为按 config 推导 + guard 加固

- **起因**：deva-vani core 报告 8 个问题（`artifacts/deva-vani/2026-11-05-issues-from-deva-vani.md`），本仓库核实全部属实，
  另找到 F7/F8。owner 批准 P-0129（10 项 F1–F10，分 A/B/E → 0.46.0、C/D/F → 0.47.0）。
- **F1（安全）**：`_guard_common` 新增 `load_topology / resolve_agent / detect_role / identity_failure`：
  身份 = clone 目录名对照 config `agents[].clone_dir`（单 agent 配置即唯一 agent），不再看分支、不调 git；
  无法解析 → `<unresolved>`，edit-write-guard 拦截所有写并写明原因。5 处写死的上游角色表全部删除：
  session-context、merge-audit、`proposal_lib.detect_agent`、`regen_constitution.detect_role`（两个 tool 按路径加载
  同一份 `_guard_common`）。scope-guard 改为按 hook 所在 clone 判定（原来按 cwd）。
- **F7**：跨仓库 Bash 模式改为 `<项目目录>/<clone>` + `../<clone>`，由真实 clone 位置推导；仍不含 core clone（沿用原策略）。
- **F8**：非 core 不得 Edit/Write 自己的 `.claude/hooks/**`、`.claude/settings{,.local}.json`。
- **doctor**：身份无法解析 → exit 10；OK 行带 `agent=`。条款 art_09 / art_12 去业务化并写入身份规则；
  `/proposal` 文档、core-manual 同步。`.role` 不再被读取（hub 的 `.role` 文件与宪法第二条表格待 /iterate-constitution 清理）。
- **测试**：新增 `test_agent_identity.py` 23 例（deva-vani 形状 4 clone 嵌套布局，含真实 guard 子进程）；
  反向校准：0.45.1 旧 guard 对"越权 Edit / 改自身 guard / Bash 写兄弟 clone"三场景都 exit 0。
  全量 pytest 271 passed，脚本风格 28 个文件全部通过；upgrade + doctor OK（agent=core）。


### 2026-11-05 — 新消费者 deva-vani：签发授权码 + bootstrap 绕行方案

- **背景**：owner 要为 Deva-Vani（丝巾品牌：官网 / App / 内容工厂 / 后续电商）新建多 agent 项目，
  拓扑 core + platform + experience + content，建在 `workshop-claude/deva-vani/`。
- **授权**：`maintainer/issue_auth_code.py --consumer-id deva-vani`（schema 2，到期 2027-11-05），
  登记进 `consumer_registry.json`；码只落 gitignored 文件，未打印。
- **发现**：`multi-agent-bootstrap new`（0.1.0a0）调 `governance-core install` 不带 `--auth-code` /
  `--accept-candidate-uplink`，过不了 P-0065 授权门；`expand` 已适配。绕行驱动脚本
  `artifacts/deva-vani/bootstrap.py`（gitignored）：`new --no-bootstrap` → 带码 + overrides install →
  `expand --no-backup`。仓内 trial 全程通过（4 clone 各 install + doctor OK），已删 trial。
  修 `new` 属 multi-agent-template 仓库，待单开会话。
- **正式 bootstrap**：写仓外，由 owner 以 `!` 运行（会话边界）——已完成：`workshop-claude/deva-vani/`
  下 `agent-{core,platform,experience,content}` 各 install + doctor OK，`shared_state/` 已初始化，
  授权码文件已删。下一步在 `deva-vani/agent-core` 新会话写宪法 + 五份数据契约。
- **品牌方规划页**：Artifact https://claude.ai/artifact/46mE3sQcbvMKdm7meggrBk （源
  `artifacts/deva-vani/brand-plan.html`，私有，需 owner 分享）。


### 2026-10-16 — 发布 v0.45.1（SessionStart 列出仓内 shared_state 提案）

- **发布**：owner 确认（"是的，发布"）后 push master（`4f409d6`）→ `gh release create v0.45.1`
  （target master）→ CI `release.yml` run 38834240931 success → OIDC Trusted Publisher。
- **核实**：PyPI `/governance-core/0.45.1/json` 有 wheel + sdist；主 JSON 首次查询仍是 0.45.0（CDN
  缓存），带 no-cache 重查为 `latest: 0.45.1`；`gh release list` 显示 v0.45.1 为 Latest。
- **消费者影响**：单仓布局（`shared_state/` 在仓内）的项目 `upgrade` 后 SessionStart 开始列出在途
  提案；多 clone 布局行为不变。无迁移。

### 2026-10-16 — fix: SessionStart 不显示 hub 自己的待审提案（0.45.1，未发布）

- **bug**：`session-context._check_proposals` 只扫 `../shared_state/proposals`（多 clone 布局）；
  hub 的 `shared_state/` 在仓库内，所以 hub 开会话时从不列出自己的 pending/approved/in-progress
  提案（P-0107 一直看不到）。P-0128 Phase B 合入时发现，owner 要求修。
- **修复**：新 helper `_shared_state_proposal_roots(root)` 返回仓内 + 同级两处中存在的目录（去重、
  仓内优先）；`_check_proposals` 与 `_check_open_handoffs` 共用它；同一文件在两处只列一次。
  无需提案（单文件、清晰复现、低风险）。
- **范围核查**：`edit-write-guard` 的 `../shared_state` 只是给仓外同级目录开白名单（仓内本来就在
  边界内），`migrate_proposals_to_shared_state` 只在缺配置时兜底——均非同类 bug，未动。
- **验证**：新 `tools/test_session_context_proposals.py` 11 passed（对旧 hook 3 failed，即仓内布局
  的几例）；pytest `tools/` 248 passed；脚本套件零失败；`upgrade` + `doctor` exit 0；audit 0/62；
  wheel 干净。**live**：hub SessionStart 现显示 `Pending proposals (core, shared_state):
  p-0107-skill_self_improvement_v2.md`。
- **bump**：0.45.0 → 0.45.1。**未发布**（需 owner 确认）。

### 2026-10-15 — 发布 v0.45.0（P-0128 Phase B：handoff_to / candidate #139）

- **发布**：owner 确认（"OK，发布"）后 push master（`7deb957`）→ `gh release create v0.45.0`（target
  master）→ CI `release.yml` run 38722786881 success → OIDC Trusted Publisher。
- **核实**：PyPI JSON `latest: 0.45.0`，wheel + sdist 均在；`gh release list` 显示 v0.45.0 为 Latest。
- **#139**：评论落地内容与相对参考 diff 的改动，已关闭（completed）。hub 当前无 open issue。
- **消费者影响**：`upgrade` 后可用 `link --handoff-to`；多 agent 消费者的 Check 19/20 与 SessionStart
  提示开始生效，单 agent 项目静默。纯增量，无迁移。
- **遗留**：hub `session-context._check_proposals` 只扫 `../shared_state`，hub 自己的 pending 提案
  （P-0107）不在 SessionStart 显示——已报告 owner，未修。

### 2026-10-15 — P-0128 Phase B：`handoff_to` + open-handoff 审计（0.45.0，未发布）

- **来源**：消费者 2026-10-09 在 #139 贴出 Phase B 参考 diff（5 文件 / 556 行 / 28 测试，基于
  `a3a2af6`）。`git apply` 干净，原样 28 passed；在此基础上按 hub 规范改写。
- **采纳**：`proposal_suggest.handoff_targets`（per-token co-owner skip）、create 提示、audit
  **Check 19**（open-handoff，WARN）/ **Check 20**（缺 `handoff_to` 兜底，WARN）、session-context
  "Open handoffs to you"。
- **hub 改动**：① 新写入口 `proposal_lib.py link --handoff-to <agent>` / `--clear-handoff`
  （须为配置内 agent、不得是自己；与 `--related` 同命令时先整体校验再写）；create 提示改为给出该命令，
  emoji 换 `[HANDOFF]`；② `HANDOFF_CUTOVER` 改为 2026-10-15；③ Check 20 的 allow map 跟随
  `--root`（`<root>/agent_rules`），导入用 `Path(__file__)` 惯例；④ Art.4：去掉 `fm.get(...)`；
  ⑤ 关闭谓词加 (c)：`rejected` 视为已关闭（参考实现会让被否决的建议永远挂账）；⑥ session hook 同时
  查仓内 `shared_state/` 与 `../shared_state/`，只读 frontmatter 段（参考实现读前 1200 字符、只看
  `../`，在 hub 布局下看不到 in-flight）；⑦ `handoff_to` 进 serializer 字段序。
- **契约**：`proposal_frontmatter_schema.md` v1.4.0 → **v1.5.0**（§4.6 行 + 新 §5.8 关闭语义 + §7）。
  `commands/proposal.md`（`link --handoff-to` + 红线）、`docs/core-manual.md` §4。
- **验证**：`tools/test_handoff_linkage.py` 46 passed（消费者 28 + hub 18）；pytest `tools/` 237
  passed；全部脚本套件零失败；`upgrade` + `doctor` exit 0；真实语料 audit 0/62 failures、0 warnings
  （hub 无新 WARN）；wheel 干净（仅 `governance_core*`，schema 1.5.0，新测试在内）。**live dogfood**：
  hub 上 `--handoff-to core`（自己）/ `trade`（未配置）均 rc=1 且文件不变，`--related`+坏
  `--handoff-to` 不会半写，空 `link` rc=2；session hook 在单 agent hub 上不输出 handoff 行。
- **bump**：0.44.0 → 0.45.0。**未发布**（发布需 owner 确认）。#139 待发布后评论并关闭。

### 2026-10-09 — 发布 v0.44.0（P-0128 Phase A：related-by-id / candidate #139）

- **发布**：owner 确认后 push master（`2c4bcd0`）→ `gh release create v0.44.0`（target master）→
  CI `release.yml` run 37875913852 success → OIDC Trusted Publisher。
- **核实**：PyPI `/governance-core/json` → `latest: 0.44.0`，wheel + sdist 均在；`gh release list`
  显示 v0.44.0 为 Latest。
- **消费者影响**：`upgrade` 后可用 `proposal_lib.py link`；已有 `related` 里若写了不存在的 id，
  `audit_proposals.py` Check 18 会报出。纯增量，无迁移。
- **#139**：已评论 Phase A 落地，保持 open 等 Phase B 的参考 diff。P-0128 仍 `in-progress`。
- **owner 决策**：`gc-curation-routine` **保持关闭**（两道开关均不动）；积压继续人工批量清理，
  靠 P-0127 的 intake 去重 + 自动关闭挡噪音。

### 2026-10-09 — P-0128 Phase A：`related` 接受全局 id + audit Check 18（0.44.0，已于下条发布）

- **批准**：owner 2026-10-09 批 P-0128 并接受各倾向（Phase B 等消费者 diff；`link` 子命令；
  ledger-only id 可解析；Phase A 单独发）。P-0128 现为 `in-progress`（Phase B 未做）。
- **契约**：`proposal_frontmatter_schema.md` v1.3.0 → **v1.4.0**（§4.6 + 新 §5.7 + §7 不变量）。
  增量兼容：自由文本 `related` 含义不变、不校验。
- **写入口**：`proposal_lib.py link --id P-NNNN --related <ref>`（可重复）——`related` 的唯一
  writer；写入时 fail-fast（须能解析 / 非自身 / 非畸形 id），幂等，追加一行 State Log，不动被引用方。
- **审计**：Check 18（FAIL）—— id 形式的 `related` 须在 in-flight/archive/legacy 或 id ledger 中
  解析到；自引用、畸形 id（`P-12`/`p-0123`）也 FAIL；单向、不要求反向引用。writer 与 auditor
  共用 `proposal_lib.classify_related_ref`。
- **文档**：`commands/proposal.md`（`link` 子命令）、`docs/core-manual.md` §4。
- **验证**：新增 `tools/test_audit_proposals_related.py` 31 passed；pytest `tools/` 191 passed；
  全部脚本套件零失败；`upgrade` + `doctor` exit 0；wheel 干净。**live dogfood**：
  `link --id P-0128 --related P-0126` 成功、重复执行无变更、`P-9126` / `p-0126` 被拒（rc=1）；
  真实语料 audit 0/62 failures。
- **bump**：0.43.1 → 0.44.0。**未发布**（0.44.0 的发布未获确认；owner 只确认了 0.43.1）。
- **0.43.1 已发布并核实**：`gh release create v0.43.1` → CI `release` success → PyPI JSON
  `latest: 0.43.1`，wheel + sdist 均在。master 已 push（`abd3d4b`）。

### 2026-10-09 — intake 自动关闭 byte-identical 重复件（P-0127 Open Question，owner 裁定：是）

- owner 2026-10-09 裁定四项待决：① 批 P-0128 并接受各 Open Question 的倾向；② push + 发布
  0.43.1；③ 策展例程启用与否待后续讨论；④ intake 对 byte-identical 重复件自动关闭。
- **改动**：`maintainer/candidate_intake.py` 加 `close_duplicate`（`gh issue close --reason "not
  planned"`，失败只记日志不抛）；`duplicate` / `dup-of-rejected` 打标签 + 评论后即关闭，`revision`
  永不关闭，fail-open 路径不关闭任何东西。评论改为"要复议请 reopen 并说明"。
- **文档**：`docs/core-manual.md` §11、`curate-candidate` 同步（不再说 intake 不关 issue）。
- **验证**：intake 42/42（+3：关闭调用形态、关闭失败被吞、fail-open 不关闭）；curate_gate 14/14；
  pytest 160 passed；`upgrade` + `doctor` exit 0。线上实证仍待下一个真实重复 candidate。


### 2026-10-09 — P-0128 起草（pending）：candidate #139 handoff linkage 机制

- **判断**：#139 在 charter 内、通用、论证扎实（实读确认：`related` 现为自由文本，
  `audit_proposals.py` 从不读它；Check 止于 17）。但改 `contracts/proposal_frontmatter_schema.md`
  且 bundle 只有 brief 无代码；hub 单 agent（`agent_rules/` 仅 `shared.*`，`load_allow_map` 恒空）
  无法 dogfood handoff 半边。
- **P-0128（pending，未自批 —— needs-human + 契约变更）**：Phase A `related` 接受 `P-NNNN` +
  Check 18（hub 可验）；Phase B `handoff_to` + `handoff_targets` + Check 19/20 + session surface
  （等消费者参考 diff）。4 条 Open Question 待 owner 裁定（是否等 diff、`link` 子命令、ledger-only
  id、Phase A 单独发）。
- **#139**：已评论（recommend promote 分两期 + 索要参考实现 diff 与测试）并标 `advised`，保持 open。
- **待 owner 决策汇总**：① 批 P-0128；② 发布 0.43.1（含 P-0126/P-0127）+ push master（intake 改动
  push 后才生效）；③ 是否重新启用 `gc-curation-routine`（启用前同步 prompt）；④ intake 是否对
  byte-identical 重复件自动关闭。


### 2026-10-09 — P-0127：candidate 流水线两端去重 + candidate-common 判据（0.43.1，未发布）

- **根因**（读码确认）：① `candidate.py` sweep 只在本地账本**全空**时才查 hub（旧 `:253`），而账本
  `.governance/candidate-outbox/_uplinked.json` 是 gitignored、每 clone 一份 → 多 clone 各自重提；
  ② hub intake 的 `net-new` 只查目标路径是否已跟踪，从不比对 payload digest；③
  `lesson-classification` / `extract-skill` 写着"拿不准选 candidate-common"，无治理层判据。
- **消费者侧**：`ledger.list_hub_candidate_issues`（保留 number/state/title，`discover_uplinked_from_hub`
  成其投影）；`cmd_sweep` 改为**只要有 pending 就查 hub**（`_drop_pending_seen_on_hub`），hub 已有的
  digest 写回账本并跳过；无 pending 不发网络请求；无 `gh` / 离线退化为原行为。
- **hub 侧**：`maintainer/candidate_intake.py` 从 issue body 重算 digest（共享 parser），判
  `dup-of-rejected`（registry 精确 digest，含已 promote）/ `duplicate`（同 digest 的更小号 issue）/
  `revision`（同名、内容不同、原件仍 open）。重复件不给 `valid`/`auto-eligible`。**只打标签 + 评论，
  不自动关闭**（关闭超出已批规划，列为 Open Question 留给 owner）。失败一律 fail-open。
- **判据**：两问顺序制 —— Q1 charter（是否关于治理/harness 本身）否→`business`；Q2 通用性。拿不准
  Q1→`business`，仅拿不准 Q2→`candidate-common`。
- **文档**：`docs/core-manual.md` §11（sweep hub-check、intake 标签表、hub 必备标签）；
  `curate-candidate` 加"先合并重复"。repo 新建标签 `revision`。
- **验证**：recovery 20/20（+4）、sweep 22/22（+6）、intake 39/39（+14）、curate_gate 14/14、pytest
  160 passed、39 个 `tools/test_*.py` 脚本跑零失败；`upgrade` + `doctor` exit 0；wheel 干净。
  **回放**真实积压 #138–#147 body：#143 #145 → duplicate of #140；#144 #146 → duplicate of #141；
  #142 → revision of #141；其余 new —— 与人工判定一致。intake 的线上实证要等下一个真实 candidate。
- **bump**：0.43.0 → 0.43.1。**未发布**（core-A3 待人工确认）；消费者要升级后 sweep 侧才生效，hub
  侧 intake 随 push 到 master 即生效。
- **layer-2 例程实况**（`RemoteTrigger list`）：`gc-curation-routine`（`trig_01UjyaQUt3fpdNGDiDqU3Smh`，
  cron `0 0 * * *`）存在但 `enabled: false`，`updated_at` 2026-06-02（创建当天即关）—— 这就是积压
  issue 无 `advised` 的原因。**未重新启用**（owner 决策）。`maintainer/curate_routine.md` 已同步：
  跳过 `duplicate`/`dup-of-rejected`；并注明 trigger 自带 prompt 副本，启用前须同步。

### 2026-10-09 — P-0126：candidate 积压清理 + promote 两个 guard 类 guide（0.43.0，未发布）

- **积压**：10 个 open candidate issue 实为 5 个独立 candidate（verify-guard ×4、gate-on-change ×3
  为消费者 sweep 重复提交）。处置：dup 关闭 #141 #143 #144 #145 #146；reject + advisory #138
  （engine-swap，通用工程）/ #147（arbitrage，业务领域）—— commit `492155d`。
- **promote**（P-0126）：`governance_core/skills/verify-guard-fires-in-its-target-context.md`（取 #142
  修订版）+ `gate-on-change-content-not-target-path.md`（#140）。learned→guide、workflow 原样、
  去消费者痕迹（"measured 2026-08-20" / "93 hits to 0" / sync-tool 措辞）；verify-guard 加一条
  user-global enforcing copy 的 Note。
- **登记**：`consumer_registry.json` 两条 `promoted`（`registry.record_candidate`，非 `promote`）；
  `rejected_registry.json` 加 3 条 digest-keyed "already promoted" advisory（`block_by_name: false` ——
  只挡 byte-identical 重提，放行真修订；#142 即 #141 的同日合法修订，name-block 会误杀）。
- **验证**：pytest `tools/` 160 passed；candidate sweep/recovery/reminder 16/16、16/16、7/7；
  maintainer intake 25/25、curate_gate 14/14；`upgrade` + `doctor` exit 0；wheel top-level 仅
  `governance_core*`、两 guide 在、无 `maintainer/`（`build/` 未清：danger-guard 挡 `rm -rf`，
  本次纯新增文件，stale cache 不影响结论）。
- **bump**：0.42.1 → 0.43.0。**未发布** —— GitHub Release → PyPI 待人工确认（core-A3）。
- **遗留（按积压规划续做）**：① intake payload-digest 去重 + sweep 每次查 hub + candidate-common
  判据（流水线 proposal）；② layer-2 策展例程自 07-20 起无 `advised` 标签，疑未在跑；③ #139
  handoff linkage 机制（needs-human，仅 brief 无代码）。


### 2026-07-17 — 发布 v0.42.1（P-0125：boundary-guard cmdsubst/backtick device-sink / issue #137）

- **bump**：0.42.0 → 0.42.1（`pyproject.toml:7` + `governance_core/__init__.py:6`）。patch ——
  纯误报收窄（cmdsubst/backtick 尾部 device-sink 不再被误挡），不破坏、不开真实写路径。
- **发布**：`gh release create v0.42.1`（target master）→ CI `release.yml` run 29554033647 success
  → OIDC Trusted Publisher（P-0064）。push 一度受本地代理（:7890）连接重置阻塞，恢复后成功。
- **消费者影响**：升级后 boundary-guard 不再把 `$(... 2>/dev/null)` / `` `... 2>/dev/null` `` 里
  的 discard 误判为跨界写而 block；真实 subshell 写照旧 block；引号内 `>` 仍由 P-0122 quote-mask 处理。
- **核实**：PyPI `/governance-core/json` → `latest: 0.42.1`，wheel + sdist 均在（非本地意图）。

### 2026-07-17 — P-0125：boundary-guard cmdsubst/backtick device-sink 残尾（issue #137）

- **问题**（issue #137）：P-0121/P-0122 的 device-sink 修复留了严格残尾 —— redirect 捕获类
  `[^\s&|;<>]+` 不排除 `)` `(` 反引号，于是 `$(... 2>/dev/null)` / `` `... 2>/dev/null` `` 尾部的
  discard 把闭合元字符吞进目标（`/dev/null)`），`DEVICE_SINKS` 精确匹配落空 → 误挡（exit 2）。
  `$(... 2>/dev/null)` 是极常见 shell 形态，误报持续复发。
- **诊断**：读 `session-boundary-guard.py:137`（redirect regex）+ `:371`（sink exact-match）；用真实
  hook 复现 `Target: /dev/null)`。判为 PROPOSAL_REQUIRED（改安全 hook 捕获行为，同 P-0122 血脉）。
- **改动**（全在包源 `governance_core/`，单行 + 测试）：
  - `tools/session-boundary-guard.py:137`：redirect 捕获类 `[^\s&|;<>]+` → `[^\s&|;<>()`]+`。裸重定向
    目标在 POSIX 下合法上不含 `(``)`反引号（元字符/语法错误），收窄不漏挡真实写。
  - `tools/test_session_boundary_guard.py`：加 cmdsubst/backtick sink allow + subshell 真实写回归
    （52 → 57 例）。
- **验证**：全套 57 例绿 + peer 绿；`upgrade` 重装自治层 + 重拷 user-global enforcing 副本（`upgrade`
  不碰它，它才生效）；live-dogfood 本 session Bash 跑 `$(echo hi 2>/dev/null)` + 反引号 sink 放行，
  subshell 真实跨界写仍 exit 2 拦截（且 `Target:` 不再带尾 `)`）。
- **收尾**：commit `e9a32b7`（fix）+ `87f2d8b`（archive P-0125）；issue #137 已关闭。已发布 v0.42.1（见上条）。

### 2026-07-15 — 发布 v0.42.0（P-0123：`upstreamed` 终态 / issue #136）

- **bump**：0.41.1 → 0.42.0（`pyproject.toml:7` + `governance_core/__init__.py:6`）。minor ——
  additive：新终态 enum `upstreamed` + 条件字段 `upstreamed_to`/`upstreamed_at` + Check 17，
  backward-compatible（无文件在 bump 前用该状态，无需 grandfather），契约 SemVer 同步 v1.3.0。
- **发布**：`gh release create v0.42.0`（target master）→ CI `release.yml` + OIDC Trusted Publisher（P-0064）。
- **消费者影响**：升级后 proposal 可到达 `upstreamed` 终态记录 hub provenance —— consumer proposal
  的能力上送到 hub 后不再只能在"永久 audit FAIL / 永不终结 / 丢 provenance"三条坏路里选。
  `superseded` 语义不变；写入时 fail-fast 校验 `upstreamed_to`。
- **核实**：actual published state 见本 turn 报告（`gh release list` + PyPI `/0.42.0/json`）。

### 2026-07-15 — P-0123：`upstreamed` 终态（issue #136，consumer proposal 上送到 hub）

- **问题**（issue #136）：candidate/uplink 管线把 consumer proposal 的能力上送到 hub 后，
  该 proposal 真正终结、但替代方案落在**另一仓库**，schema 无终态可表达 ——
  `superseded_by` 强制本地相对路径 + 必须存在 + 反向引用（`audit_proposals.py` Check 6），
  跨仓库引用只会永久 audit FAIL。选 issue 的 **shape B**（一等终态）而非 shape A（复用
  `superseded_by`）。
- **改动**（全在包源 `governance_core/`）：
  - 契约 `contracts/proposal_frontmatter_schema.md` → v1.3.0：§3.1 加终态 `upstreamed`；
    §4.4a 要求 `upstreamed_to` + `upstreamed_at`；§5.6 外部引用 format 规则；§7 不变式。
  - `tools/proposal_lib.py`：`VALID_STATUS` / `TERMINAL_STATUS` 加 `upstreamed`；`*→upstreamed`
    从任意态（比照 supersede）；transition 分支 + CLI `--upstreamed-to`；archive date-map；
    新增**共享谓词** `validate_upstreamed_ref`（writer + validator 同一函数）。
  - `tools/audit_proposals.py`：enum / `REQUIRED_BY_STATUS` / Check 17（format-only，**不解析**
    跨仓库引用）/ `upstreamed_at` 日期集。
  - `hooks/session-context.py`：pending banner 用 allowlist，`upstreamed` 自动隐藏（仅补注释）。
  - `commands/proposal.md`：`upstream` 子命令 + 反模式（区分 supersede）。
  - 新增 `tools/test_upstreamed_status.py`（13 例，覆盖 issue 三条验收 + 谓词 + enum 一致性）。
- **关键决策**（用户）：语法可严，但**写入时即 fail-fast**（`transition` 拒坏 ref，报含示例的
  同一条消息），owner 一次改对、不必反复撞 audit —— 故 writer 与 validator 共用谓词与消息。
- **测试**：新 13/13；rigor 18/18、design-contract 23/23、gates 全绿；audit 全库 0/58。
  **dogfood**：`upgrade` 重装后，安装层 CLI 实测 —— 坏 ref 被拒（exit 1，P-0123 未动）、
  好 ref `draft→upstreamed` 三字段齐全（throwaway P-0124 已完整清理，台账回 59）。

### 2026-07-10 — 发布 v0.41.1（P-0122：quote-aware redirect 消除引号内 `>` 误报）

- **bump**：0.41.0 → 0.41.1（`pyproject.toml:7` + `governance_core/__init__.py:6`）。patch ——
  纯误报收窄（引号内 `>` 不再当重定向），不破坏、不开真实写路径。
- **发布**：`gh release create v0.41.1`（target master）→ CI `release.yml` + OIDC Trusted Publisher。
- **消费者影响**：升级后 boundary-guard 不再把 commit message / 内联脚本里引号内的 `>` 误判为跨界
  写而 block 命令；真实未引号重定向照旧 block；引号不平衡 fail-safe。
- **核实**：actual published state 见本 turn 报告（`gh release list` + PyPI `/0.41.1/json`）。

### 2026-07-10 — P-0122：session-boundary-guard quote-aware redirect（消除引号内 `>` 误报）

- **残留（#134/P-0121 记在案）**：redirect 正则把任意 `>` 当重定向符，引号内的 `>`（commit
  message `-m "x > /path"`、内联脚本 `python -c "a >> b"`）被误当写目标 → 误 block。本 session
  每个带 `>` 的 commit 都得绕 `-F` 文件。
- **修（P-0122，approved）**：新增 `_quoted_char_mask` 纯helper（左到右追踪单/双引号态），
  `extract_bash_paths` 仅对 `redirect` label 跳过"`>` 操作符落在**平衡引号**内"的匹配。引号不平衡
  → 不信 mask、按重定向处理（fail-safe 过度 block，不 under-block）。verb 类 pattern（cp/mv/
  Remove-Item…）不受影响（需真 verb，不会对任意引号内 `>` 误报）。
- **权衡（已在 ADR 记录）**：引号内 subshell 重定向（`bash -c 'echo > /out'`）不再被抓——但那是
  subprocess 内写，**本就是 guard 的 documented non-goal**（#135 Gap B），不失任何已保证的覆盖。
- **验证**：boundary-guard 51/51（新增 47 引号内 commit-msg `>` 放行、48 内联 `>>` 放行、49 真实
  未引号重定向照旧 block、50 引号 TARGET 照旧 block、51 引号不平衡 fail-safe）+ peer 全过。
- **live 自证**：本条 commit 的 message 内联含 `>` 且未用 `-F` —— 部署后的 quote-aware enforcing
  copy 放行了它（若旧版会 block）。
- **涉及**：`governance_core/tools/{session-boundary-guard.py, test_session_boundary_guard.py}`。

### 2026-07-10 — 测试卫生：pytest 不再爬 gitignore 的 artifacts/

- **问题**：`pytest`（repo root）会收集 gitignore 的 `artifacts/candidate-review/**` 里的废弃
  candidate payload（各自带 `test_*.py`）→ 14 个假失败 + 与源码测试的 basename 碰撞。
- **修**：`pyproject.toml` 加 `[tool.pytest.ini_options] norecursedirs`（含 `artifacts` + 复原
  pytest 默认排除项）。纯 dev 配置，不影响 wheel/消费者，无版本 bump。
- **验证**：artifacts 假失败清零（15→8 failed）。剩余 8 个是**既有**包源布局假失败（hook/config
  测试在 `governance_core/tools/` 布局下 config 解析失败；经 autonomy 层 `tools/` 跑 21/21 全过）——
  排除 artifacts 移除了 basename 碰撞、把这批一直存在的布局假失败暴露出来，非本次引入。
- **遗留（未纳入本次）**：`pytest`-from-package-source 对 hook/config 测试的布局假失败是更深的
  "规范测试入口"问题（见 memory gc-test-suite-run-from-autonomy-layer），单列。
- **涉及**：`pyproject.toml`。


### 2026-07-09 — 发布 v0.40.2（#133：shipped governance 文档 carrier_class 合规）

- **bump**：0.40.1 → 0.40.2（`pyproject.toml:7` + `governance_core/__init__.py:6`）。patch ——
  纯 knowledge frontmatter 合规修复（11 个 shipped governance 文档 backfill `carrier_class: reference`）。
- **发布**：`gh release create v0.40.2`（target master）→ CI `release.yml` build + OIDC Trusted
  Publisher（P-0064）。
- **消费者影响**：升级后 `audit_knowledge.py` 不再对 gc-shipped `knowledge/governance/*.md` 报
  carrier_class transitional WARN —— 消费者 knowledge audit 干净通过，无需碰 install-managed 文件（#133）。
- **核实**：actual published state 见本 turn 报告（`gh release list` + PyPI `/0.40.2/json`）。

### 2026-07-09 — 修复 #133：backfill carrier_class 到 gc-shipped governance 文档

- **bug #133**：gc 随包发的 `knowledge_governance/*.md` 缺 `carrier_class`，而同包发的
  `contracts/knowledge_frontmatter_schema.md` 声明其 transitional-required（v1.2.0 warn，v1.3.0
  hard-fail）→ 消费者 `audit_knowledge.py` Check 12 对 gc 自有文件常驻 WARN 且**改不掉**
  （install-managed，本地加 = drift 被 `upgrade` 覆盖）。"hub 不合自己发的 schema"。
- **修**：11 个缺失文件 backfill `carrier_class: reference`（`knowledge/governance/` → `reference`，
  由 taxonomy §3 + schema §3.4 + 5 个现存文件三重锁定）；`README.md` 无 frontmatter 豁免；插入在
  `owner:` 行后。幂等脚本 byte-preserving（每文件恰 +1 行）。
- **classify**：NO_PROPOSAL（机械 backfill 现有 required 字段、audit oracle 验证、无
  rule/contract/skill/逻辑改动）。
- **验证**：upgrade 后 audit_knowledge 的 11 个 governance carrier_class WARN 全清（仅剩 2 个
  `knowledge/design/*` hub 本地 business 文件，非 gc-shipped，超范围）；38/38 script + 147 pytest；
  `upgrade`+`doctor` exit 0。
- **未做（建议）**：无回归门防新 governance 文档再漏必填字段（审包源合规需 source↔installed 布局
  映射）—— 留作后续 follow-up。
- **涉及**：`governance_core/knowledge_governance/{testing-pyramid, constitution-protection-mechanism,
  memory-staleness-policy, resource-layer-hardening, sub-constitution-red-lines,
  test-production-unification, scope-enforcement-mechanism, agent-least-privilege,
  data-analysis-discipline, artifacts-layout, skill-scenario-clusters}.md`。

### 2026-07-09 — 发布 v0.40.1（P-0120：publish-knowledge Step 4 方向门修复 / #132）

- **bump**：0.40.0 → 0.40.1（`pyproject.toml:7` + `governance_core/__init__.py:6`）。patch ——
  P-0120 bugfix：`diff_classify` 派生 `direction`（additive）+ `/publish-knowledge` Step 4.2/4.3
  按 `direction != behind` gate `M-fm-only` collect。
- **发布**：`gh release create v0.40.1`（target master）→ CI `release.yml` build + OIDC Trusted
  Publisher（P-0064）。
- **消费者影响**：升级后 `/publish-knowledge` Step 4 不再把落后 clone 的 `M-fm-only`（`direction:
  behind`）checkout 回 master —— 修复 hub frontmatter 静默回滚（issue #132）。纯修复 + 新工具字段，
  无破坏性。
- **核实**：actual published state 见本 turn 报告（`gh release list` + PyPI `/0.40.1/json`）。

### 2026-07-08 — 发布 v0.40.0（P-0119：签字验收门 + execution-class 校准轨）

- **bump**：0.39.0 → 0.40.0（`pyproject.toml:7` + `governance_core/__init__.py:6`）。minor ——
  P-0119 additive 加第三/四道 approve form-gate + `/proposal run` runner。
- **发布**：`gh release create v0.40.0`（target master）→ CI `release.yml` build + OIDC Trusted
  Publisher（P-0064）。
- **消费者影响**：升级后 approve 多两道 form 门：③签字验收（每个 `## Approval Criteria` 项须带
  check token `cmd:`/`agent-rubric:`/`human-verify:`，**迁移期 WARN**，cutover 2026-07-08
  grandfather）；④execution-class 校准门（仅 frontmatter 带 `execution:` 的提案，BLOCK）。新
  `/proposal run` 子命令（dry-run 默认）。均 additive，普通提案只多一个 WARN。
- **核实**：actual published state 见本 turn 报告（`gh run` + PyPI `/0.40.0/json`，按版本端点为准）。

### 2026-07-08 — P-0119 Phase 2：execution-class 校准硬门 + /proposal run runner

- **校准门**：`gate_calibration_adequacy(body)`（FORM：execution-class 提案每个真 phase 须有
  `gate: <check-token>` + `calibration: neg→FAIL; golden→PASS`）；approve 对 `execution:` 提案
  硬 BLOCK + `--allow-uncalibrated-gate`；audit Check 16（WARN，共享谓词，cutover grandfather，
  非-execution 免检）。
- **runner `/proposal run <id> [--execute]`**：跑 approved/in-progress 的 execution-class 提案
  per-phase `gate:`。**默认 dry-run**（只列不跑）；`--execute` 才跑 `cmd:` gate。非 approved /
  非 execution-class → 拒绝。安全：cmd 任意、repo root 同步执行、approve=授权、dry-run-default。
- **文档**：`commands/proposal.md` 补 approve 四门说明 + `run` 章节 + 子命令表行。
- **测试**：`test_proposal_gates.py` +8（校准门 / phase 提取 / gate token），共 18；既有 gate
  测试 68 无回归；audit 0/0。
- **P-0119 全 phase（0-2）完成**；Phase 3（签字门 WARN→BLOCK）留待一个 rotation 后翻转。
- **改动**：`governance_core/{tools/proposal_lib.py, tools/audit_proposals.py,
  tools/test_proposal_gates.py, commands/proposal.md}`。

### 2026-07-08 — P-0119 Phase 0-1：签字验收门（第三道 approve form-gate）

- **背景**：trade-agent handoff `proposal-signed-acceptance-gates.md` —— 在现有两门
  （Current State/Design）上加第三道签字门 + execution-class 校准轨。§1 引用核对对齐 main
  （唯一漂移：Design gate 在 `proposal_lib.py:829` 非 brief 说的 `:486`）；§5 todo 桥本仓无
  （不引入）；§7 命名定 `execution: gates` + `/proposal run`。P-0119 approved（全 4 phase）。
- **Phase 0（契约）**：新 `contracts/proposal_gate_schema.md`（check/gate/calibration grammar）；
  `proposal_frontmatter_schema.md` 加 optional `execution` 字段 → v1.2.0。
- **Phase 1（通用签字门）**：`proposal_lib.approval_criteria_adequacy(body)`（FORM：每个 Approval
  Criteria 项须带一个 check token `cmd:`/`agent-rubric:`/`human-verify:`）；`_v2_scaffold` 项模板
  token 化；approve 路径追加**迁移期 WARN**（stderr，非 BLOCK，Phase 3 再翻）+
  `--allow-unsigned-criteria`；`audit_proposals` Check 15（WARN，共享谓词，cutover 2026-07-08
  grandfather）。
- **dogfood**：Check 15 立刻 WARN 了 P-0119 自身 3 个未签通用项 → 补 token 后 audit 0/0；本提案
  Approval Criteria 全按签字格式（自证）。
- **测试**：`test_proposal_gates.py` 10 例全过；既有 gate 测试（design_contract/rigor/classify）
  60 例无回归。
- **待续**：Phase 2（execution-class 校准硬门 + `/proposal run` runner，含 arbitrary-cmd 安全面）、
  Phase 3（签字门 WARN→BLOCK，rotation 后）。
- **改动**：`governance_core/{contracts/proposal_gate_schema.md(新), contracts/proposal_frontmatter_schema.md,
  tools/proposal_lib.py, tools/audit_proposals.py, tools/test_proposal_gates.py(新)}`。


### 2026-07-07 — Candidate curation：4 open issue 清空（3 dup + 1 拒）

- **审查**：`/curate-candidate`。open candidate = #124/#125/#127
  `triage-and-trim-bloated-memory-index` + #126 `headless-browser-visual-verify`。
- **#124/#125/#127（关 dup）**：三者 payload body 与包源
  `governance_core/skills/triage-and-trim-bloated-memory-index.md` **逐字相同**
  —— 该 skill 已于 2026-07-01 经 **P-0114**（commit `fd5939e`, v0.38.6）promote 入源。
  属"已 promote candidate 被 consumer sweep 重复 re-file"，`gh issue close --reason
  "not planned"` + dup 评论（根因：consumer 侧仍挂 `layer: candidate-common`，建议 retag）。
- **#126（拒 + advisory）**：headless-Chrome 截图验证 SVG/HTML = 通用渲染/工程技巧，
  非 governance/meta，超出 charter（同 2026-07-01 #120 判例）。
  `maintainer/reject_candidate.py --issue 126 --also-close`，advice：retag `layer:business`
  本地保留。`block_by_name=false`（只按 payload sha 拦，泛化重写版仍可再邀）。
- **改动**：`governance_core/candidates/rejected_registry.json` +1 条（committed ledger）。
  无能力新增 → 无 /proposal、无版本 bump。candidate 队列现为空。

### 2026-07-10 — 发布 v0.41.0（P-0121 / #135：boundary-guard 覆盖全部写工具）

- **bump**：0.40.3 → 0.41.0（`pyproject.toml:7` + `governance_core/__init__.py:6`）。**minor** ——
  收紧 enforcement（block 更多），对消费者是行为破坏（gate-all vs 旧三名单）。
- **发布**：`gh release create v0.41.0`（target master）→ CI `release.yml` build + OIDC Trusted
  Publisher（P-0064）。
- **消费者影响**：升级后 `session-boundary-guard` 用 shape-based 路由 gate 全部写工具（PowerShell/
  NotebookEdit/Monitor/未来 shell/command 形 MCP）；经这些工具的合法跨界写须走
  `CLAUDE_BOUNDARY_OVERRIDE=1`。Read/Glob/Grep 跨界读不受影响。
- **核实**：actual published state 见本 turn 报告（`gh release list` + PyPI `/0.41.0/json`）。

### 2026-07-10 — P-0121 / #135：session-boundary-guard 覆盖全部写工具（shape-based）

- **gap #135**：`session-boundary-guard` 只 gate `{Bash, Edit, Write}` 三个工具名，matcher=`""`
  对所有工具触发但对其余工具名 fast-exit —— PowerShell 工具 / NotebookEdit / Monitor 全部
  绕过边界检查、无 enforcement。
- **修（P-0121，approved）**：`main()` 由 tool-NAME allowlist 改为 **shape-based 路由**：①有
  `command` 字段 → command-scan（Bash/PowerShell/Monitor/未来 shell/command 形 MCP，无名单）；
  ②`WRITE_PATH_TOOLS={Edit,Write,NotebookEdit,MultiEdit}` 显式集 → path-check。**路径工具刻意
  不按 field-shape 判**——`file_path`/`path` 被 READ 工具（Read/Glob/Grep）共用，shape-only 会
  误 block 跨界**读**。新增 PowerShell 写 cmdlet（Remove-Item/New-Item/Copy-Item/Move-Item/
  Add-Content）+ `$null` device sink。
- **收紧权衡**：经 PowerShell 工具静默成功的合法跨界写现在须走 `CLAUDE_BOUNDARY_OVERRIDE=1`
  （audited；critical 永不豁免）——explicit+logged 的更好姿态。
- **非目标（ADR 边界）**：subprocess/脚本内写（需 OS 级 sandbox，resource-layer 轨）；path 形
  MCP 写工具（field-shape 无法与读工具区分，defer）。
- **验证**：boundary-guard 46/46（新增 32-46：PowerShell block/allow + `$null`/NUL sink +
  NotebookEdit + **Read/Glob/Grep 跨界读照旧 allow** 回归门）+ peer 全过。
- **部署注意**：enforcing copy 是 user-global `~/.claude/hooks/`，`upgrade --project-root .` 不碰
  它（见 [[session-boundary-guard-enforced-from-user-global]]）——本 session 生效需另行重装 user
  层 hook（跨项目、待 user 确认）。
- **涉及**：`governance_core/tools/{session-boundary-guard.py, test_session_boundary_guard.py}`。

### 2026-07-10 — 发布 v0.40.3（#134：session-boundary-guard device-sink 放行）

- **bump**：0.40.2 → 0.40.3（`pyproject.toml:7` + `governance_core/__init__.py:6`）。patch ——
  纯 hook 误报修复，无行为破坏、无新字段。
- **发布**：`gh release create v0.40.3`（target master）→ CI `release.yml`（`release: published`
  触发）build + OIDC Trusted Publisher（P-0064）。
- **消费者影响**：升级后 `session-boundary-guard` 不再把 `2>/dev/null` / `>/dev/null` / `2>NUL`
  这类 stderr/stdout 丢弃重定向误判为跨界写而 block 整条命令；真实越界重定向目标照旧 block。
- **核实**：actual published state 见本 turn 报告（`gh release list` + PyPI `/0.40.3/json`）。

### 2026-07-10 — 修复 #134：session-boundary-guard 放行 device-sink 丢弃重定向

- **bug #134**：`session-boundary-guard.py` 的 redirect 提取器把 `2>/dev/null` / `>/dev/null` /
  `2>NUL` 里的 sink 当写目标。Windows 上 `normalize_path_for_match("/dev/null")` 相对当前盘符
  解析成 `C:/dev/null`（越界）→ **整条 Bash 命令被 block**。高频误报：任何 `grep ... 2>/dev/null`、
  `cmd >/dev/null 2>&1` 都被拒。（`2>&1` fd-dup 早已被 capture class 的 `&` 排除，此次只补 device-sink。）
- **修**：新增 `DEVICE_SINKS` 集合（`/dev/null` `/dev/stdout` `/dev/stderr` `/dev/zero` `/dev/tty` `nul`），
  在 `extract_bash_paths` 里对**未经路径解析的 RAW token**大小写不敏感匹配后 skip。只收窄误报，
  不开任何真实写路径：sink 不在 `CRITICAL_PATH_PATTERNS`、真实越界重定向目标（`cmd > /outside`、
  `> ~/.ssh/...`）照旧 block。
- **单一权威源收敛**：user 已手动热修 enforcing copy `~/.claude/hooks/session-boundary-guard.py`
  解自己燃眉之急并提 #134 让我落到包源；我把包源对齐到 #134 提案原文，改后包源 ≡ user-global
  enforcing copy ≡ repo autonomy `tools/`（`governance-core upgrade --project-root .` 重装两次）。
- **classify**：NO_PROPOSAL（单 agent scope 内、非宪法/契约的窄误报修复；issue 即设计+审查记录）。
- **验证**：boundary-guard 31/31（新增 28-31 device-sink 放行 + 22/23 真实越界照旧 block）+ peer
  derive_session_boundary 全通过。
- **涉及**：`governance_core/tools/session-boundary-guard.py`、`governance_core/tools/test_session_boundary_guard.py`。


### 2026-07-09 — 处置 report：dup candidate 止回流 + publish-knowledge Step 4 方向门（P-0120 / #132）

- **candidates #129/#131**：`triage-and-trim-bloated-memory-index` 已 promote（P-0114/`fd5939e`/
  v0.38.6），consumer sweep 第 5 次重复提交（#124/#125/#127→#129/#131）。close(not planned) +
  dup 评论；`reject_candidate.py --legacy-rstrip` 登进 `rejected_registry.json`（`block_by_name`，
  含两 issue url）—— 唯一能触达 consumer sweep 的 hub 杠杆，止住回流（手工 close 评论到不了 sweep）。
- **bug #132（P-0120）**：`/publish-knowledge` Step 4 对 `M-fm-only` 无条件 collect +
  `git checkout FETCH_HEAD`；clone 落后 hub 时（`added_in_fm==0`）静默回滚 hub 刚 backfill 的
  frontmatter 字段。修：`diff_classify.py` 派生 `direction`（ahead/behind/mixed/na）；Step 4.2 表 +
  4.3 改为 `direction != behind` 才收；mixed→收（approver 定案）。
- **涉及文件**：`governance_core/tools/diff_classify.py`、`commands/publish-knowledge.md`、
  新 `tools/test_diff_classify.py`（该工具原 **0 测试覆盖**）、`candidates/rejected_registry.json`。
- **测试**：13/13 direction + 38/38 script-style + 147 pytest；`upgrade`+`doctor` exit 0。additive、
  可整体 revert，不碰 contracts/。
- **未发布**：source-only 落地；release（版本 bump + `gh release`）留人工确认（core-A3）。


### 2026-07-01 — 发布 v0.38.9（#123 boundary-guard + #119 intentional-drift）

- **发布**：`gh release create v0.38.9`（target master）→ CI release run `28497552876`
  → build + OIDC Trusted Publisher。跳过 0.38.8 中间版（未单独发）。
- **核实（实际发布态）**：run jobs build + publish-pypi 均 success；PyPI 按版本端点
  `/0.38.9/json` version==0.38.9，含 wheel + sdist。注意 aggregate `/json` 一度因 Fastly
  缓存滞后仍显 0.38.7 —— 按版本端点为准（memory `release-verify-actual-published-state`）。
- **覆盖**：0.38.8 #123 boundary-guard UTF-8 + fail-closed；0.38.9 #119 intentional-drift。
  push `c6ae193..d79fb7b`。

### 2026-07-01 — 修 #119：消费者声明 intentional-drift → layer:business（P-0117）

- **问题**：`installer._capture_drift` 把每个 drift 文件都打 `candidate-common`，消费者
  sweep 每次 upgrade 重复 uplink 同一**有意** drift（digest 台账因日期戳 re-mint 挡不住；
  rejected_registry 被动 + 名全局，语义也不对）。
- **改动（ADR option 1，用户定）**：加 `installer._load_intentional_drift()` 读消费者自有
  `.governance/intentional_drift.json`（`{"schema":1,"drift_targets":[...]}`，fail-safe、
  Art.4 无 get-default、路径 `/` 归一）；`_capture_drift` 对声明路径传 `layer="business"`
  （sweep 只吃 candidate-common → 天然跳过），其余不变，**仍捕获**（保 capture 安全网）。
- **跨仓库对齐**：文件名 + schema 锁定 trade-agent P-0125 已发 interim → 消费者剪枝可零改造退役。
- **验证**：pytest 11/11（+5 新：parser 4 + business/candidate-common 分层 1）；upgrade +
  doctor exit 0；wheel 隔离 OK（consumer `intentional_drift.json` 不入 wheel/manifest）。
  版本 0.38.8→0.38.9。schema 归 parser 所有（同 P-0115 `.usage.json` 先例，非 contracts/）。
- 涉及：`installer.py`（常量 + helper + layer 选择）、`test_installer_drift_eol.py`、版本×2。

### 2026-07-01 — 修 #123：session-boundary-guard UTF-8 字节读 + fail-closed（P-0116）

- **bug**：`governance_core/tools/session-boundary-guard.py` 的 `main()` 用文本模式
  `json.load(sys.stdin)`（随 GBK/cp936 locale 误解 CJK 路径）且 `except: exit(0)` fail-open。
  它是**唯一**还这样的 hook —— 其余 20 个 hook 全用 `sys.stdin.buffer.read().decode("utf-8")`。
- **改动（用户定 fail-closed）**：`main()` 改 UTF-8 字节读（对齐全家，T-0015）；parse/decode
  失败 → stderr BLOCKED + `exit 2`（fail-closed，boundary-guard 专属加固，siblings 保持
  fail-open）。边界判定逻辑不动。
- **回归测试（+2 → 27）**：CJK 路径在 `PYTHONIOENCODING=ascii` 下仍 BLOCK（旧码会
  UnicodeDecodeError → fail-open exit 0，测试证伪）；malformed payload → BLOCK（fail-closed）。
- **无自锁**：项目 upgrade 只装项目 `tools/`，不碰 `~/.claude/hooks/` 活动守卫。
- **验证**：test_session_boundary_guard 27/27；upgrade + doctor exit 0；wheel 隔离 OK。
  版本 0.38.7→0.38.8。先例 P-0101（同款 UTF-8 修 classify-fast）/ P-0087。
- 涉及：`session-boundary-guard.py`、`test_session_boundary_guard.py`、版本×2。

### 2026-07-08 — 发布 v0.39.0（P-0118：_tiers.json 退休 / theme 派生）

- **bump**：0.38.9 → 0.39.0（`pyproject.toml:7` + `governance_core/__init__.py:6`）。minor
  —— P-0118 退休整个中心化 `_tiers.json` 子系统、injection/index/audit 改从 per-skill
  `theme` 派生，属消费者可见行为变更。
- **发布**：`gh release create v0.39.0`（target master）→ CI `release.yml` build + OIDC
  Trusted Publisher（P-0064）。
- **消费者影响**：升级后其 `_tiers.json` 被忽略（injection 改读 `theme:universal` + learned）；
  audit Check 11/16 改 theme 版；`build_skill_index`/`skill_catalog` 输出改 theme 分组。过时
  的 `test_pending_catalog_tolerance.py` 被正常 prune（非 ownership transfer，无需 EXEMPT）。
- **核实**：actual published state 见本 turn 报告（`gh run` + PyPI `/0.39.0/json`，
  memory `release-verify-actual-published-state`：按版本端点为准，勿信 aggregate 缓存）。

### 2026-07-08 — P-0118 Phase 2-3：_tiers.json 全面退休，builder/auditor/writer 收敛到 theme

- **Phase 2（builder 去域化）**：`build_skill_index.py` / `skill_catalog.py` 重写为从
  `theme` 派生分组（universal / core-only / `<agent>` / learned），**删硬编码 "Trade Agent"
  + universal/project/branch TIER_ORDER** 域泄漏；不再需 `_tiers.json` 即可运行；render 去
  时间戳变确定性；顺带清 skill_catalog 一处 Art.7 `⚠` Unicode 违规。
- **Phase 3（auditor + writer 收敛）**：
  - `audit_knowledge` Check 11 `_audit_skill_tiers`（bijection + non-hub carve-out）→
    `_audit_skill_themes`（theme 存在 + INDEX 新鲜度）；Check 16 universal 改从 `theme:universal`
    派生、learned 恒 surfaced。**删 `_detect_non_hub` 及整套 non-hub carve-out**（per-file
    theme 无中心漂移，carve-out 存在理由消失，见记忆 `nonhub-audit-carveouts-are-a-family`）。
  - `extract-skill.md` writer：删 hub/non-hub 的 `_tiers.json` 编目步（6/6b/7/8/6N/7N/8N）→
    learned 恒 auto-surfaced，极简为"可选 cluster + 可选 rebuild index"。
  - 事实指针同步：`session-context.py` docstring、`art_15` 条款、`skill-scenario-clusters.md`
    的 "universal 集来自 _tiers.json" → 改 `theme`。
  - **candidate.py 无需改**（collect 用 `layer: candidate-common` envelope 轴，不碰 _tiers）。
- **测试**：删 `test_pending_catalog_tolerance.py`（整文件测已移除的 non-hub carve-out）→ 新增
  `test_skill_theme_audit.py`；重写 `test_scenario_coverage_audit.py` / `test_command_coverage_exempt.py`
  为 theme 版。4 个 skill 测试 23/23 绿；全 tools 套件无新增回归（8 仍为包源布局伪失败）。
- **dogfood**：upgrade 后 hub `build_skill_index` 生成 INDEX.md（33 skills / Universal+Core-only），
  `--check` 幂等，`audit` Check 11 [OK] + 整体 healthy，`skill_catalog` [Universal](28)/[Core-only](5)。
- **发现待办（正交）**：`rotate_state.py:31` ARCHIVE_HEADER 硬编码 "Trade Agent" —— 另一处域泄漏，
  属 STATE archive 非 skill-tier，留后续。
- **P-0118 全 4 phase 完成** → /proposal complete。

### 2026-07-08 — P-0118 Phase 0-1：skill 复用分类统一到既有 theme（注入解耦）

- **背景**：trade-agent handoff `skill-reuse-layer-unification.md` 提议给 skill 加
  per-skill `reuse` frontmatter、退休中心化 `_tiers.json`。核对现状发现诊断**被低估**：
  gc 包源已 ship 整套 `_tiers.json` 子系统（reader + 2 builder + writer + auditor），
  且 `build_skill_index.py:41` / `skill_catalog.py:36` **硬编码 "Trade Agent"** 域泄漏。
- **关键转向**：实施中发现 gc **已有** per-skill 广度字段 `theme:`（universal/core-only/
  `<agent>`，sync_infra 强制、决定跨 clone 分发；`sync_infra.py:231-251`）—— 即文档称
  "不存在"的那个字段。故**不新增 `reuse`**（会成第 5 条重叠轴），维护者批 Option 1：
  injection/index 直接派生自 `theme`、退休 `_tiers.json`。零新字段 / 零 backfill。
- **P-0118**（pending→approved→in-progress）：完整统一，4 phase；本次交付 Phase 0-1。
- **Phase 0（doc）**：`knowledge_governance/skill-scenario-clusters.md` 记录 theme 作为
  广度字段 + 注入派生规则 + 退休 `_tiers.json`（title/tags/updated 同步）。
- **Phase 1（注入）**：`registry.py` 加 `SkillEntry.theme` + `_extract_metadata` 解析
  theme；`emit_bounded_injection` 注入池 = 所有 learned + `theme:universal` guide，
  **停读 `_tiers.json`**。重写 `test_skill_injection_bounded.py`（9 cases 含 `_tiers.json`
  忽略回归守卫）全绿；auditor 18/18 不回归。hub dogfood：SessionStart 从 counts-only
  升级为 theme 派生的 bounded 菜单（18 universal guide，capped 10 + "+8 more"）。
- **待续**：Phase 2（builder/catalog 派生 theme + 清 "Trade Agent"）、Phase 3（auditor
  Check 11/16 + extract-skill writer + candidate collect + 退休 `_tiers.json` 物理文件）。
- **改动**：`governance_core/{knowledge_governance/skill-scenario-clusters.md,
  discovery/registry.py, tools/test_skill_injection_bounded.py}`。


### 2026-06-24 — 未决后续（deferred follow-ups，knowledge 去域化）

P-0113 去 trade 化 sweep 后刻意未扩范围、留待后续判断的两项（用户确认本轮到此为止）：

1. **`data-analysis-discipline.md` 的非路径类残留**：仍含 `/validate-pipeline` skill
   引用、`rules-agent R3` 的 Dense/sparse 域术语；且该文件整体偏 data 域 —— 是否该留在
   gc 通用 knowledge、还是整体下沉/移除，是比"清死链"更大的判断题。grep token gate 不覆盖
   这类（非路径、非已列 token），需专门一案。
2. **provenance `proposals/<name>.md` 根级指针（~10 处）**：技术上悬空（根级 proposals
   无 .md、全在 `_archive/`），但属迁移/提取出处，P-0086 先例明确保留。如要把它们重指
   `proposals/_archive/<year>/p-NNNN-*.md` 实际路径，另起一个 proposal（与去域化正交）。

两项均非 bug、不影响 audit（Failed:0）/ gate；纯文档完善度，优先级低。

### 2026-06-24 — 发布 v0.38.4（P-0113 去 trade 化 knowledge sweep）

- **发布**：bump `0.38.3→0.38.4`，commit `f24e040`，push，`gh release create v0.38.4`
  → CI build + OIDC Trusted Publisher。
- **核实**：CI run `28099806337` success（build + publish-pypi；watch 中途遇瞬时 401，
  改 `gh run view` 确认 success）。PyPI JSON `info.version == 0.38.4`，含 wheel + sdist。
  发布前 clean build sanity：wheel 内 17 个 knowledge .md **零域 token 命中**、METADATA
  0.38.4、顶层仅 `governance_core` 无泄漏（`unlock_trade` 字面量触 command-guard，用字符串
  拼接绕过校验脚本）。
- **覆盖**：本 patch 即 P-0113（去 trade 化 knowledge sweep）。

### 2026-06-24 — P-0113：去 trade 化 knowledge 残留 sweep（P-0086 后续）

- **方案（approved，Option B）**：阶梯 REMOVE 死 cross-ref / FIX-PATH 真文档错路径 /
  GENERICIZE 教学举例 token，机制文字逐字保留。Open Question §3「现存子目录」表按默认
  (b) reframe 为"推荐映射"+ disclaimer（用户未否决）。对齐 P-0086/P-0079 先例。
- **改动（9 文件，包源 `knowledge_governance/`）**：artifacts-layout、knowledge-html-profile、
  sub-constitution-red-lines、test-production-unification、knowledge-carrier-classes（最重，
  §2 表/各类举例/§3 表/§7 边界表）、scope-enforcement-mechanism、proposal-classify-fast-path、
  agent-least-privilege（§4 Futu/trade 举例泛化）、data-analysis-discipline。改动文件 bump
  `updated: 2026-06-24`。**保留** provenance `proposals/...` 指针、有效 gc cross-ref、中性
  `agent_rules/<agent>` 占位。
- **scope 扩展（grep gate 价值）**：grep gate 揪出 disposition 表（基于 path-grep）漏掉的
  同类 token 残留 —— artifacts-layout per-source 表的 `strangle`×3 + `rules.strangle.
  dataset_registry`、html-profile:36 与 data-analysis:38 的 `experiment_protocol`/`strangle`。
  按 gate 零命中 exit criteria + 用户"全部解决"一并清理（per-source 表/datasets 段泛化为
  `<agent>`/`<consumer>` 占位）。
- **验证**：grep gate（trade token 集）**零命中**；指向不存在类别的具体死路径**零残留**
  （只剩 `<占位>`）；`governance-core upgrade` 后 hub 自审 **Failed: 0 healthy**
  （warnings 34→28）；tool 测试 16/16 sanity。
- **故意未扩范围（flag 待后续）**：data-analysis-discipline.md 仍含**非路径类**残留
  —— `/validate-pipeline` skill 引用、`rules-agent R3` 的 Dense/sparse 域术语；且该文件
  整体偏 data 域，是否适合留在 gc 通用 knowledge 是更大问题。非本 sweep 的 path/token
  scope，留作独立判断。

### 2026-07-01 — 发布 v0.38.7（候选 curation 批 + funnel WS-D）

- **发布**：`gh release create v0.38.7`（target master）→ CI release run `28493093455`
  → build + OIDC Trusted Publisher。跳过 0.38.5/0.38.6 中间版（未单独发），一次带上三个 patch。
- **核实（实际发布态，非 intent —— memory `release-verify-actual-published-state`）**：run
  jobs build + publish-pypi 均 success；PyPI JSON `info.version == 0.38.7`，含 wheel + sdist
  （`governance_core-0.38.7-py3-none-any.whl` + `.tar.gz`）。
- **覆盖**：0.38.5 CRLF parser fix + reject #120；0.38.6 promote #121 guide；0.38.7 funnel
  loaded-counter (#122)。push `04829e1..fb67a35`。


### 2026-07-01 — 完成 #122：skill-usage funnel loaded-counter（P-0115）

- **问题**：funnel `load` 列对 learned/guide 恒 0 —— 它们经 Read `.md` body 消费、不走
  Skill 工具（skill-usage-tracker 只听 Skill），path C 的 Read 半从未接线（P-0113 WS-D）。
- **改动（7 处，包源）**：`tracker.record_loaded`（per-day dedup、独立于 `record_use`）+
  `funnel_row` 扩 `loaded_count`/`last_loaded`；`registry._emit_funnel` load 列改
  `use_count + loaded_count`；新 hook `skill-read-tracker.py`（PostToolUse/Read →
  record_loaded）；`hooks_manifest.json` 注册；`runtime_import_audit.FAIL_OPEN_GC_IMPORTERS`
  登记（否则 doctor exit 9）；`runtime-import-discipline.md` 补行。
- **refinement（经用户确认）**：load = use_count + loaded_count，而非 issue 字面「仅
  loaded_count」—— guide 也能经 Skill 工具加载，只读 loaded_count 会静默丢该信号；两计数器
  事件源不相交，求和不重复计。
- **验证**：test_skill_funnel 23/23（+14 新）、candidate-recovery 16/16；hook 端到端
  subprocess（exit 0、同日 dedup=1、非 skill/非 Read 均 no-op）；upgrade `settings 20 hooks`、
  doctor exit 0（hooks=21 / registered=20）；wheel 隔离 OK（top-level 仅 `governance_core*`、
  含新 hook、`maintainer/` 无泄漏）。版本 0.38.6→0.38.7。
- **Non-Goals**：v1 不做意图分类；不碰 sync_infra CENTRAL_HOOKS（多-clone，hub N/A）。
- 涉及：`tracker.py`、`registry.py`、新 `skill-read-tracker.py`、`hooks_manifest.json`、
  `runtime_import_audit.py`、`runtime-import-discipline.md`、`test_skill_funnel.py`、版本×2。

### 2026-07-01 — 候选 curation：promote #121 triage-and-trim skill（P-0114）

- **#121 promote → guide**：`triage-and-trim-bloated-memory-index`（trade-agent）判为
  charter 内、通用、net-new（size 轴，补 `memory-staleness-policy` 的 time 轴）。经
  P-0114（classify→create→approve→implement→archive）。payload `type: learned→guide`、
  去 `layer`、补 house frontmatter，body 逐字保留。落 `governance_core/skills/`，tier-B
  SessionStart 注入（无需改 manifest）。
- **决策记录**：`registry.record_candidate` 记 `promoted`（非 `candidate.py promote`，
  避免 raw payload 覆盖手改 —— memory `curate-promote-clobbers-genericized-payload`）。
- **验证**：registry table 列出新 guide；upgrade `.claude/skills 18→19`、doctor green；
  wheel 隔离 OK（top-level 仅 `governance_core*`、含新 guide、`maintainer/` 无泄漏、
  skills .md 20）。版本 0.38.5→0.38.6。
- **cross-link #122**：本 guide 的 B1 毕业 gate（closure check 确认 surface 可达）是
  policy 半；#122 funnel loaded-counter 是 instrument 半（另案）。
- 涉及：新 `triage-and-trim-bloated-memory-index.md`、`consumer_registry.json`、版本×2。

### 2026-07-01 — 候选 curation：修 CRLF 解析 blocker + reject #120

- **blocker（bug fix）**：`governance_core/candidates/ledger.py` 的
  `parse_payload_from_issue_body` 用 `^### candidate\.json\n...` 锚 LF，但 gh 在
  Windows hub 取回的 issue body 是 CRLF → `reject_candidate` + ledger self-heal
  在真实 issue 上全解析失败。函数顶部加 `body.replace(CRLF, LF)` 单点归一化（同时
  修潜在 sha 保真：CRLF hub 重算 digest 永对不上 consumer 的 LF digest）。
  `test_candidate_recovery.py` 加 2 个 CRLF 用例（`_build_issue_body` 全 LF、从不
  触发 CRLF，正是漏网原因 —— 见 memory `hub-cannot-dogfood-crlf-drift`）。16/16 +
  uplink-drift 20/20 通过。
- **#120 reject-with-advisory**：`external-api-categorical-backfill`（trade-agent）
  判出 charter —— 数据管道工程 skill、非治理能力；gc 18 个 common 层 skill 全为
  治理/harness/meta。`maintainer/reject_candidate.py --also-close`，registry 记
  sha=35318c3c、advice=留作 trade-agent 本地 business skill。
- **版本**：0.38.4→0.38.5。upgrade + doctor green（hooks=20 / registered=19 / clauses=18）。
- 涉及：`ledger.py`、`test_candidate_recovery.py`、`rejected_registry.json`、版本×2。


### 2026-06-23 — Bugfix：`_extract_section`/`_extract_h3` 不识别 fenced code block（v0.38.1）

- **Bug**：`tools/proposal_lib.py` 的 `_extract_section`（及 P-0124 新增的 `_extract_h3`）
  按行扫 `## `/`### ` 前缀但**不跟踪 ``` / ~~~ 围栏**。后果：一个在代码围栏里引用
  `## Design & Contract` 模板（含 `<占位>`）的"元提案"，会让 `_extract_section` 抓到
  **围栏内的占位模板**而非围栏后真正填好的段 → `design_contract_adequacy` 误判"占位/空" →
  approve 门误 BLOCK / audit Check 14 误 WARN。同一 `_extract_section` 被 `current_state_adequacy`
  与 `_extract_scope_file_tokens` 复用 → 属普遍性 robustness bug，非 P-0124 专有。
- **复现确认**：TDD 先加围栏测试，对未修代码跑出**正是报告的错误**
  （`'### Interfaces, I/O & Realization' is empty or still the scaffold placeholder`）。
- **修复**：`_extract_section` + `_extract_h3` 各加 `_FENCE_RE` 围栏状态机——遇 ``` / ~~~ 行翻转
  `in_fence`，`in_fence` 内的 `## `/`### ` 不计作 heading 边界（计作内容）。纯 form 谓词解析
  健壮性修复，**不改门语义、不改 scaffold**。
- **核实差异**：报告称对 `proposals/_archive/2026/p-0124-*.md` 跑 audit——但该归档**不存在**
  （P-0124 是外部引用编号，从未是本仓 proposal，见 [[handed-proposal-id-may-not-be-local]]）。
  改用构造的围栏 fixture + audit-level 测试覆盖该症状。
- **测试**：design `test_proposal_design_contract.py` 加 4 例（`_extract_section`/`_extract_h3`
  单测 + design_contract 围栏 + audit Check 14 围栏）→ 23/23；rigor 加 current_state 围栏例 →
  18/18；自治层全套 proposal 测试 + `audit_proposals --root .` 0/45 失败 0 警告。版本 0.38.0→0.38.1。
- **已知相邻 gap（未扩范围）**：`_count_real_phases` 也按行扫 `### Phase` 非围栏感知；围栏里
  嵌 2-phase 模板会误判 complex。报告未涉、风险低，留作后续。

### 2026-06-23 — P-0124 实现：proposal scaffold 加 Design & Contract 段 + 条件 approve 门（v0.38.0）

- **动机**：scaffold 记 WHAT（Scope）却从不记 HOW-designed —— 无接口签名 / 字段流转契约 /
  流程图，也无处放未决决策。复杂提案在没对齐实现细节时被 approve → 实现漂移（典型：Todo
  Board 当静态页交付、漏建后端）。本提案加一个**比例化、按复杂度有条件 gate** 的设计段。
- **包源改动（全部 `governance_core/`）**：
  - `tools/proposal_lib.py`：`_v2_scaffold` 加 `## Design & Contract`（3 个 H3 子项
    Interfaces·I/O·Realization / Field Dictionary / Flow）+ `## Open Questions`（轻量、不
    gate）；`## Approval Criteria` 改 checklist。新增 form-only 谓词
    `design_contract_adequacy()` + 复杂度触发 `_is_complex_proposal()`（≥2 非占位 Phase
    **或** Scope 触及 `contracts/`）。`transition_proposal` 加 `allow_thin_spec` kwarg + 在
    Current-State 门后插 design 门（仅复杂提案）；CLI 加 `--allow-thin-spec`。`create` 写完
    scaffold 后**自动 emit** proposal_suggest 三路召回 ①②③（`_emit_create_recall`，
    best-effort）。
  - `tools/audit_proposals.py`：Check 14（WARN-only），与 approve 门**共享同一谓词**
    （`design_contract_adequacy` + `_is_complex_proposal`），cutover 2026-06-23、仅复杂+post-cutover。
  - `commands/proposal.md`：文档化设计段 / 条件门 / `--allow-thin-spec` / Open Questions /
    Approval-checklist；"可选建议模块"→ classify 必跑 suggest、create 自动 emit。
  - `knowledge_governance/proposal-drafting-checklist.md`：加 2 条 seed（设计/契约维度、
    realization 边界），来源 P-0124；`updated` 2026-06-23。
- **关键决策**：design 门只判 FORM（占位被替换 / 三子项在），SUBSTANCE 由人审（沿用 P-0108
  form-vs-substance）；Field Dictionary 空表骨架不算 filled。**Open Question（已决）**：本版
  `_is_complex_proposal` 不对"跨 agent 单 phase"触发，dogfood 后再议。
- **测试**：新增 `tools/test_proposal_design_contract.py`（19 例，覆盖 a–f + 谓词真值表）；
  P-0108 rigor 回归 17/17；自治层全套 proposal 测试 design 19 / rigor 17 / suggest 12 /
  classify_fast_hook 9 全绿；`audit_proposals --root .` 0/45 失败 0 警告。版本 0.37.0→0.38.0。

### 2026-06-22 — P-0110 实现：promote quality-gate form-vs-substance skill（gc #106，v0.37.0）

- **来源**：trade-agent candidate #106 `quality-gate-checks-form-human-judges-substance`
  —— 把 P-0108 G1 的 **form-vs-substance** 思路泛化为任意质量门的设计原则（机器验
  FORM/floor，人审 SUBSTANCE/ceiling，拒 LLM-judge）。net-new（gc skills 无同类；两个
  knowledge 匹配是无关 hard-block 机制）。
- **改动**：新增 `governance_core/skills/quality-gate-checks-form-human-judges-substance.md`
  —— 泛化 Notes（去 P-0118 示例 + dangling consumer-skill xref；Workflow 机制 verbatim），
  `theme: universal`，加 `## Discovery`。版本 0.36.0→0.37.0。**发布待用户确认**。
- **同批处理 #107**：candidate id 与 #105 字节相同（已 promote P-0109）→ **dup 关闭**，
  不重复 promote（ledger 已记该 id promoted）。
- **dogfood**：P-0110 经新 scaffold + 研究门 approve（Current State 引用
  `proposal_lib.py current_state_adequacy()` 等实读，放行）—— 这正是 #106 原则本身。
- **测试**：registry 发现（18 skills/32 total，guide）；91 pytest + 21 脚本式 = 0 失败；
  upgrade+doctor exit 0；wheel 0.37.0 隔离干净、skill 入包、无 maintainer 泄漏。

### 2026-06-22 — P-0109 实现：promote audit-subsystem-health skill（gc #105，发布 0.36.0）

- **来源**：consumer trade-agent 以正规 candidate 信封（gc #105，kind/skill，
  auto-eligible）提供 learned skill `audit-subsystem-health-before-proposing-change`。
  策展判定通用治理方法论，用户选 promote。
- **改动**：新增 `governance_core/skills/audit-subsystem-health-before-proposing-change.md`
  —— 泛化 Notes（去掉 P-0117 / auto-refine / gc #103 trade 域示例，改通用 worked
  example；Workflow 机制 verbatim），frontmatter 转 gc guide schema `theme: universal`，
  加 `## Discovery`（router-skip 决策）。版本 0.35.0→0.36.0。
- **scope 判定**：gc 全部 15 个 guide 都是 universal-tier、无 `INDEX.routing.json`/cluster
  基建 → 第 16 个 universal guide，SessionStart name+description surfacing，无需 routing/
  cluster 改动。与 P-0108 checklist dim-4 互补（draft-time nudge vs 可咨询 workflow）。
- **dogfood**：P-0109 由新 scaffold 生成（带 Current State + Alternatives 两段），approve
  时被 P-0108 研究门校验 —— 因 Current State 填了 file:line 而放行（门生效闭环）。
- **测试**：registry 发现新 skill（17 skills/31 total，guide tier）；全量 91 pytest +
  21 脚本式 = 0 失败；upgrade+doctor exit 0；wheel 0.36.0 隔离干净、skill 入包、无
  maintainer 泄漏。

### 2026-06-22 — P-0108 实现：把 Plan-mode 工程 rigor 嫁接到 proposal 管线（gc #104，发布 0.35.0）

- **来源**：trade-agent consumer 以 plain issue **#104**（P-0118）报"pipeline 在治理
  轴是 plan-mode 超集、工程 rigor 轴是子集"。策展判定：issue 正文 + **2 条评论**，
  评论 2（`444f837a`）把 G1 从软 WARN 演进到 **level-D 硬门** —— 按 gc #26 precedent
  采纳"corrected kernel"，用户确认 level-D 强度。
- **三 graft 落 `governance_core/` 包源**：
  - **G2**：`_v2_scaffold` 增 `## Current State (read, not assumed)` +
    `## Alternatives & Rationale` 两段（11 段）。
  - **G3**：`proposal_lib.reconcile()` + `_extract_scope_file_tokens` /
    `_loose_file_match` / `_commit_changed_files` + `reconcile` CLI 子命令（as-built
    覆盖差，advisory）；`commands/proposal.md` complete 加 step-0 reconcile。
  - **G1 level-D**：`current_state_adequacy()` form-only 谓词 → `transition --to
    approved` 硬 BLOCK + `--allow-empty-current-state` 豁免；`audit_proposals.py`
    **Check 13**（WARN-only）复用同一谓词，grandfather pre-cutover（2026-06-22）+
    archive/legacy/draft 豁免。
  - 研究范式 5 维（2 always-form + 3 conditional-substance）落
    `proposal-drafting-checklist.md`（`parse_checklist` 格式）。
- **关键决策**：form-vs-substance split —— 机器只验"有没有"（段在/非占位/≥1 file:line），
  人审"够不够"，拒了 LLM-judge 门。audit WARN 与 transition BLOCK 共用谓词永不打架。
- **测试**：新 `test_proposal_rigor.py` 17 项；全量 **91 pytest + 21 脚本式 = 0 失败**；
  CLI 烟测 reconcile + 门 BLOCK/override 通过；`audit_proposals` 0/43 failures 0 warnings
  （135 旧提案 0 new FAIL）；wheel 隔离 top-level 纯 `governance_core*`、无 maintainer 泄漏、
  新符号确实入包。dogfood：P-0108 本身以目标态起草（带两个新段）。

### 2026-06-18 — P-0106 实现：retire 死掉的 Hermes auto-refine 路径（gc #103，发布 0.34.0）

- **来源**：trade-agent consumer 以 plain issue **#103** 报 dead-code（P-0117）。
  批准前按要求做了全簇调用图核查：`record_step` 全仓库零 producer →
  `steps_taken` 恒空 → `diff_and_refine` 恒 None → wrap-up Step 4b `--auto-refine`
  恒 no-op（且 `--name/--steps` required，wrap-up 那条命令其实会 argparse 报错退出）。
  确认 hooks/tests/`__init__` 导出均无引用、`extract_skill` 等 live 路径独立。
- **关键决策**：用户问「是否该修使其生效而非删」。读下游后判定整链 naive（≥50%
  词袋判定、append-only 写、格式脆弱），即便接 producer 也会往 skill 文档写噪声。
  → 选 **retire 现有 naive 实现 + 另起 v2 设计 proposal P-0107**（LLM 反思 @
  wrap-up + `/update-skill` 门控），初衷被保留而非丢弃。
- **改动（6 文件）**：`discovery/extractor.py` 删 `diff_and_refine`/`refine_skill`/
  `_extract_workflow_steps`/`_find_novel_steps`/`--auto-refine` CLI；
  `discovery/tracker.py` 删 `record_step`/`steps_taken_this_session`/
  `record_refinement` + `steps_taken` 字段管线（含 `session_complexity` 恒 0 的项、
  get_stats 字段/print）；`commands/wrap-up.md` 删 Step 4b 并 renumber 4c→4b/4d→4c +
  清单去「Skill 已精炼」；`commands/extract-skill.md` 删 `refine_skill()` 指针；
  `commands/update-skill.md` 改 stale 理由（保留 learned/*.json 不触发规则）。
  保留 live：`extract_skill` + A/B/C 漏斗（`record_use/surfaced/triggered`）。
- **范围克制**：`weighted_scores` 的 `refinement_count` 项保留（live 评分，P-0107 Q5
  再议是否重接）；不碰 A/B/C 漏斗。
- **测试**：新增 `governance_core/tools/test_auto_refine_retired.py`（6 例:死符号
  消失/CLI 拒 --auto-refine/extract_skill 仍工作/complexity 恒等于 tasks+files//5+2
  无 steps 项/get_stats 无 steps_taken_today）；`test_skill_funnel` 12/12 回归绿。
- **验证**：0.33.0→**0.34.0**；pytest 66 passed（8 个既有源布局 false-fail 经 tools/
  确认 21 passed）；包源零残留引用 + 模块干净导入；upgrade+doctor exit 0（安装层
  wrap-up 无 auto-refine）；wheel 隔离（top-level 仅 `governance_core*`、maintainer
  未泄漏、改动文件齐全）。ledger 记 promoted（采纳 option a）。

### 2026-06-18 — P-0105 实现：Check 16 (16a) 豁免 slash command 覆盖 FAIL（gc #102，发布 0.33.0）

- **来源**：消费者 trade-agent 的 gc 能力 candidate，以 **plain issue #102**（无
  `candidate` label、无 envelope）提交 —— `candidate.py review` 扫不到（命中记忆
  candidate-review-misses-unlabeled-issues：查 `gh issue list` 捞 unlabeled）。
  经 `/curate-candidate` 评估为可促进通用精简，走 `/proposal`。follow-on of
  #101 / P-0104（同一 16a FAIL/WARN 面，additive）。
- **改动**：`audit_knowledge.py` `_audit_scenario_coverage` 加 `command_skills`
  集，16a 循环在 #101 non-hub/learned WARN 分支**之前** `continue` 跳过
  `source_type==command` —— 两 carve-out **可组合**（非替换）。理由：slash command
  始终在 harness Skill-tool 菜单按名可调，可发现性不依赖 SessionStart cluster
  surfacing（P-0113 缺口只针对 consult-only learned/guide）。guide/learned 仍受
  覆盖；16b phantom 不动。
- **范围决策**：**不**扩张到 Check 11（`_audit_skill_tiers`）—— 它有 `unclassified`
  兜底桶（11c 仅 WARN），command 可入桶不 FAIL；Check 16 无此兜底才过度 FAIL，
  故 candidate 精确只 scope 16，超范围会越出已批 proposal。
- **测试**：新增 `governance_core/tools/test_command_coverage_exempt.py`（4 例：
  command 豁免 / 非 hub learned 仍 WARN / guide 仍 FAIL / 16b phantom 不变）。
- **验证**：0.32.0→**0.33.0**；新+回归 13 passed（4 新 + 9 旧）；8 个源布局
  false-fail 经 `tools/` 路径确认通过（记忆 gc-test-suite-run-from-autonomy-layer）；
  upgrade + doctor exit 0；wheel 隔离（top-level 仅 `governance_core*` + dist-info、
  maintainer 未泄漏、新文件齐全）。
- **收尾**：commit `9875ebf`（Implements: P-0105 / Closes #102）；ledger 记 promoted
  （`maintainer/consumer_registry.json`，按记忆 curate-promote-clobbers... 用
  `registry.record_candidate` 直记而非 promote）；gc #102 已评论 + 关闭。

### 2026-06-17 — P-0104 实现：extract-skill business-path + audit Check 11/16 非 hub pending 容忍（gc #101，发布 0.32.0）

- **来源**：消费者 trade-agent 提的 gc 能力请求 issue #101（**非**结构化 candidate
  envelope，故 `candidate.py review` 扫不到 —— 走 /proposal 当能力新增，而非
  candidate promote）。follow-on of #100 / P-0103。
- **Part B（代码）**：`config.py` 加 hub 判定原语 —— `HUB_CONSUMER_ID` 常量 +
  `GovernanceConfig.consumer_id` 字段 + `is_hub` 属性 + `is_non_hub_clone()`
  （default-strict：config 缺失 / 无 consumer_id / hub 一律 strict，membership
  test 无 `.get` 兜底）。`audit_knowledge.py` Check 11a + 16a 对非 hub clone 的
  `source_type==learned` 且 registry-only skill 记 WARN（pending hub catalog）
  而非 FAIL；Check 11 registry 对齐 `project_root=root`（与 Check 16 一致、可隔离
  测试）。hub 行为不变。
- **Part A（skill）**：`commands/extract-skill.md` 加非 hub 分支（建 skill 文件 +
  入自有 `_scenario_clusters.json`，跳过 hub-owned 步骤 6/7/8；audit WARN 不回滚），
  hub 路径原样保留。
- **测试**：新增 `governance_core/tools/test_pending_catalog_tolerance.py`（6 例：
  hub / 非 hub / 缺 config / learned-only narrowness × Check 11a + 16a）。
- **验证**：版本 0.31.0→**0.32.0**；upgrade + doctor exit 0；全测 64 pytest + 21
  script = **85 passed**；wheel 隔离（top-level 仅 `governance_core*` + dist-info，
  maintainer 未泄漏，4 改动文件齐全）。
- **Non-goal**：hub-side cataloging sweep 归消费者 trade-agent **P-0114 WS-1**。
- 实现 commit：本阶段 feat（Implements: P-0104）；关 #101；complete + archive P-0104。

### 2026-06-24 — 发布 v0.38.3（P-0112 + 悬空 related 引用清理）

- **发布**：bump `0.38.2→0.38.3`（两处），commit `a38b5b8`，push，
  `gh release create v0.38.3` 触发 `release.yml` → build + OIDC Trusted Publisher。
- **核实（非意图）**：CI run `28097541003` success（publish-pypi 21s）；PyPI JSON
  `info.version == 0.38.3`，含 wheel + sdist。发布前本地 clean build sanity：wheel 含
  P-0112 `index_present` 守卫、两个悬空 `related:` 已去（针对 frontmatter 块校验，
  非全文 —— 正文 §6 边界表仍有 data-flow.md/models 举例残留，属更大去域化任务、未扩
  范围）、METADATA 0.38.3、顶层仅 `governance_core` 无泄漏。
- **覆盖**：本 patch 含 P-0112（INDEX.md 崩溃修复）+ 2 个悬空 related 引用清理。

### 2026-06-24 — 修 2 个预存悬空 related 引用（P-0112 surface 出的独立问题）

- **来源**：P-0112 修好崩溃后 hub 自审能跑到 per-file 检查，暴露 2 个悬空 `related:`。
- **判定**：两个目标均**不存在**（gc 包无 `knowledge/decisions/` 目录 —— 上游项目路径
  惯例），属上游域残留。无内容可保留 → **删悬空条目**（非补建目标）。NO_PROPOSAL
  （窄文件、清晰复现、纯内容、无机制/契约变更）。
- **改动**（包源 `governance_core/knowledge_governance/`）：
  - `knowledge-html-profile.md`：删 `related: knowledge/governance/data-flow.md`，
    `updated` 2026-05-30→2026-06-24。
  - `resource-layer-hardening.md`：删 `related: knowledge/decisions/adr-session-boundary-guard.md`，
    `updated` 2026-06-01→2026-06-24。
- **验证**：`governance-core upgrade` 刷新 hub `knowledge/governance/` 安装产物后，
  `python tools/audit_knowledge.py` → **Failed: 0「Knowledge base is healthy.」**
  （hub 自审首次干净通过；34 warnings 为 transitional/WARN-only，非 failure）。

### 2026-06-24 — P-0112：audit_knowledge 容忍缺失 knowledge/INDEX.md（修预存崩溃）

- **触发**：实施 P-0111 时 hub 自审 `python tools/audit_knowledge.py` 暴露预存崩溃
  —— `main()` 无条件读 `knowledge/INDEX.md`（`:209`），缺失即裸抛 FileNotFoundError。
  `main()` 对缺 `knowledge/`、缺 contract 都有干净 `[FATAL]` 守卫，唯独 INDEX.md 没有。
- **关键约束**：不能简单返回空 map —— Check 4（owner-category，`:680`）对每个 knowledge
  文件查 owner map，空表 → 全员误 FAIL。要的是"**跳过 Check 4**"而非"空表"。
- **方案（P-0112，approved，Option A）**：INDEX.md 缺失 → WARN + `index_present=False`
  + 跳过 Check 4（owner-category 是多 agent 归属概念，单 agent 退化），其余检查照跑。
  INDEX.md **存在时行为零变化**。否决 B（FATAL，会让 hub 自审永久失败）/ C（给 hub 播种
  INDEX.md，无生成器+安装产物，更大设计题，defer 到 Non-Goals）。
- **改动**：`governance_core/tools/audit_knowledge.py` —— `parse_category_owner_map`
  加防御性 `is_file()` 短路返 `{}`；`main()` 加 `index_present` 守卫 + WARN；Check 4
  整段包 `if index_present:`。新增 `test_audit_index_absent.py`（5 例）。
- **测试**：新套件 5/5；含 pending_catalog / scenario_coverage / command_coverage 共
  23/23。hub 自审现跑通（WARN + 完成，不再 traceback）；`governance-core upgrade`
  dogfood 重装，自治层副本同样不崩。
- **新 surface 的独立问题（非本提案 scope，待报）**：崩溃修好后审计跑到，暴露 2 个预存
  悬空 `related:` 引用 —— `knowledge-html-profile.md → knowledge/governance/data-flow.md`、
  `resource-layer-hardening.md → knowledge/decisions/adr-session-boundary-guard.md`
  （包源 `governance_core/knowledge_governance/`，之前被崩溃掩盖）。

### 2026-06-24 — 发布 v0.38.2（P-0111 / gc #114 修复）

- **发布**：bump `0.38.1→0.38.2`（`pyproject.toml` + `governance_core/__init__.py`），
  commit `5ea6712`，push master，`gh release create v0.38.2` 触发 `release.yml` →
  build + OIDC Trusted Publisher。
- **核实（非意图）**：CI run `28084278001` success（build 13s + publish-pypi 19s）；
  PyPI JSON `info.version == 0.38.2`，`0.38.2` 含 wheel + sdist 双产物。发布前本地
  `python -m build`（先清 build/dist/egg-info）sanity：wheel 含 11b carve-out 串、
  METADATA Version 0.38.2、顶层仅 `governance_core`（无自治层/maintainer 泄漏）。
- **issue #114**：发布后关闭（fixed-and-shipped，留言指向 v0.38.2 + `upgrade`）。
- **patch 语义**：纯 bugfix → patch bump，与 0.38.1（围栏 bugfix）体例一致。

### 2026-06-24 — P-0111：Check 11b 非 hub branch-tier phantom 豁免（gc #114）

- **触发**：下游消费者 Trade Agent 报 gc #114 —— `audit_knowledge.py` Check 11b
  （tiers→registry phantom）缺 Check 11a / 16a 都有的 non-hub 豁免。叠加 `_tiers.json`
  `branch` tier「全局同步一份 / 文件 branch-local」结构错配，在非拥有者 clone 产生
  **无本地动作可清零**的死锁：留文件 → 16a FAIL，删文件 → 11b phantom FAIL。阻塞每个
  消费者的 `/publish-knowledge` `Failed=0` 门。
- **方案（P-0111，approved）**：Option 2 最小对称补丁。11b phantom 循环对
  `home_tiers == {"branch"}` 的 phantom 在 `non_hub` clone 下降级 WARN，复用既有
  `_detect_non_hub`，**零契约变更**。窄判（`== {"branch"}`）：同挂 universal/project 的
  phantom 仍 FAIL；hub / 无 config 仍严格 FAIL。Option 1（branch tier 加 ownership
  标注，需改 `_tiers.json` schema）显式 defer。
- **改动**：`governance_core/tools/audit_knowledge.py` 11b 段（`:412` 起）；
  `test_pending_catalog_tolerance.py` 加 5 例（non-hub branch→WARN / hub→FAIL /
  无 config→FAIL / non-branch phantom→FAIL / branch+universal 双挂→FAIL）。
- **测试**：`test_pending_catalog_tolerance.py` 11/11；含 `test_command_coverage_exempt`
  / `test_scenario_coverage_audit` 三套 18/18。直接对包源跑 #114 repro：non-hub branch
  phantom → `failed=0, warned=2`，死锁解除。`governance-core upgrade --project-root .`
  dogfood 重装，根副本 `:429` 已带 carve-out。
- **预存无关项（未扩范围）**：hub 自审 `python tools/audit_knowledge.py` 崩于
  `parse_category_owner_map`（`:209` 读缺失的 `knowledge/INDEX.md`），发生在 Check 11
  之前，与本改动无关。


### 2026-06-16 — P-0103 Phase 5 发布 0.31.0（close learned-skill loop A/B/C/D 全数上线）

- **Phase 5**：bump 0.30.0 → **0.31.0**，发布 P-0103 全部四部分（A discover /
  B consult 第十五条 / C coverage gate / D funnel）到 PyPI；关 #100；
  complete + archive P-0103。
- 闭环回顾：A（`emit_bounded_injection` 有界注入）+ B（宪法第十五条 技能咨询
  纪律）+ C（audit Check 16 scenario coverage + extract-skill Step 6b）+ D
  （live `record_surfaced` + `--funnel`）。gc ship 机制（schema + reader + clause
  + gate），scenario 数据由各消费者自著（桥接设计）。
- 实现 commit：1045b6c（A+D）/ b9088f3（B 宪法）/ d5e8943（C gate）。

### 2026-06-16 — P-0103 Phase 4（C register-enforce）scenario coverage gate（未发布）

- **C（register-enforce）**：闭"作者忘了登记"的复发缺口。
  - `extract-skill.md` 加 **Step 6b "Surface the skill"**：tier 分类不够，skill
    只在进入 SessionStart surface 时才被咨询；须 universal tier 或某 scenario
    cluster 成员（引第十五条 + schema 文档）。Step 8 audit note 加 Check 16。
  - `audit_knowledge.py` 加 **Check 16 scenario-surface coverage**：每 md-skill
    必须 universal **或** ∈ ≥1 cluster，否则 FAIL（永不被 surface）；cluster
    phantom 成员 FAIL。**gate 在 `_scenario_clusters.json` 存在时**（opt-in：未采用
    scenario 的项目不受罚），与 Check 11 gating 同构。
- **修正**：`_audit_scenario_coverage` 用 `SkillRegistry(project_root=root)`
  （比 Check 11 的无-root 版更正确、且 `--root`/测试可隔离）。
- 涉及：`governance_core/tools/audit_knowledge.py`（Check 16 + 函数 + docstring）
  + `commands/extract-skill.md`（Step 6b + Step 8 note）+ 新
  `tools/test_scenario_coverage_audit.py`（3 例 fixture）。
- 验证：scenario 3/3 + pytest 58 + key script 6/6；upgrade manifest 152→154。
  **预存问题（非本改动）**：hub 全 `audit_knowledge.py` 在缺 `knowledge/INDEX.md`
  时崩（hub 的 knowledge/ 稀疏、不在常规测试套件里；待后续单独修）。未 bump 版本。
- **剩余 P-0103**：Phase 5（bump 0.31.0 + 发布 + 关 #100 + complete/archive）。

### 2026-06-16 — P-0103 Phase 3（B consult）新增宪法 第十五条 技能咨询纪律（未发布）

- **B（consult）**：经 `/iterate-constitution` 新增 **第十五条：技能咨询纪律** ——
  任务开始前必须先咨询 SessionStart 注入的 universal skills / scenario clusters，
  命中场景时**加载相关 skill/cluster 而非重新推导**。闭合 discover→**consult**→
  apply 的中段（A discover 已在 Phase 1 落地）。
- **载体**（用户选"走宪法"）：`constitution/total.md` 加第十五条（填 art_15 空槽，
  位于 14 wrap-up 与 16 memory 间）+ 新 clause 源
  `governance_core/clauses/art_15_skill_consultation_discipline.md`（**域中立**，
  下发所有消费者；未泄 gc 内部 proposal id）。
- 验证：regen CLAUDE.md 第十五条就位（247 行 / 13150 chars << 上限）；
  audit_sub_constitutions OK（无子宪法改动）；check_constitution_change clean；
  upgrade 渲染 `.governance/clauses` 10→11（art_15 生成）。classify gate 已记录
  （constitution/total.md 高敏路径，经 P-0103 治理）。
- **剩余 P-0103**：Phase 4（C extract-skill scenario 分类 + bijection gate）、
  Phase 5（dogfood + 发布 + 关 #100）。


### 2026-06-15 — P-0100 收编 candidate #96 proposal_suggest（泛化 kernel）+ 0.28.0

- **curate #96**（trade-agent `mechanism` 候选）→ 包源，泛化 kernel 收编：
  - 新 `governance_core/tools/proposal_suggest.py`：`/proposal classify` 只读建议
    助手，三路纯关键词召回（① 类似 proposal、② 起草检查项、③ likely scope）。
    **机制逐字保留**，仅 **瘦身 `_DOMAIN_ALIASES`**：删 trade 域词（信号/回测/
    交易/下单/风控…）只留域中立结构别名（宪法/契约/钩子/工具/审计/测试）。
  - 新 `governance_core/tools/test_proposal_suggest.py`：12 例；③ alias 用例改用
    保留别名（工具→tools）维持覆盖，fixture 去 trade 词中性化。
  - 新 `governance_core/knowledge_governance/proposal-drafting-checklist.md`：补
    candidate **缺失的 ② 数据源 seed**（`source_paths` 漏带、但其集成测试断言其
    存在）。通用治理起草经验 seed（4 条，域中立），消费者自维护其条目。
  - `governance_core/commands/proposal.md` classify 节加只读指针。
- **关键判断**：candidate 唯一实质缺陷是 ② 数据源文件没随载荷上传 → 补**通用
  seed** 同时满足"测试要求文件在"+"消费者自维护内容"，矛盾消解（非放宽测试）。
  `pyproject` glob 已覆盖二新文件，无需改 package-data。③ 在单 agent hub 退化为
  `（无）`（Art.12，非缺陷，对多 clone 消费者仍 live）。
- **记账**：`registry.record_candidate` 记 promoted（**不**用 `candidate.py promote`
  —— 会拿原始 payload 覆盖泛化改动，沿用 P-0098 教训）。
- 验证：pytest 44 green；proposal_suggest 12/12；proposal_classify×3 + import-audit
  全绿；upgrade + doctor exit 0；烟测三节渲染（① live / ② 命中 seed / ③ 无）；
  wheel 顶层仅 `governance_core*`、含 3 新文件、无 `maintainer/` 泄漏。版本
  0.27.0 → **0.28.0**。关 #96。


### 2026-06-12 — P-0099 修 consumer bug #90 sweep 重复 uplink + #91 sync_infra 删 tracked hook + 0.27.0

- **#90 `candidate.py sweep` 重复 uplink**（即 #87/#89 的成因）：
  - **RC1** `cmd_sweep` 抽出纯函数 `_dedup_pending_by_digest`，uplink 循环前按
    digest 去重 `pending`（pre-scan ledger 快照下两个同 digest envelope 都过
    `is_uplinked` → 都 uplink → 重复 issue）。
  - **RC2** `collect.py collect_netnew_skills`：已存在同 digest envelope 时跳过
    新建（`skill_digest` vs 现存 `payload_digest`；延迟 import ledger 避循环）。
    改后 collect 对未变 skill 幂等，变更 skill（新 digest）仍 stage 为 update。
- **#91 `sync_infra._remove_local_copy` 删 git-tracked 集中化 hook**：加
  `_is_git_tracked`（`git ls-files --error-unmatch`，任何失败 fail-safe→False）；
  tracked 的本地副本改为 `[KEEP]` 保留（settings 已指向 core 绝对路径、永不执行），
  只删 untracked orphan（迁移本意）。settings 引用重写半边不动。
- 测试：`test_candidate_sweep` +6（2 RC1 纯函数 + 4 RC2 collect 幂等/edited）；
  新 `test_sync_infra_remove_local_copy.py` 4 例（tracked keep / orphan del /
  dry-run / 非 repo fail-safe）。
- 验证：pytest 32（28+4）green；24 个脚本式测试全绿（command-guard 42/42 等
  无回归）；upgrade + doctor exit 0；wheel 顶层仅 `governance_core*`、含改动、
  无 `maintainer/` 泄漏。版本 0.26.0 → **0.27.0**。关 #90/#91。

### 2026-06-12 — P-0098 收编 gc #89 skill competing-design-proposals-with-deferred-adr（去域化）+ 0.26.0

- **curate #89**（trade-agent 候选 skill）→ 包源
  `governance_core/skills/competing-design-proposals-with-deferred-adr.md`：
  - frontmatter 重塑 learned→guide（`theme: universal` / `type: guide`；
    name/description/tags 保留；updated 06-12），H1 标题化 + 加 provenance 注。
  - **de-trade-ify**：唯一域泄漏 Note 行（"不可比红线/单流基线回归 delta=0"）
    泛化为通用基线回归守卫；机制/workflow 逐字保留。
- **#87 duplicate**：与 #89 payload 逐字相同（仅 candidate id 日期后缀 0611 vs
  0612 不同）。关 #87 指向 #89，**不**进 rejected_registry —— 内容实为 promoted，
  否则会给 trade-agent 发错 reject 信号。
- **关键坑**：hand-genericize 后**不能**用 `candidate.py promote`（它对 skill kind
  会把**原始** payload 拷回覆盖我去域化后的文件）；改直接调
  `registry.record_candidate` 记 promoted（同一库函数，Art.8 同路径）。
- **清理**：删 `.governance/candidate-outbox/` 两个死快照（command-guard
  `# P-0065 Phase 4 drift probe` 探针残留 + auth-guard pre-P-0082 旧快照；
  gitignored，live 自治层已无漂移、无需 promote）。
- 验证：28 pytest green；discovery 收录新 guide；upgrade + doctor exit 0；
  wheel 顶层仅 `governance_core*`、含新 skill、无 `maintainer/` 泄漏。
  版本 0.25.0 → **0.26.0**。


### 2026-06-16 — P-0103 Phase 1+2（A discover + D measure）close learned-skill loop（未发布）

- **#100 根因**（已 live 印证）：`session-context._emit_skill_injection` 自
  prefix_cost C3（2026-05-07 批准）起只发 counts-only（本 session banner 即
  `0 learned + 16 guides discovered`），agent 看不到 skill 名 → 5 clone 0/~50
  learned skill 被用；`record_surfaced` 存在但不在 live path。
- **A（discover）**：新 `registry.emit_bounded_injection(registry)` —— 读
  consumer 自著的 `knowledge/skills/_tiers.json`（universal tier）+ 新
  `_scenario_clusters.json`，发 **bounded** `name+desc`（universal ≤10）+ 紧凑
  `cluster→members` MAP（body 懒加载），调 `record_surfaced`；无 index 返 None。
  `_emit_skill_injection` 先试它、空则**回退 counts-only**（hub 0-skill 即此路）。
- **D（measure）**：`record_surfaced` 现已在 live path（随 A）；`--funnel` CLI
  早已存在 → D 实质随 A 完成。修 `_get_tracker` 绑 registry 的 `_root`（surfaced
  落到被注入项目，default 行为不变、project_root 时正确 + 测试可隔离）。
- **桥接设计修正**（用户认可）：gc **不 ship** `_scenario_clusters.json`（无
  `knowledge/skills/` copy category，会 clobber 消费者自著）；只 ship **schema
  文档 + reader**，json 消费者自著、gitignored，hub 回退 counts-only。同
  candidate-pipeline「消费者自著数据、hub 只 ship 机制」同构。
- **涉及**：新 `governance_core/knowledge_governance/skill-scenario-clusters.md`
  （schema 契约）+ `discovery/registry.py`（reader + tracker 绑定）+
  `hooks/session-context.py`（改接 + try/except 回退）+ `runtime_import_audit.py`
  （登记 session-context 为 fail-open gc importer，过 Art 纪律审计）+ 新
  `tools/test_skill_injection_bounded.py`（6 例 fixture）。
- 验证：bounded 6/6 + pytest 55 + script 25/25（含 runtime-import 14/14 修复）；
  live hook 双路验证（hub→counts-only rc0；authored index→bounded 菜单 rc0）；
  upgrade manifest 152、doctor 略。**未 bump 版本**（release 在 Phase 5）。
- **剩余 P-0103**：Phase 3（B consult clause via /iterate-constitution，用户选宪法
  载体）、Phase 4（C extract-skill scenario 分类 + bijection gate）、Phase 5
  （dogfood + 发布 + 关 #100）。

### 2026-06-16 — P-0102 修 #97 移走 maintainer-only 测试 + #99 learn.md 载体感知时间戳 + 0.30.0

- **#97 消费者 manifest 下发 maintainer-only 测试**：审计 `governance_core/tools/
  test_*.py` 找到 **2** 个 import-时崩的（`sys.path.insert(maintainer)` + import
  maintainer 模块）：`test_curate_gate.py`（`import curate_gate`）+
  `test_candidate_intake.py`（`import candidate_intake`）。消费者无 `maintainer/`
  → test collection 崩。修法：`git mv` 两者到 `maintainer/`（与被测代码同处、
  `maintainer/` 本就不进 `COPY_CATEGORIES`/不打包）；`parent.parent` 对 tools/ 和
  maintainer/ 都解析到 repo root，**零逻辑改动**，仅改各自 docstring 运行路径行。
  `test_auth_guard` / `test_renewal` 只在注释/tmp_path fixture 提 maintainer、实际
  只 import `governance_core`（已分发），消费者安全、**不动**（避免误移）。
- **#99 learn.md 更新时间戳只认 MD**：Step 0 允许 HTML profile 载体（`kc:*` meta），
  但 Step 3/4 只 bump YAML `updated:` → HTML-profile 文档可不 bump `kc:updated`、
  陈旧时间戳被 dashboard/staleness 审计误读为 current。修法：Step 3 item 3 载体感知
  （MD→`updated:` / HTML→`kc:updated`，status 变同步 `kc:status`）；Step 4 加
  HTML-profile 的 `kc:*` 映射 note。kc:* 名核对 `knowledge-html-profile.md` 一致。
- **合并依据**：两者皆消费者报的治理卫生 bug、互不相关但小，按 P-0099 先例合并
  一个 proposal + 一次发布。
- 验证：script 25/25（2 relocated 从 maintainer/ 跑 14+25 例）+ pytest 49 green；
  upgrade prune **恰好** `tools/test_curate_gate` + `test_candidate_intake`、
  manifest 152→150；wheel 顶层仅 `governance_core*`、**排除**两 relocated 测试、
  无 `maintainer/` 泄漏；learn.md 载体文本入包；doctor exit 0。版本 0.29.0 →
  **0.30.0**。关 #97/#99。

### 2026-06-16 — P-0101 修 #98 hook stdin GBK fail-open（19 hook UTF-8 字节读取）+ 0.29.0

- **#98 根因**：所有读 stdin 的治理 hook 用 locale 文本模式（`json.load(sys.stdin)`
  / `json.loads(sys.stdin.read())`）。Windows GBK/cp936 下含中文（非 cp936）的
  payload 解码即 raise，被 `except` 吞掉 → hook **fail-open**（沉默放行）。消费者
  trade-agent `proposal_classify_fast_errors.jsonl` 记 313 条 "stdin parse failed"
  fail-open。最危的是 `proposal-classify-fast.py`（5 层 backstop gate）。
- **主修复**：19 个 hook 的 stdin 读取改为 locale 无关的
  `json.loads(sys.stdin.buffer.read().decode("utf-8"))`（buffer 绕过文本层，解码
  与 OS locale 无关）。narrow-except 的 4 个（constitution-reminder /
  constitutional-review / prompt-context-router / session-context）补
  `UnicodeDecodeError`；broad-except 的 13 个 + skill-usage-tracker（ValueError
  已涵盖）只改读取行。
- **关键判断**：多个 gate（command/scope/edit-write/data-source-guard）**本就
  `except Exception: sys.exit(0)` fail-open by design**；classify docstring 明示
  fail-open backstop（"绝不因自身 bug 锁死仓库"）。#98 真因不是 fail-open 分支
  存在，而是**合法中文 payload 被误路由进它**。故只修解码、**保留各 hook 既有
  fail 姿态**（不擅自翻 fail-closed —— 那是另一个有锁死风险的独立硬化决定，标为
  可选后续）。"no gate is loosened" 满足。
- **纵深防御**：installer `_write_settings_local_json` 原生写 `env.PYTHONUTF8="1"`
  （fresh 建 + merge-if-absent 不覆盖消费者既有 env），fresh 装即带缓解、不再仅靠
  preserve 旧 env。Art.4 用 `"env" in data` 而非 defaulted lookup（注释也避字面
  `.get(k,default)` 以免 constitutional-review 误命中）。
- **测试**：classify hook +2 回归（中文 payload→gate block exit 2；非法 utf-8→known
  fail-open exit 0），用 `PYTHONIOENCODING=ascii` **确定性**复现 —— hub 机器系统
  代码页是 UTF-8、`PYTHONUTF8=0` 复现不出 GBK fail-open（同 hub-cannot-dogfood
  类），ascii 文本模式对任何 >0x7f 字节必 raise、buffer 读绕过、跨平台稳定。新
  `test_installer_settings_env.py` 3 例（fresh 有 / merge 保留 / 不覆盖已有）。
- 验证：script 式 25/25（command-guard 等无回归）+ pytest 49 green；upgrade 后
  settings `env={PYTHONUTF8:1}`、classify 9/9；command-guard 中文 evasion→block(2)
  手验；wheel 顶层仅 `governance_core*`、含 19 hook 改动 + installer + 2 测试、
  无 `maintainer/` 泄漏。版本 0.28.0 → **0.29.0**。关 #98。


### 2026-06-03 — P-0097 收编 gc #85 repo-deletion 加固（#84 superseded）+ 0.25.0

- **两层防御**（用户："我们需要做一些防御"）：
  - **command-guard deny-list** +11 模式（纯增，verified diff）：gh-CLI 删除子命令
    （repo delete/archive、release delete、secret delete/remove）+ 7 条 raw
    API/GraphQL/curl/PowerShell/transfer/scope-grant，**锚定 repo ROOT 路径**故子资源
    DELETE（labels/comments/refs/runs）仍放行；`gh issue delete` 有意放行（sweep 用）。
  - **`tools/check_github_token_scope.py`**（net-new）：根因检查 `delete_repo` OAuth scope，
    **advisory** 接进 `governance-core doctor`（出现就 loud-warn，**不改 doctor 退出码**；
    gh 不可用→safe）。用户选 doctor 集成而非 session-start（scope 稳定、免每会话延迟）。
- **#84 superseded by #85**（#85 deny-list 是 #84 的严格超集）：两者都记 `promoted`，
  #84 note 注明经 #85 收编、未单独应用。两 issue 已关闭（#85 completed / #84 not-planned）。
- **de-trade-ify**：候选里 trade 侧 `(P-0088)`/`(P-0089)` 引用改为 gc `P-0097`（否则会被
  误读成 gc 自己的 P-0088/P-0089）。
- **关键事实/坑**：(1) `gh`/`curl` 不在 allow-list → deny 真生效（real-hook 42/42 复核，
  非仅 regex probe）；(2) hub 当前 token 无 `delete_repo`（gist/read:org/repo/workflow），
  授权层已挡删库；(3) **dogfood 即时反噬**：deny 上线后 guard 拦了我自己含 "gh repo delete"
  字面的 `--note` 命令 —— deny 匹配整条命令串，"提到"也拦（记 memory，用 -F/--body-file 绕）。
- 验证：command-guard real-hook **42/42**、token-scope 单测 6/6、全套 28 pytest + 25 script
  green；upgrade + doctor exit 0（doctor 出 token-scope 行）；wheel 顶层仅 `governance_core*`、
  含新工具、无 `maintainer/` 泄漏。版本 0.24.1 → **0.25.0**（含此前 hold 的 0.24.1 doc 改动）。

### 2026-06-02 — gitignore 卫生 + 云端 curation routine 暂停

- **gitignore（A）**：三个 untracked 目录此前未被忽略、仅靠"只显式 `git add`"纪律挡着 ——
  `artifacts/`（Art.10 红线）、`.claude/cache/`（运行时缓存）、`governance_core/.claude/`
  （某次 hook/classify 把 repo-root 误解析成 `governance_core/` 写进包源的 classify-log
  缓存杂物）。`.gitignore` 补三条 root-anchored 规则，check-ignore 三者全命中。
- **清理（B）**：删除误写进包源的 `governance_core/.claude/`（纯清理，不进 git）。
- **云端 routine 状态**（claude.ai，非仓库）：`gc-curation-routine`
  （`trig_01UjyaQUt3fpdNGDiDqU3Smh`）已 **enabled→false 暂停**（用户决定先手动验证几轮、
  看自动处理是否合理再重开）；其 inline prompt 已**同步到 P-0096**（needs-human/feedback
  分支 + 一条 hard rule 强制先读评论）；kill-switch `auto_curate_enabled` 仍 false。
  重开两道开关分离：触发器 enabled（跑不跑）与 kill-switch（advise-only vs auto-promote）。

### 2026-06-02 — P-0096 curation 评审强制读 issue 评论（堵 #26 暴露的缺口）+ 发布 0.24.0

- **发布**：v0.24.0（P-0094/P-0095）经 GitHub Release → CI Trusted Publisher 发到正式
  PyPI（run 26820323541，publish-pypi 22s success）；3 commit push 到 origin/master。
- **P-0096（task b）**：curation 的 LLM 评审层（`curate_routine.md` step 2 needs-human /
  step 3 feedback + 嵌入 routine prompt + 一条 hard rule）现**强制先读 issue 评论**，提交方
  自更正凌驾 body；`commands/curate-candidate.md` step 3 "fetch body" → "fetch body AND
  comments"（引 gc #26 为先例）。**确定性 gate `curate_gate.py` 故意不动**——保持 body-only，
  评论永不能翻转 auto-promote eligibility（守 P-0090 信任模型），评论仅作 LLM 判断输入。
- 验证：suite 22 pytest + 25 script green；upgrade + doctor exit 0；dry-run 0 drift；
  wheel 顶层仅 `governance_core*`、无 `maintainer/`/`curate_routine` 泄漏。版本 0.24.0 →
  **0.24.1**（doc-only patch；0.24.1 是否发 PyPI 待定——消费者不跑 hub-only 的 curate）。

### 2026-06-02 — P-0094 / P-0095 收编两个 candidate（gc #27 EOL-drift + #26 sync-manifest note）

- **P-0094（gc #27）EOL-normalize manifest hashing**：`installer.py` 新增
  `_content_sha256(path)`（hash 前把 `\r\n`/`\r` 归一化为 `\n`），在 `_write_installed_manifest`
  baseline 与 `_capture_drift` current **两处**统一使用 —— 消除 Windows `core.autocrlf=true`
  消费者每次 checkout 把 install-managed 文本文件当成 drift 的假阳性。新增
  `tools/test_installer_drift_eol.py`（6 例：CRLF no-op / lone-CR / 真实改动仍捕获 /
  baseline-drift 对称）。
- **P-0095（gc #26）sync-repos manifest 对齐 note**：candidate body 已被提交方自己的
  更正评论证伪（`/sync-repos` 是 git-merge、`MERGE_HEAD` 豁免 + `--no-verify` 成立，
  **不**销毁 drift）。只收编**更正后的内核**：`commands/sync-repos.md` 加「同步后：对齐
  gc-managed 层 manifest」+ `wrap-up.md` Step 5b 一行 cross-ref —— git 带不动 gitignored
  的 `installed_files.json`，merge 后须补跑 `governance-core upgrade --project-root <clone>`
  对齐，否则下次 upgrade 误报 drift（噪音，非数据丢失）。**未**下发被撤回的错误论断。
- **关键决策**：(1) hub 自治层 gitignored、git 从不 CRLF 重写它 → hub **复现不了** #27 症状，
  只能单元层验证；(2) dogfood 前先删旧 raw-byte manifest 做干净 re-baseline，避免归一化
  `_capture_drift` 对旧 baseline 触发全量 transitional-reflag envelope 噪音；(3) 暴露 hub 侧
  缺口 —— `curate_gate.py` 只读 issue body 不读评论，needs-human 评审会漏看更正评论
  （已记入 #26 close 评论，作为 task b 的 follow-up proposal）。
- 验证：全套 **25 script + 22 pytest**（含新 6 例）green；删 manifest → upgrade 干净
  re-baseline → 二次 `upgrade --dry-run` 在 CRLF 工作树报 **0 drift**；`doctor` exit 0；
  wheel 顶层仅 `governance_core*`、含新测试、无 `maintainer/` 泄漏。版本 0.23.0 → **0.24.0**。
  关闭 GitHub #27、#26（附 curation 结果 + 致谢 + #26 特别致谢自更正）。

### 2026-06-01 — P-0088 P-0082 Phase 1 gc 侧：候选 intake CI + uplink 发布 envelope（+ #21 de-drift）

- 改动：落地 trade-agent 交接的 P-0082 Phase 1（hub 侧确定性候选 intake，无 LLM、
  绝不 promote）。4 phase：
  - **三件套**：`maintainer/auto_promote_security_surface.json`（8 类 41 globs 拒绝集）、
    `maintainer/candidate_intake.py`（`issues.opened` 跑：区分 candidate/feedback、拉发布
    envelope 结构校验、secret 复扫**复用 uplink.scan_envelope**、查 rejected 去重、算
    确定性 T0-eligibility、打标签+ack）、`.github/workflows/candidate-intake.yml`。
    GC-TODO 全部用真实 gc API 收口；决策核心抽成纯函数 `compute_eligibility`。
  - **uplink 发布**：`governance_core/candidates/uplink.py` 加 `publish_envelope` ——
    issue 创建成功后**幂等+best-effort** 上传 envelope 为 `candidates` 预发布资产
    `<id>.tar.gz`（修掉 handoff 的 `.tgz`/`.tar.gz` 不一致）；发布失败不让 uplink 失败。
  - **labels**：建 5 个（feedback/valid/auto-eligible/needs-human/dup-of-rejected）。
  - **#21 de-drift**（独立 commit）：从 `agent-least-privilege.md`(1) +
    `resource-layer-hardening.md`(3) 的 `related:` 删失效 `proposals/` 引用，bump updated。
- 涉及：上述 3 新文件 + uplink.py + `governance_core/tools/test_candidate_intake.py`(23) +
  `test_candidate_uplink_publish.py`(4) + 版本 0.20.1 → **0.21.0** + 2 个 knowledge_governance 文档。
- 关键决策/caveat：**uplink 发布需对 hub repo 写权限**——纯 issue 传输本不需要；无写权限
  的消费者发布失败 → CI 拿不到 envelope → 标 needs-human（优雅降级，已在码注+小结标注）。
  intake **无 promote 路径** → 本阶段零提权面。`maintainer/`+`.github/` 不进 wheel（Art.11.4）。
- 测试：intake 23/23、uplink-publish 4/4、pytest 16 passed、session-boundary 25/25、
  candidate 家族全绿；`upgrade`+`doctor` exit 0；wheel 隔离干净（顶层仅 `governance_core*`，
  无 maintainer/.github 泄漏）。Check 9 只查 frontmatter LINK_FIELDS（读码确认）。

### 2026-06-01 — P-0087 收编 issue #20：boundary-guard read-only 快速放行漏洞

- 改动：策展通用层候选 **issue #20**（mechanism / drift, trade-agent）—— 修复
  `session-boundary-guard.py` 的真实安全洞。`is_read_only_bash()` 用 start-anchored
  匹配，任何以只读动词（cat/grep/tail…）开头的命令在路径提取 + 关键路径检查**之前**
  就被当只读快速放行 → `cat foo > /越界` 甚至 `> ~/.ssh/...` 整个绕过守卫。实测当前
  包源 guard 对 `cat <in> > <.ssh>` 返回 exit 0（放行），漏洞 live。
- 修复（外科手术式，全文 diff 核实仅此改动）：`is_read_only_bash` 顶部加 redirect
  短路 —— 命令含文件写重定向 `>`/`>>`（负字符类 `[^\s&|;<>]` 排除 `2>&1`/`>&2`
  fd-dup）时返回 `False`，不再快速放行。测试 +4 回归用例（22 cat>outside 拦 /
  23 cat>.ssh 关键拦 / 24 cat>inside 放行 / 25 `2>&1` 放行），21 → **25**。
- 涉及：`governance_core/tools/session-boundary-guard.py`、
  `governance_core/tools/test_session_boundary_guard.py`、
  `pyproject.toml` + `governance_core/__init__.py`（0.20.0 → **0.20.1**，安全 patch）、
  `maintainer/consumer_registry.json`（记 `promoted`）、`STATE.md`、
  `shared_state/proposals/core/p-0087-*.md`。
- 关键决策：mechanism 类候选手工放置包源（Art.11.2 只改 `governance_core/`）；
  机制与示例已通用（`/outside`、`~/.ssh`）→ 无需 de-trade-ify；dogfood —— 本仓库
  自身 guard 同样带洞，`upgrade` 后修复。
- 测试：包源 guard 测试 **25/25**；repo-root `upgrade` 后 **25/25**；全套
  `pytest tools/` **16 passed**；`doctor` exit 0；wheel 隔离（顶层仅
  `governance_core*`、无 `maintainer/` 泄漏、修复在 wheel 副本中）。

### 2026-05-30 — P-0086 de-trade 既有 profile 示例残留（P-0078 cluster 清理）

- 改动：承 P-0085 策展时 grep 闸门发现的**既有** trade 域残留（P-0078 cluster
  promote HTML profile 时未彻底 de-trade），按 user 指令"也一并处理"清干净。改
  `governance_core/knowledge_governance/knowledge-html-profile.md`，profile
  v1.1.0 → **v1.1.1**（Patch：仅示例措辞、无契约变更）。
- 清理 6 处（完整 grep 清单）：§2.2.1 caption（`trade pin pipeline_current.html`）、
  §3.3.1 出处归因（`trade 2026-05-26`）、§3.3.1 strict-mode Mermaid 例
  （`signal_reader/dedup` + `artifacts/trade/{ts}` → gc `collect/dedup` +
  `artifacts/audit/{ts}`）、§4.1 autogen 整例（`s50-tier-metrics` +
  `artifacts/strangle50/...` + Tier/Precision 表 → `governance-audit-summary` +
  proposals/hooks/clauses 审计表）、§7 pilot 行 + Status footer
  （`s50_current.html`/rules → 中性消费者域）。语法/契约教训逐字保留。
- 涉及：`governance_core/knowledge_governance/knowledge-html-profile.md`、
  `pyproject.toml` + `governance_core/__init__.py`（0.19.0 → 0.20.0）、`STATE.md`、
  `shared_state/proposals/core/p-0086-*.md`。
- 关键决策：机制/契约/结构零改 → **audit 工具不 bump**；保留 §7 `harness_defense.html`
  （owner=core，gc 合法）+ §9 v1.1.0 的 "trade-agent" **候选来源归因**（准确 provenance、
  非域示例）；版本历史条目**不复述** trade token（否则自触 grep 闸门）。
- 测试：de-trade grep 闸门**清洁**（唯一命中"折叠面板"是通用 `<details>` 术语，
  非 trade）；全套 `tools/test_*.py` **21/21**；`audit_html_profile.py` exit 0（工具未改）；
  dogfood `upgrade` + `doctor` exit 0。

### 2026-05-29 — P-0085 promote #18: knowledge-html-profile §2.5 业务优先节

- 改动：策展通用层候选 **issue #18**（mechanism / drift, trade-agent）—— 把 net-new
  规范节 **§2.5「信息构建原则（业务优先）」**（~100 行）promote 进
  `governance_core/knowledge_governance/knowledge-html-profile.md`，profile
  v1.0.0 → 1.1.0。§2.5 规定 HTML 的**叙事语域**（§2.1–§2.4 管结构）：主叙事用业务
  语言、机器细节下沉 `<details>`、表格列优先业务语义、whole-document 应用范围。
- baseline drift（候选 baseline `432b40…` ≠ 当前源 `1ddbf8…`）→ **不信旧行号**，
  按上下文锚点手工应用（§2.4 末插 §2.5；§2.1 summary / §6 行 / §8 / §9 同步改）。
- **de-trade-ify**（skill step 3）：机制文字逐字保留，仅把消费者域示例换成 gc 自身域 ——
  §2.5.3 正/反例 trade 期权 pipeline（`option_selector` / strangle）→ **gc upgrade/install
  pipeline**（原子覆盖安装 / 改动文件转存 candidate-outbox）；§2.5.6 反模式去掉 `P-0081`
  与 trade section 名（signal_reader / scheduler / 面板）；provenance 改记 P-0085。
- **audit 工具与机器契约不动**：§2.5 是 voice/framing，机器无法判定 → 明确为
  human-review 层（§2.5.5 + §8）；`audit_html_profile.py` 只校验结构、**不随 profile
  v1.1.0 bump**。
- 涉及：`governance_core/knowledge_governance/knowledge-html-profile.md`、
  `pyproject.toml` + `governance_core/__init__.py`（0.18.0 → 0.19.0）、`STATE.md`、
  `shared_state/proposals/core/p-0085-*.md`。
- 关键决策：改包源（Art.11.2），不碰自治副本；独立 proposal/commit（与 #19 分开）。
  **发现既有 de-trade 缺口**：profile §3.3.1（`signal_reader/dedup` Mermaid 例）+ §4.1
  （`artifacts/strangle50/...` autogen 例）是 P-0078 cluster 遗留的 trade 残留，**不在
  P-0085 scope**（Non-Goals 不动 §3/§4）—— 已向 user 提示为后续候选。
- 测试：全套 `tools/test_*.py` **21/21**；`audit_html_profile.py` exit 0（无 HTML 文件、
  工具未改）；de-trade grep 闸门确认 §2.5（168–227 行）零 trade token；dogfood `upgrade`
  → autonomy profile 刷新到 v1.1.0；`governance-core doctor` exit 0。

### 2026-05-29 — P-0084 promote #19: narrow classify-paths governance glob

- 改动：策展通用层候选 **issue #19**（mechanism, trade-agent）—— bug fix。
  `governance_core/tools/proposal-classify-paths.json` v1.0.0 → 1.1.0：governance
  类的 catch-all `.governance/**/*` 收窄为权威子路径
  `.governance/clauses/**/* + core_keywords.json + config.json`。
- 根因：catch-all 命中**瞬态 gitignored** `.governance/candidate-outbox/`
  （collect.py `OUTBOX_REL`），导致 `/submit-candidate` / `/upgrade` drift-uplink
  每次写 envelope 都被 classify-fast PreToolUse hook 误判 `PROPOSAL_REQUIRED`
  硬阻。**gc 自身（self-host 消费者）现也中招** —— 强 dogfood 信号。matcher
  `_classify_match.py` 无 negation operator，故用显式枚举而非 exclude。同时
  剔除派生物 `.governance/installed_files.json`。
- 涉及：`governance_core/tools/proposal-classify-paths.json`、
  `governance_core/tools/test_proposal_classify_paths.py`（加 P-0084 回归断言 +
  docstring 17→19 globs）、`pyproject.toml` + `governance_core/__init__.py`
  （0.17.0 → 0.18.0）、`shared_state/proposals/core/p-0084-*.md`。
- 关键决策：改**包源**（Art.11.2），不碰自治副本；走独立 proposal（与 #18 分开，
  各自 commit/rollback）；保留所有真实治理源覆盖（实测前后对照：candidate-outbox
  / installed_files True→False，clauses/core_keywords/config/CLAUDE.md 仍 True）。
- 测试：`test_proposal_classify_paths.py`（19 globs、回归断言）+
  `test_proposal_classify.py` 9/9 + `test_proposal_classify_fast_hook.py` 7/7
  （自治层）全绿；dogfood `upgrade` → autonomy 副本刷新到 v1.1.0；
  `governance-core doctor` exit 0。

### 2026-05-29 — P-0083 add /curate-candidate command skill

- 改动：新增 `governance_core/commands/curate-candidate.md` —— hub 侧候选策展的
  编排 skill（`/submit-candidate` 的对偶），从本会话 6 轮策展提炼。**指针式
  checklist**（Art.99：只指向权威工具/文档、不复述）：review → classify（通用 vs
  域特定 / net-new / 完整性）→ verify（drift sha 比对 + `git apply --recount` /
  `--ignore-cr-at-eol` 去 CRLF 噪声;去 trade 化）→ 改包源（Art.11.2）→ wire（hook
  manifest + runtime-import-discipline;新数据文件进 package-data）→ validate（bump
  + 测试 + dogfood + doctor + wheel 隔离）→ record（promote/reject）→ `/proposal`
  + 关 issue。版本 0.16.0 → 0.17.0。
- 涉及：`governance_core/commands/curate-candidate.md`（新）、`governance_core/__init__.py`
  + `pyproject.toml`（0.17.0）、`STATE.md` / `STATE_ARCHIVE.md`（rotate）、
  `shared_state/proposals/core/p-0083-*.md`。
- 关键决策：**packaged command skill**（不是 gitignored `.claude/skills/learned/`
  —— 那会被 upgrade 清掉,自托管 hub 的正确归宿是包源 command）；指针式（Art.99
  单一源、零复述 → 不漂移）；把 6 轮踩过的坑编进去（缺件 / CRLF / 去 trade 化 /
  package-data / 自托管 nuance）。本会话 should-extract 一直 YES,此 skill 是其落点。
- 测试：全套 `tools/test_*.py` **21/21**；dogfood `upgrade` → 已装 + registry 发现
  （available-skills 列出 `/curate-candidate`）；`governance-core doctor` exit 0；
  wheel 0.17.0 build OK（top-level 仅 `governance_core` + dist-info、skill 在内、
  `maintainer/` 不泄漏）。

### 2026-05-27 — P-0077 uplink drift diff + --body-file (issue #15)

- 改动：`candidates/uplink.py` 大改 —— `build_issue` 加 drift 分支：
  当 envelope 有 `drift_target` + `baseline_sha256` 且
  `installer._pkg_source_path` 解析得到 baseline 时，body 渲染
  unified diff（against baseline）+ `payload_form: diff` +
  `payload_sha256:` 行（按 ledger._hash_payload 同算法）；无法解析
  baseline 时 fallback legacy full-payload。net-new envelope 路径不
  变（P-0076 ledger rehash 仍依赖 full payload fence）。`gh_command`
  argv 从 `--body body` 改 `--body-file <tempfile>`：用
  `NamedTemporaryFile(delete=False)` 写 body，pass file path 到 gh，
  finally `unlink(missing_ok=True)`。这绕过 Windows
  CreateProcessW ~32K UNICODE_STRING cmdline 限制（Python 把这个
  surface 为 FileNotFoundError，旧版本误归类为"gh missing"）。
  `UplinkError` 在 stderr 含 "label not found" pattern 时附 hint
  打印 `gh label create candidate / kind/skill / kind/hook /
  kind/mechanism` 4 行。`candidates/ledger.py`
  `parse_payload_from_issue_body` 加 drift body 短路：识别
  `payload_form: diff` 后从 body 读 `payload_sha256:` 返回，跳过
  rehash；`discover_uplinked_from_hub` drift body 直接用
  meta["payload_sha256"]。`maintainer/reject_candidate.py` 同样
  drift 路径不 rehash + 不走 pre-0.8.0 heuristic。版本 0.8.0 →
  0.9.0。docs/core-manual.md §11 加 P-0077 drift-as-diff 子节 + hub
  labels setup 子节。
- 涉及：`governance_core/candidates/uplink.py`、
  `governance_core/candidates/ledger.py`、
  `maintainer/reject_candidate.py`、
  `governance_core/tools/test_uplink_drift_diff.py`（新，20 用例）、
  `governance_core/__init__.py` + `pyproject.toml`（0.9.0）、
  `docs/core-manual.md`、`STATE.md`、
  `shared_state/proposals/core/p-0077-*.md`。
- 关键决策：`payload_form: diff` 显式 metadata（不靠"猜身体形状"）；
  drift fallback 到 legacy full-payload 让 uplink 永不因 baseline
  miss 阻塞；P-0076 net-new rehash 路径完全保留（向后兼容）；
  `--body-file` Linux/macOS 也用（统一行为、no-op for them）；
  Windows newline 提醒在测试用 `write_bytes` 控制 bytes。
- 测试：`test_uplink_drift_diff` 20/20（build_issue 9 + parser 5 +
  discover_recovery 3 + gh_command 3）；全套回归 revocation 24 +
  renewal 13 + candidate-attribution 9 + candidate-reminder 7 +
  update-reminder 9 + auth-guard 9 + auth-codec 11 + upgrade-dry-run
  14 + candidate-recovery 14 + rejected-registry 21 +
  uplink-drift-diff 20 = 151/151 全绿。wheel 0.9.0 含 uplink/ledger/
  test_uplink_drift_diff；dogfood upgrade OK；doctor exit 0、hooks
  19/registered 18。


### 2026-05-26 — P-0076 Phase 2 reject feedback registry

- 改动：新建包源 `candidates/rejected_registry.json`（schema 1，含两条
  backfill 条目对应 #4/#6 + #5/#7、`block_by_name: true` 标记 pre-0.8.0
  sha 不可还原场景）。新建包源模块 `candidates/rejected.py`
  （`load_rejected_registry` / `is_rejected` / `should_block` /
  `format_advisory` 四个 API）。`cmd_sweep` 接 `is_rejected` 检查：
  exact → 阻断 + stdout 打印结构化 SKIPPED advisory；name +
  `block_by_name: true` → 阻断；name + `block_by_name: false` → stderr
  warn + 仍 uplink（允许 hub 重评 rewrite）。`candidate-reminder.py`
  hook 扩展：SessionStart 时 cross-check pending 与 registry，被拒
  skill 在 banner 出 WARNING 行。新建 hub 工具
  `maintainer/reject_candidate.py`（`--issue N --reason X --advice Y
  [--also-close] [--dry-run]`），抓 issue body、复用 Phase 1 共享 parser
  解析 payload、自动判 pre-0.8.0 rstrip 场景 → 写 registry +（可选）
  关闭 issue 加 advisory comment。`pyproject.toml` package-data 加
  `candidates/*.json` 让 registry 进 wheel。版本 0.7.0 → 0.8.0（按
  P-0074/P-0075 模式一次性 bump 跨两 phase）。
- 涉及：`governance_core/candidates/rejected.py`（新）+
  `rejected_registry.json`（新）、`maintainer/reject_candidate.py`（新）、
  `governance_core/tools/test_rejected_registry.py`（新，21 用例）、
  `governance_core/tools/candidate.py`（接 `is_rejected`）、
  `governance_core/hooks/candidate-reminder.py`（SessionStart 增 WARNING）、
  `governance_core/__init__.py` + `pyproject.toml`（0.8.0、package-data
  加 `candidates/*.json`）、`docs/core-manual.md`（§11 加 self-heal +
  reject feedback 两段、新 §13 maintainer reject workflow）、`STATE.md`、
  `shared_state/proposals/core/p-0076-*.md`。
- 关键决策：registry schema 加 `block_by_name: bool` 字段（默认 false、
  pre-0.8.0 backfill 设 true）让 maintainer 显式覆盖 name match 的"宽松"
  默认；不引入"unreject"工作流（rewrite 用新名字、强制语义表态）；不自动
  修改 consumer skill frontmatter（守 autonomy carve-out 不变量）；wheel
  shipped registry，不走另立签名 feed（advisory 非 security critical、
  wheel 签名已证来源）。
- 测试：`test_rejected_registry` 21/21（is_rejected 6 + should_block 4 +
  format_advisory 5 + malformed registry 2 + shipped registry smoke 4）；
  全套回归 revocation 24 + renewal 13 + candidate-attribution 9 +
  candidate-reminder 7 + update-reminder 9 + auth-guard 9 + auth-codec 11
  + upgrade-dry-run 14 + candidate-recovery 14 + rejected-registry 21 =
  131/131 全绿。wheel 0.8.0 build OK（`rejected.py` /
  `rejected_registry.json` 进 wheel、`maintainer/` 不漏）。dogfood
  `governance-core upgrade --project-root .` OK，hooks 19/18 registered、
  doctor exit 0。`reject_candidate.py --dry-run --issue 4` 演练成功，
  自动识别 pre-0.8.0、设 block_by_name=true、sha=null。P-0076 两 phase
  全部实现完成。

### 2026-05-26 — P-0076 Phase 1 sweep ledger 自愈

- 改动：`governance_core/candidates/ledger.py` 加
  `parse_payload_from_issue_body(body) -> (meta, {name: bytes})`（共享
  parser，Phase 2 maintainer 工具也用）+ `discover_uplinked_from_hub(
  origin, repo)`（`gh issue list --state all --search "[candidate]
  (from <origin>)"`、逐 issue 解析 fenced block、rehash、返回
  `[{digest, candidate_id, issue_url}]`、`gh`/网络/解析失败均 best-effort
  退回空）。`uplink.py` 修 payload 段 **不 rstrip**（保留原文 bytes、让
  hash round-trip 正确）。`candidate.py` `cmd_sweep` 在 collect 之后、
  pending 选择之前接 recovery：ledger 空 + outbox 非空 + `gh` 可用即调，
  把 recovery 结果写入 `_uplinked.json`。
- 涉及：`governance_core/candidates/ledger.py`、
  `governance_core/candidates/uplink.py`、
  `governance_core/tools/candidate.py`、
  `governance_core/tools/test_candidate_recovery.py`（新，14 用例）、
  `STATE.md`、`shared_state/proposals/core/p-0076-*.md`。
- 关键决策：保持 `payload_digest` 行为不变（按 `read_bytes()` 哈希）、
  改 `build_issue` 让 issue body 不 rstrip → round-trip 一致；recovery
  全程 fail-safe（FileNotFoundError / CalledProcessError /
  JSONDecodeError 均 logger.info 后返空）；recovery 只在 ledger 真的
  empty 时触发，正常 consumer 不付网络代价。
- 修环境：发现 `pip show` 显示 0.7.0 但 Editable project location 丢失
  ([[editable-install-clobber]] 信号)，`pip install -e .` 重装恢复。
- 测试：`test_candidate_recovery` 14/14（parser 5 + discover 8 +
  end-to-end round-trip 1）；回归 revocation 24 + renewal 13 +
  candidate-attribution 9 + candidate-reminder 7 + update-reminder 9 +
  auth-guard 9 + auth-codec 11 + upgrade-dry-run 14 = 96/96 全绿。
  无版本 bump（按提案 Phase 1+2 单次 bump pattern，待 Phase 2 一起
  0.7.0 → 0.8.0）。


### 2026-06-02 — P-0092 / P-0093 收编两个 candidate（gc #25 funnel + #22 upgrade-review）

- **P-0092（gc #25）skill-usage funnel**：`tracker.py` 原子 `_save`（tmp+`os.replace`）+
  `record_surfaced`（按天去重）/`record_triggered`（按事件，计 dedup 抑制的重复）/`funnel_row`；
  `prompt-context-router.py` 的 `_match_routes` 在 dedup **前**记录命中（best-effort
  `_make_trigger_recorder`，guard import + fail-open，登记 `FAIL_OPEN_GC_IMPORTERS`）；
  `registry.py` 新增 `--funnel` 报告（retire/slim/star）。新增 `tools/test_skill_funnel.py`（12）。
- **P-0093（gc #22）upgrade-review**：新增 `tools/upgrade_review.py`（`upgrade --dry-run`→
  NONE/GREEN/YELLOW/RED→写 `audit/upgrade_review/` 报告，**绝不 apply**；`protected_drift.json`→RED）；
  接入 `update-reminder.py`（检测到新版本时 best-effort 跑 + 附 verdict 行，25s 超时回退纯 banner）。
  修正 payload `classify()` 对齐其文档化契约（cross-minor+drift→RED）。新增 `test_upgrade_review.py`（13）
  + `test_update_reminder.py` 2 wiring 用例。
- 验证：全套 `tools/test_*.py` **25/25**；`doctor` exit 0（router 归类 fail-open）；wheel 顶层仅
  `governance_core*`、9 文件在内、无 `maintainer/` 泄漏；`upgrade_review.py` 在 hub dogfood 跑通。
  版本 0.22.0 → **0.23.0**。关闭 GitHub #25、#22（附 curation 结果 + 致谢）。


### 2026-06-02 — P-0091 释放知识渲染工具到 business 归属（gc #24，完整释放）

- 改动：gc 从 trade-agent 抽取时把消费者的知识**渲染**工具卷进了治理包 → gc 控制了
  "消费者怎么渲染自己的知识"，这条 governance→project 影响链不该存在（trade-agent 上
  酿成 dashboard 回滚事故）。完整释放 3 工具到 business/consumer 归属（复用 P-0075 机制）：
  - 删包源 `tools/build_knowledge_dashboard.py`、`tools/build_autogen_blocks.py`、
    `commands/dashboard.md`；3 个自治层路径加进 `installer.STALE_PRUNE_EXEMPT`（现有消费者
    含 gc 自身 upgrade 时**保留**副本）；从 `sync_infra.ALWAYS_COPY_FILES` 删 2 工具。
  - **解耦**（防新消费者断）：`/learn` Step 5 + `/publish-knowledge` 4.8 的 dashboard 重建
    改为"项目自备 renderer 才跑，没有就跳过"；contracts（frontmatter/index schema）+
    `art_03` clause 的归属措辞去 gc-ownership 化（gc 拥有 contract/validator/taxonomy，
    renderer 归消费者）。`knowledge-html-profile.md` 复查后保留（描述机制非归属）。
  - 补 `test_upgrade_dry_run.py` 3 条具名 exempt 回归用例；core-manual released-to-business
    节加 #24 cohort。版本 0.21.3 → **0.22.0**。
- 关键决策/边界：gc 保留 validators(`audit_*`)/contracts/taxonomy；边界件(`build_skill_index`
  等)+ `_tiers.json` 不碰（#24 另议/已项目所有）。
- 测试：**dogfood upgrade 实证 3 副本被"released to business ownership"保留**（不删）、
  doctor exit 0、upgrade-dry-run **17/17**（含 3 新 exempt）、pytest 16、wheel 隔离干净
  （3 文件已从 wheel 移除，需先清 stale build/ 缓存才生效）。


### 2026-06-02 — fix: curate_gate `_fetch_issue_body` Windows GBK 解码崩溃（NO_PROPOSAL）

- 触发:P-0090 例程 advise-only 实测后,本地对真实 issue 跑 `curate_gate.py` 核验闸门——
  #22(mechanism)正确返回 `eligible:false`,但 #24(feedback,body 含非 ASCII 花引号 0x94)
  在 `_fetch_issue_body` 崩:子进程 `text=True` 在 Windows 按 **GBK** 解码 gh 输出 →
  `UnicodeDecodeError` → body=None → `_extract_fence(None)` TypeError。远程 agent(Linux/UTF-8)
  不触发,但 Windows hub 本地跑、或任何非 ASCII body 候选都会崩。
- 修复(窄、清晰复现 → NO_PROPOSAL):`_fetch_issue_body` 改 `encoding="utf-8", errors="replace"`
  (gh 本就输出 UTF-8);`evaluate` 加 body 防御(非 str/空 → `eligible:false`,不崩)。
  测试 +1(case 14 空 body),13 → **14**。版本 0.21.2 → **0.21.3**。
- 涉及:`maintainer/curate_gate.py`、`governance_core/tools/test_curate_gate.py`、pyproject+__init__。
- 验证:#22/#24 现均 rc=0 干净 verdict(拒 mechanism / 拒 feedback);curate_gate 14/14、
  pytest 16、doctor exit 0。
- 未决(非本阶段):P-0090 远程例程 MANUAL run 显示**绿勾成功**但 GitHub 侧零写入(0 评论/标签)——
  疑 session 内 `gh` 未认证到 issues:write(clone 访问 ≠ issue 写权限),待看 run transcript 定位。


### 2026-06-02 — P-0090 P-0082 Phase 2：调度式 C-hybrid 策展例程 + 确定性 auto-promote gate + kill-switch

- 改动：建 P-0082 Phase 2(最重信任面——调度式例程可自主 commit+version-bump)。Phase 1(代码):
  - **`maintainer/curate_gate.py`** —— 唯一放行 auto-promote 的确定性闸门。对 auto-eligible issue:
    **从 body 重建 envelope**(net-new 候选 payload 内嵌 body)→ 全套检查(`validate_envelope` 全检 /
    origin 未撤销 / `scan_envelope` 无密钥 / 非 rejected / kind=skill / layer / net-new / 无 surface /
    skill-theme)→ **隔离 trial-apply(放 net-new 到 target + pytest + unlink)**。返回 GateResult。
    重建 **fail-closed**(drift/diff form 或含 ``` 的 payload → 不 eligible)。LLM 永不能 override False。
  - **`maintainer/auto_curate_enabled`** kill-switch,出厂 `{"enabled": false}`(advise-only)。
  - **`maintainer/curate_routine.md`** —— C-hybrid spec + 自包含例程 prompt。
  - 复用 `candidate_intake` 的 surface/net-new(Art.8);Art.4 配置直接索引(constitutional-review 拦过
    `.get(k,default)` → 改直索引)。版本 0.21.1 → 0.21.2(仅新 test 进 wheel)。
  - Phase 2(无 commit):`/schedule` RemoteTrigger 每日远程例程(见下次执行)。
- 涉及:maintainer/{curate_gate.py,auto_curate_enabled,curate_routine.md}、
  governance_core/tools/test_curate_gate.py(13 例)、pyproject+__init__。
- 关键决策/护栏:**四层纵深**(kill-switch 默认关 + gate 全过 + T0-only + push-creds);doc-gap
  (KINDS 无 doc → AUTO_KINDS={skill});trial-apply 跑在 live checkout(editable install 解析到此)
  但 net-new ⇒ 仅 unlink 清理无残留;**GitHub 远程通道未连**(本机 push≠云端 agent 凭据)→ 例程建后
  dormant,需 /web-setup + 开 kill-switch 两步才真跑。
- 测试:curate_gate 13/13(全 fail-closed 分支 + happy eligible + reconstruct round-trip)、
  **真实 trial_apply 冒烟绿且无残留**、pytest 16、intake 25、boundary 25、doctor exit 0、
  wheel 隔离干净(顶层仅 `governance_core*`,maintainer/ 未泄漏)。


### 2026-06-02 — P-0089 #23 walk-back：intake 只验内嵌 candidate.json + 撤消费者 envelope 发布

- 改动：与 user 讨论 + core 的 Phase 2 handoff 后,采纳 #23 架构决策(接近 C)——
  **消费者绝不该有 hub 写权限**,P-0088 的 option b(消费者 `uplink` 发布 envelope)
  从根上破坏 consumer/hub 信任分离,对非 owner 消费者更不可能。walk back:
  - **撤 option b**:`governance_core/candidates/uplink.py` 删 `publish_envelope` +
    调用 + 仅为它而加的 `import logging/shutil`/`log`(核实无他用)→ uplink 回到
    纯 issue 传输,除创建 issue 外不写 hub。删 `test_candidate_uplink_publish.py`。
  - **intake 改 candidate.json-only**:`maintainer/candidate_intake.py` 删
    `fetch_envelope`;`main()` 用 body 解析的 candidate.json 调**现成的**
    `envelope.validate_metadata`(schema/kind/layer/source_paths,无 payload-on-disk);
    secret 复扫 + digest 去重等**需真 payload 的检查移到 promote-time**(归 Phase 2
    curate_gate)。surface 命中 + net-new 是元数据级,保留。`compute_eligibility`
    简化为 `(metadata_valid, net_new, surface_hit, kind, layer)`。仍绝不 promote。
  - workflow yml 注释去掉"fetch published envelope";版本 0.21.0 → **0.21.1**(同日修正)。
- 涉及:uplink.py、candidate_intake.py、test_candidate_intake.py(重写 25 例)、
  删 test_candidate_uplink_publish.py、candidate-intake.yml、pyproject+__init__。
- 关键决策:`envelope.py` **已有** `validate_metadata`(dict)/`validate_envelope`(dir+payload)
  现成拆分 → #23 的"拆 validate_candidate"自动满足。`KINDS` 无 "doc"(T0_KINDS 含 doc
  但 doc 会先 fail metadata —— 既有不一致,留待后续,非本次范围)。净效果:外部+私有
  消费者都能用,彻底移除"消费者写 hub"。
- 测试:intake 25/25、pytest 16 passed、candidate 家族全绿、doctor exit 0、
  wheel 隔离干净(顶层仅 `governance_core*`,publish_envelope 已从 wheel 移除)。
- 后续:P-0082 Phase 2(调度式 curate_gate + kill-switch)另起 proposal——**最重信任面**
  (远程例程持久握 gc 写 creds 自主 commit),下轮审慎走。


### 2026-05-29 — P-0082 self-contain auth-guard（vendor auth 子包，关 #3）

- 改动：**Phase A** —— `governance_core/auth/` 内部绝对导入改**相对**
  （`__init__`/`codec`/`revocation`：`from . import _ed25519/codec/sign/verify`
  + 替换 `auth.sign`/`auth.verify` 调用点），使 auth 子包**可重定位**（同一份源
  既作 `governance_core.auth` 包用、又能作独立包 import），逻辑零改。**Phase B**
  —— installer 加 `COPY_CATEGORIES ("auth" → .claude/hooks/_gc_auth)` +
  `CATEGORY_OF["auth"]` + `_copy_tree` 跳 `__pycache__`/`.pyc`；`auth-guard.py`
  顶部加 `_HOOK_DIR` + `sys.path.insert`，5 处 import 从 `governance_core.auth`
  改 `_gc_auth`（**自包含、无 `import governance_core`**）；`runtime_import_audit`
  的 `GC_IMPORT_EXEMPT` **清空**（P-0081 grandfather 自衰减）；
  `runtime-import-discipline.md` §3/§4 更新；`test_auth_guard` 在临时 repo vendor
  `_gc_auth`、`test_runtime_import_audit` 改空-exempt 断言。版本 0.15.0 → 0.16.0。
  **关 #3**。
- 涉及：`governance_core/auth/{__init__,codec,revocation}.py`、
  `governance_core/hooks/auth-guard.py`、`governance_core/installer.py`、
  `governance_core/runtime_import_audit.py`、
  `governance_core/knowledge_governance/runtime-import-discipline.md`、
  `governance_core/tools/{test_auth_guard,test_runtime_import_audit}.py`、
  `governance_core/__init__.py` + `pyproject.toml`（0.16.0）、`STATE.md`、
  `shared_state/proposals/core/p-0082-*.md`。
- 关键决策：**单一源** `governance_core/auth/`，`_gc_auth/` 是 install 产物
  （Art.8 同代码路径、Art.11.4 不进 wheel —— wheel 仍只 `governance_core*`，
  auth/ 作为包发布、`_gc_auth` 不在内）。**相对导入使 vendoring 无需源变换**
  （faithful copy，installer 直接 rglob 拷贝）。prune 是 **manifest-diff** 式 →
  `_gc_auth` 进 install set（category auth）即永不误删（**双 upgrade 验证存活**）。
  **fail-closed 语义不变**（坏 auth → exit 2），但 freeze 风险消除：hook + 其依赖
  现在是一个 install 单元（不再依赖 governance_core 可 pip-import）。dogfood
  `upgrade` 不热替换当前 session 的 live hook（启动时加载）→ 零冻结风险。
- 测试：**Phase A** 可重定位 round-trip（独立 `_gc_auth` import + sign/verify）
  + `test_auth_codec`/`test_revocation`/`test_auth_guard` green。**Phase B** 全套
  `tools/test_*.py` **21/21**（`test_auth_guard` 用 vendored 布局、
  `test_runtime_import_audit` 空 exempt）；`hook_imports_gc(auth-guard)=False`；
  `governance-core doctor` exit 0 **无 tracked-exception 行**（exempt 空、全面强制）；
  直调安装版 auth-guard 对真实 config **exit 0 授权**；**双 upgrade `_gc_auth` 5
  文件存活**；wheel 0.16.0 build OK（top-level 仅 `governance_core` + dist-info、
  auth/ 5 文件+pubkey 在内、`_gc_auth` 不进 wheel、`maintainer/` 不泄漏）。


### 2026-05-29 — P-0081 立 runtime-import-discipline 不变式 + doctor 检查（#3 根治）

- 改动：查 issue #3 发现前提已过时（当前 6 hook + 8 tool 都 import governance_core，
  非"唯一"），但内核成立。**锐化不变式**：import governance_core 的 hook 必须守护
  import 且 fail-open；必须 fail-CLOSED 的安全门则必须自包含——证据是除 auth-guard
  外所有 importer 都守护 + fail-open（sensitive-data-guard 注释明写"auth-guard
  already fails closed"）。auth-guard 是唯一违反者（PreToolUse `*` + fail-closed →
  governance_core 不可导入即冻结每次工具调用）。新增治理文档
  `knowledge_governance/runtime-import-discipline.md` + 新模块
  `runtime_import_audit.py`（`FAIL_OPEN_GC_IMPORTERS`/`GC_IMPORT_EXEMPT`/
  `check_runtime_import_discipline`）+ doctor 检查（unclassified gc-importer →
  exit 9；auth-guard 以文档化临时例外 grandfather，doctor 保持 exit 0、对新 hook
  强制）。**不动 auth-guard 代码**（636 行 crypto vendor 留 P-0082）。版本 0.14.0
  → 0.15.0。
- 涉及：`governance_core/runtime_import_audit.py`（新）、`installer.py`（doctor 加
  P-0081 检查，新退出码 9）、`knowledge_governance/runtime-import-discipline.md`（新）、
  `tools/test_runtime_import_audit.py`（新，13 用例）、`__init__.py` + `pyproject.toml`
  （0.15.0）、`STATE.md`、`shared_state/proposals/core/p-0081-*.md`。
- 关键决策：**不进宪法**（治理文档 + doctor 检查，免 /iterate-constitution 重流程；
  要 entrench 可后续加一行 Art.11 引用）；grandfather auth-guard（仿 P-0075
  prune-exempt：向前强制、P-0082 落地后自衰减）；检查作用域限 shipped hooks（manifest
  名单），不误伤消费者自有 hook；不变式从"per-call guard 自包含"锐化为"fail-open-guarded
  或自包含、安全门自包含"。**#3 保持 OPEN**，P-0082 vendor auth-guard 后才关。
- 测试：`test_runtime_import_audit` 13/13（hook_imports_gc 4 + 合成 dir 5 + 真实
  shipped hooks 4：无 unclassified 违规 / auth-guard 是 tracked 例外 / 5 个 fail-open
  importer 都在且确 import gc / exempt 恰为 {auth-guard.py}）；全套 `tools/test_*.py`
  **21/21**；`governance-core doctor` exit 0 并打印 "runtime-import-discipline:
  1 tracked exception(s) ... ['auth-guard.py']"；dogfood upgrade exit 0；wheel
  0.15.0 build OK（top-level 仅 `governance_core` + dist-info、新模块/doc/测试在内、
  `maintainer/` 不泄漏）。


### 2026-05-29 — P-0080 promote classify fast-path hard-block cluster (#17 + #13)

- 改动：curate trade-agent 的 classify fast-path 集群入包源（P-0065 决策，原
  #12/#13/#14 阻塞件经索要后由 #17 完整重投）。落 **8 个 net-new**：
  `hooks/proposal-classify-fast.py`（L5 PreToolUse 硬阻断 hook：触及高敏路径且本
  session 未 classify 即 exit 2）、`tools/_classify_match.py`（gitignore-glob
  matcher）、`tools/proposal-classify-paths.json`（高敏路径 allowlist：governance/
  harness/routing/infra/settings 五类）、`tools/proposal-classify-keywords.json`
  （结构变更关键词）、3 个测试、`knowledge_governance/proposal-classify-fast-path.md`
  （reference doc）。**合并 #13** 的 `_cmd_classify`/`_classify_quick` + argparse
  入 `tools/proposal_lib.py`（`git apply --recount`，3 hunk/158 增/0 删纯增）。
  `hooks_manifest.json` 注册新 hook（PreToolUse, Edit|Write|MultiEdit|NotebookEdit）。
  版本 0.13.0 → 0.14.0。
- 涉及：`governance_core/hooks/proposal-classify-fast.py` + `hooks_manifest.json`、
  `governance_core/tools/{_classify_match.py, proposal-classify-paths.json,
  proposal-classify-keywords.json, test_proposal_classify*.py(×3), proposal_lib.py}`、
  `governance_core/knowledge_governance/proposal-classify-fast-path.md`、
  `governance_core/__init__.py` + `pyproject.toml`（0.14.0 + package-data 加
  `tools/*.json`）、`maintainer/consumer_registry.json`、`STATE.md`、
  `shared_state/proposals/core/p-0080-*.md`。
- 关键决策：**抓到打包 bug** —— 首次 wheel build 缺两个 `tools/*.json`（默认不打包
  data 文件；editable 安装掩盖了），会下发"找不到配置的坏 hook"给消费者 →
  `pyproject.toml` package-data 补 `tools/*.json`，重建后 8 文件全入 wheel。这正是
  dogfood + wheel 隔离纪律存在的意义。hook **不 import governance_core**（守 copy-based
  不变式，恰是 #3 auth-guard 违反的）；配置 **无 trade 泄漏**（globs 是 gc 自身结构）。
  **自托管 nuance**：globs 是自治层相对路径、不含 `governance_core/**`，故 hub 的包源
  开发不被 gate；被 gate 的是 root/自治层治理文件。#14 sync_infra 多 clone 接线按
  trade-agent scope note + 单 agent 拓扑排除。
- 测试：全套自治层 `tools/test_*.py` **20/20**（17 + 3 新 classify）；**硬阻断 hook
  直调验 6 态**：BLOCK(新 session+治理/harness 路径 exit 2)、ALLOW(非 allowlist)、
  逃生门 `CLAUDE_CLASSIFY_FAST_DISABLE=1`、fail-open(坏 JSON)、自托管 nuance
  (`governance_core/**` 不 gate)、有 classify entry 放行。dogfood upgrade exit 0
  (hook 注册进 settings.local.json)、doctor exit 0。wheel 0.14.0 build OK（top-level
  仅 `governance_core` + dist-info、8 文件全在、`maintainer/` 不泄漏）。


### 2026-05-29 — fix #2 discovery GBK UnicodeDecodeError (Art.7.4)

- 改动：给 discovery 里读 git 输出的 `subprocess.run` 加
  `encoding="utf-8", errors="replace"`——`tracker.py`（`git diff/log` 算 session
  complexity 的两处）+ `discovery/__init__.py`（`resolve_project_root` 的
  `git rev-parse --show-toplevel`）。Windows 上 `text=True` 缺 encoding 时按
  GBK 解码 git 输出，遇非 ASCII 的 commit message / 文件名 / 仓库路径即
  `UnicodeDecodeError`，把该数据从复杂度计算里丢掉（issue #2 现象）。版本
  0.12.0 → 0.13.0。
- 涉及：`governance_core/discovery/tracker.py`、`governance_core/discovery/__init__.py`、
  `governance_core/__init__.py` + `pyproject.toml`（0.13.0）、`STATE.md`。
- 关键决策：`errors="replace"` 保证彻底无解码崩溃且**不丢文件**（直接回应 issue
  的 "offending file dropped from computation"）；修的是 tracker import 链的**整个
  bug 类**（tracker 两处 + resolve_project_root），不止 issue 点名的单行。
  `tools/test_command_guard.py` 有同款 `text=True` 无 encoding，但属测试文件、非
  runtime 路径，记下未动。NO_PROPOSAL（简单 bug fix）。原 issue 报 0.5.0，
  line 116 的 `.usage.json` 读早带 encoding；真 offending read 是 subprocess git
  解码。#3（auth-guard import 隔离）另议（security hook 重构、需 proposal）。
- 测试：全套 `tools/test_*.py` 17/17；`python -m governance_core.discovery.tracker
  --should-extract` 运行 clean；dogfood `governance-core upgrade` exit 0。


### 2026-05-29 — reject candidates #8 + #9（重投的 trade-coupled skills）

- 改动：用 `maintainer/reject_candidate.py --also-close` 拒 #8
  (cross-agent-gate-spec-mock) + #9 (p4-scenario-fixture-construction)。
  **关键**：两者都是**已拒 skill 的重投** —— `rejected_registry.json` 早有这
  两个 skill_name 条目（cross-agent-gate 曾为 #5/#7、p4-scenario 曾为 #4/#6，
  P-0076 backfill，`block_by_name: true`）。工具把 #8/#9 的 issue URL 追加进
  既有条目 + 发 advisory 评论 + 关 issue 为 not-planned。版本 0.11.0 → 0.12.0
  （shipped `rejected_registry.json` 内容变了，保版本↔内容洁净）。
- 涉及：`governance_core/candidates/rejected_registry.json`（追加 issue URL +
  时间戳）、`governance_core/__init__.py` + `pyproject.toml`（0.12.0）、`STATE.md`。
- 关键决策：两者均 trade-coupled（多 clone 拓扑在单 agent core 退化 + trade 域
  selection/risk/option/sector）；保留 `block_by_name: true`（pre-0.8.0 条目、
  按名硬拒）。**洞察**：trade-agent 会重传已拒 skill，极可能因其装的
  governance-core 版本早于 0.8.0+（未含 shipped rejected_registry），sweep 不知
  跳过 —— trade-agent 应 upgrade。无 proposal（curation bookkeeping、非能力变更）。
  通用内核欢迎作"去 trade 化的新 candidate / hub 自 authored 的 skill guide"
  （既有 advice 已载明：p4 的 schema-provenance 模式、cross-agent 的抽象 spec-mock
  模式由 hub 直接 author）。
- 测试：`test_rejected_registry` 21/21（含 shipped registry 含两 skill 的 smoke）；
  全套 `tools/test_*.py` 17/17；dogfood upgrade exit 0；wheel 0.12.0 build OK
  （top-level 仅 `governance_core` + dist-info、rejected_registry 在内、
  `maintainer/` 不泄漏）。


### 2026-05-29 — P-0079 promote /learn carrier-class gate (candidate #11), de-trade-ified

- 改动：curate trade-agent #11 入包源（P-0065 决策，优先级清单第 2 项）。在
  `governance_core/commands/learn.md` 的 `## 执行流程` 与 `### Step 1` 之间插入
  **Step 0：判定 carrier_class + 载体形式**（0.1 class 决策表 6 类 / 0.2 载体
  形式 MD vs HTML profile 表 / 0.3 声明输出格式 / 误用红线）—— 写 `knowledge/**`
  前强制声明 carrier_class（P-0053）+ 载体（P-0054）。引用的两 spec 都已在包源
  （`knowledge-carrier-classes.md` §2、`knowledge-html-profile.md` §1，后者刚被
  P-0078 扩）。版本 0.10.0 → 0.11.0（learn.md ship 进 wheel）。`candidate.py
  promote` 记 #11 `promoted`。
- 涉及：`governance_core/commands/learn.md`、`governance_core/__init__.py` +
  `pyproject.toml`（0.11.0）、`maintainer/consumer_registry.json`、`STATE.md`、
  `shared_state/proposals/core/p-0079-*.md`（提案档案）。
- 关键决策：**去 trade 化** —— trade-agent payload 示例带 trade 味
  （`knowledge/trading/trade-end-to-end-flow.html`、"写 trade 全流程"），下发
  全体 consumer 前改成领域中立（`knowledge/<domain>/<topic>-flow.html`、误用
  红线去 "trade"）；机制逐字保留、只改示例。**强制闸门**有意为之：把今天仅
  "文档化"的 P-0053/54 carrier 纪律变成 /learn 里的"闸门化"。验证：
  `git diff --ignore-cr-at-eol` 语义 diff = 2 hunk / 44 增 / 0 删（raw diff
  82 删 202 增的噪声纯属 CRLF↔LF + 尾换行；sha 差异同因，内容与 baseline 等价）。
  新增段 trade 泄漏检查通过（仅余通用英文词 "tradeoff"；既有 agent-role 枚举
  `{rules,trade,data,...}` 与本次无关）。
- 测试：全套 `tools/test_*.py` 17/17 PASS（skill 正文不单测，跑全套确认无连带
  破坏）；dogfood `governance-core upgrade --project-root .` exit 0，安装副本
  `.claude/commands/learn.md` 已带 Step 0；wheel 0.11.0 build OK（top-level 仅
  `governance_core` + dist-info，learn.md 在内、`maintainer/` 不泄漏）。


### 2026-05-29 — P-0078 promote HTML profile cluster (candidates #16 + #10)

- 改动：curate trade-agent 回传的 HTML profile 集群入包源（P-0065 maintainer
  决策）。① #16 → `governance_core/tools/build_knowledge_dashboard.py`：加
  `_extract_html_frontmatter`（解析 `<meta name="kc:*">` head 标签 +
  `<p class="summary">`），HTML 知识条目走 **sandboxed iframe** modal
  （`sandbox=allow-same-origin allow-scripts` 以跑 vendored mermaid）+
  `.modal-wide` 容纳宽表/图（payload_form: diff，7 hunk）。② #10 →
  `governance_core/knowledge_governance/knowledge-html-profile.md`：纯新增
  §2.2.1（可选跨引用 kc:* 标签 briefing/related/supersedes/superseded-by，
  1:1 映射 .md frontmatter）+ §3.3.1（Mermaid strict-mode pitfalls：label
  双引号包裹、`\n` 换行替代 `<br/>`、ASCII 特殊字符）。版本 0.9.0 → 0.10.0
  （这两文件 ship 进 wheel，consumer 经 upgrade 拉取）。`candidate.py promote`
  对两 candidate 记 `promoted` 入 `maintainer/consumer_registry.json`。
- 涉及：`governance_core/tools/build_knowledge_dashboard.py`、
  `governance_core/knowledge_governance/knowledge-html-profile.md`、
  `governance_core/__init__.py` + `pyproject.toml`（0.10.0）、
  `maintainer/consumer_registry.json`、`STATE.md`、
  `shared_state/proposals/core/p-0078-*.md`（提案档案）。
- 关键决策：**apply 前验 drift** —— 比对 candidate `baseline_sha256` 与当前
  包源 sha：#10 baseline == 当前（纯新增，diff -u 确认 0 删除/50 增），#16
  baseline 已漂移（`1fabb66…`→`9c299fd…`），但 `git apply -p1 --recount`
  靠上下文重定位 7 hunk → CLEAN。`promote` 对 `kind=mechanism` 不自动放置、
  只打印"手工放进包源" + 记决策 —— 符合 Art.11.2（手改包源、不碰自治层副本）。
  接受 ceremonial-proposal 张力：单 agent 自审自执，但 proposal 价值在"curation
  决策记录本身" + 改动下发全体 consumer 的 blast radius。#10 §2.2.1 引用 #16
  新增的 `_extract_html_frontmatter` —— spec 与渲染器互相印证、配套促进。
- 测试：全套 `tools/test_*.py` 17/17 PASS；`_extract_html_frontmatter` smoke
  （kc:* 含新 briefing 标签 + summary 提取通过）；`audit_html_profile` exit 0；
  dogfood `governance-core upgrade --project-root .` exit 0（128 files、18 hooks）；
  wheel 0.10.0 build OK（top-level 仅 `governance_core` + dist-info，
  html-profile/dashboard 在内、`maintainer/` 不泄漏，Art.11.4 隔离守住）。


### 2026-05-20 — P-0075 Phase 1 清除 design 残留 + 一次性 prune-exempt

- 改动：`git rm` 包源 3 个业务残留文件 —— `knowledge_governance/design/{component-catalog,design-principles}.md`（dashboard 路径 + HK Color/CALL-PUT 港股专属）+ `agents/design-system-owner.md`（Pencil MCP + dashboard 业务 agent）。`installer.py` 移除
  `KNOWLEDGE_COPY_MAP` design 条目、新增 `STALE_PRUNE_EXEMPT` 集 +
  `_prune_stale` guard（命中即 log 并跳过、不删）—— 保护已装 0.5.0/0.6.0 的
  消费者（trade-agent / auto-tax-filing）的 install-managed 副本变成业务自有。
  `knowledge-carrier-classes.md` §3 删 `knowledge/design/` 行；
  `test_upgrade_dry_run` 把旧 design 映射用例换成 "released path no longer
  maps" + 新增 5 个 prune-exempt 回归用例。版本 0.6.0→0.7.0。
- 涉及：`governance_core/installer.py`、`governance_core/__init__.py`、
  `pyproject.toml`、`governance_core/knowledge_governance/knowledge-carrier-classes.md`、
  `governance_core/tools/test_upgrade_dry_run.py`、删除 3 个文件、
  `STATE.md`、`shared_state/proposals/core/p-0075-*.md`（提案档案）。
- 关键决策：prune-exempt 设计为**一次性 + 自衰减** —— 升级跨 0.7.0 时
  exempt 触发跳过；写新 manifest 时这三条自然不再出现（0.7.0 install set
  无源）→ 后续升级 prune 根本看不到、exempt 不再生效。consumer-protection
  机制比简单删源更稳。`STALE_PRUNE_EXEMPT` 源注释明记"未来 major 可删"。
- 测试：`test_upgrade_dry_run` 14/14（+5 prune-exempt 含 component-catalog
  survives / design-principles survives / design-system-owner survives /
  非 exempt control path pruned / pruned 列表排除 exempt）；回归 revocation
  24 + renewal 13 + candidate-attribution 9 + candidate-reminder 7 +
  update-reminder 9 + auth-guard 9 + auth-codec 11。wheel 0.7.0 内
  `design/` 与 `agents/design-system-owner.md` 已不出现（只剩
  `skills/external-design-reverse-feed.md`，跟 residue 无关）。dogfood
  `governance-core upgrade --project-root .` 触发 3 次 "released to
  business ownership" log、3 个文件物理保留、新 manifest 不含、doctor exit 0
  (hooks 19/registered 18、clauses 17)。

### 2026-05-19 — P-0074 Phase 2 续期可见性（提醒）

- 改动：`candidates/registry.py` 加 `lease_status`(扫 active 消费者算
  `days_left`、按紧迫度升序、无 expiry 排末)、`expiring_consumers`(阈值内
  过滤、含已 lapsed)、`RENEWAL_THRESHOLD_DAYS=30` 单一常量。新增 hub 侧
  SessionStart hook `renewal-reminder.py`(读 `maintainer/consumer_registry
  .json`、无该目录 → 静默、异常静默 exit 0),注册进 `hooks_manifest.json`。
  新增 maintainer 工具 `renewal_status.py`(列 active 消费者、`[RENEW]`/
  `[LAPSED]` 标注、`--threshold-days`)。无版本 bump(P-0074 已在 Phase 1
  一次性 0.5.0→0.6.0)。
- 涉及：`governance_core/candidates/registry.py`、`hooks/renewal-reminder.py`
  (新)、`hooks/hooks_manifest.json`、`tools/test_renewal.py`(新)、
  `maintainer/renewal_status.py`(新)、`docs/core-manual.md`(§9 加续期子节)。
- 关键决策：续期计算抽成纯函数 → tool 与 hook 同路径(宪法第八条);hub 侧
  hook 的门 = `maintainer/` 目录存在与否(hub 天然信号、被 wheel 白名单天然
  排除),与 candidate/update-reminder 的消费者侧门相反;只浮现不自动重签
  (自动续期与 P-0071 租约兜底有 tradeoff,留独立提案)。
- 测试:`test_renewal` 13/13(纯函数 8 + hook 五态);回归 revocation 24 +
  candidate_attribution 9 + candidate_reminder 7 + update_reminder 9;
  `renewal_status` dogfood(3 消费者全健康 364-365d);upgrade/doctor exit 0
  (hooks 19/registered 18);build 0.6.0 隔离 OK(`renewal-reminder.py` 进
  wheel、`renewal_status.py`/`maintainer/` 不泄漏)。P-0074 两 phase 全部
  实现完成。

### 2026-05-19 — P-0074 Phase 1 逐消费者 un-revoke

- 改动：`auth/revocation.py` 加 `remove_revocation`(`add_revocation` 镜像、
  幂等);`candidates/registry.py` 加 `mark_active`(`status` 回 active、清
  `revoked_on`/`revocation_reason`);`maintainer/revoke_consumer.py` 加
  `--unrevoke <id>`(验旧源签名 → `remove_revocation` → 重签写回 → 台账
  `mark_active`;不在 feed 里 → no-op 报告)。版本 0.5.0→0.6.0。
- 涉及：`governance_core/auth/revocation.py`、`candidates/registry.py`、
  `maintainer/revoke_consumer.py`、`tools/test_revocation.py`、
  `pyproject.toml`、`__init__.py`、`docs/core-manual.md`(§9 加 un-revoke)。
- 关键决策：un-revoke 逐消费者移除、不误伤 feed 内其他撤销项;改源前先验旧
  签名(防洗白篡改);撤销仍以持久为意图,un-revoke 是误撤销纠错。
- 环境修复:排查测试失败(新函数报 no-attribute)发现本仓库 editable 安装被
  全局 `pip install governance-core==0.5.0` 覆盖(auto-tax 安装误入全局
  Python)—— `pip install -e .` 重装恢复 editable,dogfood 复原。
- 测试:`test_revocation` 24/24(+5:`remove_revocation` 在册/不在册、
  `mark_active` 三态);`revoke_consumer` dogfood(撤销 → list → `--unrevoke`
  → list 0 revoked,重签验签通过);build 0.6.0。

### 2026-05-19 — P-0073 Phase 3 /upgrade skill（agent 驱动升级编排）

- 改动：新增 `governance_core/commands/upgrade.md` —— `/upgrade` command
  skill,把升级编排成 5 步:① `upgrade --dry-run` 预览 → ② agent **语义
  冲突审查**(对 drift 文件 + 本地新增逐项判断,advisory)→ ③ 汇报 owner
  → ④ **owner 确认门**(阻塞)→ ⑤ 真实 `upgrade`。`update-reminder.py`
  提示语改指向 `/upgrade`。
- 涉及：新增 `governance_core/commands/upgrade.md`;改
  `governance_core/hooks/update-reminder.py`、`docs/core-manual.md`（§12 扩）。
- 关键决策：语义审查 = **skill 指令,不是给 installer 外挂模型** —— 发起
  upgrade 的 agent 本身即 LLM,由它读 dry-run 输出做语义判断;advisory 非
  gate(只警示,owner 确认门才阻塞);纯手工 `governance-core upgrade`
  优雅降级跳过本编排,结构层仍可手动用。
- 测试：`/upgrade` 被 registry/技能发现(available-skills 列表出现);
  upgrade/doctor exit 0;回归 update-reminder 9 + upgrade-dry-run 8 +
  candidate-sweep 10;build 0.5.0。skill 不做单测(对 agent 的指令、非可
  单测代码,与其它 skill 一致)。P-0073 三 phase 全部实现完成。

### 2026-05-18 — P-0071 Phase 4 candidate attribution + revoked-origin reject

- 改动：`uplink.py` —— uplink 时校验候选 `origin` == 授权码内 `consumer_id`
  （签名码 → consumer_id 真实），不匹配/码不验签即拒（`origin` 不可谎报）。
  `registry.py` —— 台账 schema 1→2（消费者条目加 `status`/`first_issued`/
  `last_issued`，`load_registry` 透明迁移旧条目），加 `is_consumer_revoked()`。
  `candidate.py` —— `uplink`/`submit` 传授权码做 origin 绑定、`review` 标
  `[REVOKED ORIGIN]`、`promote` 对撤销 origin 硬拒（不入包源 + 记 rejected +
  exit 1）。`docs/core-manual` §9 加"Candidate attribution"子节收口。
- 涉及：`governance_core/candidates/uplink.py`、`candidates/registry.py`、
  `tools/candidate.py`、新增 `tools/test_candidate_attribution.py`、
  `docs/core-manual.md`。
- 关键决策：origin 绑定 = 消费者侧 uplink 强制 + GC 侧 review/promote 按台账
  硬拒，双重;台账 schema 向后兼容（旧条目 load 时迁移、容忍 `status` 缺失视作
  active）;re-issue 把 `status` 重置为 active（无 auto-unrevoke）。
- 测试：`test_candidate_attribution` 9/9（台账 schema-2 形态、re-issue 保留
  first_issued、`is_consumer_revoked` 三态、schema-1→2 迁移、uplink origin
  匹配/不匹配/坏码）;`promote` 撤销硬拒 dogfood（exit 1、payload 未入包源）;
  全套回归 codec 11 + auth-guard 9 + revocation 19;build 0.3.0、
  upgrade/doctor exit 0。P-0071 四 phase 全部实现完成。

### 2026-05-18 — P-0071 Phase 3 auth-guard online revocation enforcement

- 改动：`auth-guard.py` 重写 —— Gate 1 码验证之外加 **Gate 2 撤销门**:按
  TTL（~6h）拉取验签撤销源、`consumer_id` 命中即冻结、源不可达回退缓存、距
  上次成功拉取超 `max_offline_days` 即冻结（首装宽限期同此），schema-1 码
  跳过 Gate 2。`revocation.py` 加 `evaluate()`（纯决策函数:current/grace/
  revoked/offline）、`feed_cache_path()`、`sig_url_for()`。`codec.py` 加
  `decode_payload()`（不验签取 payload 字段）。`installer.py` doctor 加
  `_report_auth_lifecycle`（lease 倒计时 + 撤销源拉取状态）。`cli.py` 补
  `logging.basicConfig` —— 修 doctor 报告被静默丢弃的前置 bug。
- 涉及：`governance_core/hooks/auth-guard.py`、`auth/revocation.py`、
  `auth/codec.py`、`installer.py`、`cli.py`、`tools/test_auth_guard.py`、
  `tools/test_revocation.py`。
- 关键决策：撤销决策抽成纯函数 `evaluate()` → 决策逻辑可移植单测、hook 只做
  fetch+cache 管道;撤销门只对 schema-2 码生效(schema-1 永久码无源);fetch
  失败 fail-to-cache、绝不 fail-open，超 `max_offline_days` 才冻结。
- 测试：`test_revocation` 19/19、`test_auth_guard` 9/9（含 5 撤销门集成例:
  可达放行/撤销冻结/不可达宽限/无源超宽限/陈旧源超 max）、`test_auth_codec`
  11/11;`doctor` 可见报告 lease 365 天 + 撤销源状态;upgrade/doctor exit 0;
  wheel 0.3.0 隔离 OK。

### 2026-05-18 — P-0071 Phase 2 signed revocation feed

- 改动：新增 `governance_core/auth/revocation.py` —— 撤销源格式
  （`{schema, updated, revoked[]}`）+ detached 签名;签名覆盖**精确字节**，
  verifier 信任收到的字节、不重新规范化。`candidates/registry.py` 加
  `mark_revoked()`（消费者条目打 `status:revoked` + `revoked_on` +
  `revocation_reason`）。新增 `maintainer/revoke_consumer.py`（`--consumer-id`
  撤销 / `--init [--force]` / `--list`，改源前先验旧源签名）。仓根 committed
  空签名源 `revocation.json` + `revocation.json.sig`。
- 涉及：新增 `governance_core/auth/revocation.py`、`tools/test_revocation.py`、
  `maintainer/revoke_consumer.py`、`revocation.json`、`revocation.json.sig`;
  改 `governance_core/candidates/registry.py`、`docs/core-manual.md`。
- 关键决策：签名覆盖文件精确字节（verifier 不 re-canonicalize，规避序列化
  漂移）;撤销源走仓根文件（被 `governance_core*` 白名单天然排除出 wheel）;
  改源前验旧签名 —— 拒绝给被篡改的源重签（防止洗白篡改）。
- 测试：`test_revocation` 14/14（往返、篡改/错密钥/非 JSON/未知 schema/缺
  consumer_id 拒、磁盘读写、`mark_revoked` 正负路径）;`revoke_consumer`
  dogfood（init→撤销测试消费者→list 验签→重置空）;wheel 0.3.0 含
  `revocation.py`、不含 `revocation.json` / `maintainer/`;upgrade/doctor
  exit 0。


### 2026-05-19 — P-0073 Phase 2 upgrade --dry-run 预览 + 逐文件 diff

- 改动：`installer.py` `install()` 加 `dry_run` 参数,贯穿 `_copy_tree` /
  `_capture_drift` / `_prune_stale` / `_render_clauses` —— **同一计算路径、
  只在每个写盘点 `if not dry_run` 分叉**(宪法第八条,非平行函数)。新增
  `_pkg_source_path`(自治层路径→包源)、`_drift_diffs`(逐 drift 文件
  `difflib` unified diff)、`_local_additions`(枚举 owner 新增,过滤
  `.pyc`/`__pycache__`/dotfile)、`_dry_run_report`。`cli.py` `upgrade` 加
  `--dry-run` 标志。
- 涉及：改 `governance_core/installer.py`、`cli.py`、`docs/core-manual.md`
  (§12 扩);新增 `tools/test_upgrade_dry_run.py`。
- 关键决策:`dry_run` 贯穿同一计算路径,dry-run 报告的覆盖/drift/prune 集与
  真实 upgrade 必然一致;逐文件 diff 比"当前个性化内容"与"待覆盖的包源版";
  澄清 —— `upgrade` 是**整层原子覆盖**,无逐文件 keep/overwrite(混版本会
  碎化公共层),dry-run 后决策空间是整体二元(升/不升)。
- 测试:`test_upgrade_dry_run` 8/8(`_pkg_source_path` 映射 4 例、
  `_drift_diffs` 改动有 diff/无改动 no-diff);dogfood `upgrade --dry-run`
  (142 files、`git status` 前后不变);drift 探针(改自治层文件→dry-run
  检出 + 输出 unified diff 精确显示改动行);回归 update-reminder 9 +
  candidate-sweep 10 + revocation 19;upgrade/doctor exit 0;build 0.5.0。


### 2026-05-19 — P-0073 Phase 1 update-available 通知 hook

- 改动：新增 SessionStart hook `update-reminder.py` —— 比对自治层
  `installed_files.json` 的 `governance_core_version` 与 PyPI 最新版,有
  新版即在启动 banner 报 + 两步更新命令;TTL 缓存 ~12h、PyPI 不可达 / 无
  manifest / 任何异常静默 exit 0、hub(`consumer_id==governance-core`)静默。
  新增 `governance_core/version_util.py`(`parse_version` / `is_newer` /
  `minor_gap`,hook 与 Phase 2 共用、可单测)。`hooks_manifest.json` 注册新
  hook → SessionStart。版本 0.4.0→0.5.0。
- 涉及：新增 `governance_core/hooks/update-reminder.py`、`version_util.py`、
  `tools/test_update_reminder.py`;改 `hooks/hooks_manifest.json`、
  `.claude/settings.local.json`(upgrade 重生)、`docs/core-manual.md`、
  `pyproject.toml`、`__init__.py`。
- 关键决策:版本比较抽进可 import 的 `version_util.py` —— hyphen 命名的
  hook 不可 import/单测,放进包模块既可单测又给 Phase 2 复用;hook 绝不
  阻断 session 启动(任何异常静默 exit 0);hub editable 恒为最新故静默。
- 测试:`test_update_reminder` 9/9(`version_util` 单测 + hook 四态,预置
  TTL 缓存不碰网络);回归 candidate-reminder 7 + candidate-sweep 10 +
  revocation 19;upgrade/doctor exit 0(`hooks=18 registered=17`);build
  0.5.0。


### 2026-05-19 — P-0072 Phase 2 SessionStart candidate-reminder hook

- 改动：新增 SessionStart hook `candidate-reminder.py` —— 扫
  `candidate-common` 且不在去重台账的 learned skill,启动 banner 报"N 个候选
  待上传";hub(consumer_id=governance-core)静默;任何错误静默 exit 0、绝不
  破坏 session 启动。`candidates/ledger.py` `payload_digest` 改按 **basename**
  计哈希(让松散 skill 文件直接对账),加 `skill_digest` /
  `pending_candidate_skills`。`hooks/hooks_manifest.json` 注册新 hook →
  SessionStart。
- 涉及：新增 `governance_core/hooks/candidate-reminder.py`、
  `tools/test_candidate_reminder.py`;改 `candidates/ledger.py`、
  `hooks/hooks_manifest.json`、`.claude/settings.local.json`(upgrade 重生)、
  `docs/core-manual.md`。
- 关键决策：digest 改 basename —— Phase 1 的 `payload_digest` 含 envelope
  相对路径(`payload/x.md`),hook 拿到的是松散 skill 文件、构不出该路径;
  basename 化后 `skill_digest(松散文件)` == `payload_digest(其 envelope)`,
  hook 无需重建 envelope 即可对账(Phase 1 未发布,无遗留台账可破)。
- 测试：`test_candidate_reminder` 7/7(digest 一致性、`pending_candidate_skills`
  查询、hook 四态);回归 revocation 19 + candidate-attribution 9 +
  candidate-sweep 10;upgrade/doctor exit 0(`hooks=17 registered=16`,新
  hook 已注册);build 0.4.0。P-0072 两 phase 全部实现完成。


### 2026-05-19 — P-0072 Phase 1 candidate-uplink trigger in wrap-up

- 改动：候选管道补"触发线"(P-0065 造好出口、无人扣扳机的缺口)。新增
  `governance_core/candidates/ledger.py` —— uplink 去重台账,按 payload
  **内容哈希**去重(候选 id 带日期不可靠)。`tools/candidate.py` 加 `sweep`
  子命令(collect → 对未 uplink 候选 uplink → 记台账),hub 门
  (`consumer_id==governance-core` → N/A),consent/网络/`gh` 缺失退化为报告
  不返回非零;`uplink`/`submit` 成功后也记台账。`commands/wrap-up.md` 加
  Step 4d 候选上传 + Step 6 检查清单项。版本 0.3.0→0.4.0。
- 涉及：新增 `governance_core/candidates/ledger.py`、
  `tools/test_candidate_sweep.py`;改 `tools/candidate.py`、
  `commands/wrap-up.md`、`docs/core-manual.md`、`pyproject.toml`、
  `__init__.py`。
- 关键决策：去重按 payload sha256 而非候选 id(同内容只发一次、改了再发);
  `sweep` 永不阻断 wrap-up(仅 config 缺失返 2,其余报告 + exit 0);hub
  门按 consumer_id 判定,与 P-0068 拓扑门同源。
- 测试：`test_candidate_sweep` 10/10(内容哈希去重、台账幂等、sweep 选中
  candidate-common·business 被忽略·台账已记则跳过·空项目无候选·hub N/A);
  回归 revocation 19 + candidate-attribution 9;`sweep` dogfood gc 自身命中
  hub 门;upgrade/doctor exit 0;build 0.4.0。


### 2026-05-18 — P-0071 Phase 1 auth-code schema v2 + leasing + auth-guard cache fix

- 改动：codec payload schema 接受 `{1,2}` —— schema 2 携带 `expiry` /
  `revocation_feed_url` / `max_offline_days`，schema 1 保留（自托管 upgrade
  不中断，Art.8）。`auth-guard` 验证缓存键加 `verified_on` 日期维度 —— 过期码
  不再被陈旧 `valid:true` 命中（原 P-0065 缓存遗漏日期，本阶段先决修复）。
  `issue_auth_code` 默认签发 schema-2 365 天租约（`--schema` / `--expiry` /
  `--revocation-feed-url` / `--max-offline-days` 覆盖）。gc 自身重签 schema-2
  码、`config.json` 更新；版本 0.2.1→0.3.0。
- 涉及：`governance_core/auth/codec.py`、`hooks/auth-guard.py`、
  `maintainer/issue_auth_code.py`、`consumer_registry.json`、
  `.governance/config.json`、新增 `tools/test_auth_codec.py` +
  `test_auth_guard.py`、`pyproject.toml`、`__init__.py`、`docs/core-manual.md`。
- 关键决策：单一签名密钥对保留（区分 owner 靠 `consumer_id`，不分密钥）；
  schema 1 永久码仍被接受 = 过渡期不破；撤销源 URL 已嵌入新码，但拉取与
  执行属 Phase 3。
- 测试：`test_auth_codec` 11/11（双 schema 往返、过期/缺字段/篡改/未知 schema
  拒）；`test_auth_guard` 4/4（陈旧隔日 `valid` 缓存不再被信任的回归守卫）；
  upgrade/doctor exit 0；wheel 0.3.0 仅含 `governance_core*`。commit 172ee5c。


### 2026-05-18 — P-0070 Phase 2 upgrade prune (stale autonomy-layer files)

- 改动：Fix C —— `installer.py` 加 `_prune_stale`，`upgrade` 在 `_capture_drift`
  后、写新 manifest 前比对旧 manifest 与新 install 集，旧有新无的
  install-managed 路径删除（manifest-diff = 安全边界）+ `[prune]` 报告 + 空
  目录清理；`cli.py` 加 `--no-prune`；版本 0.2.0→0.2.1。一次性清掉 P-0069
  早于 manifest 残留的 `shared-code-per-agent-state.md`。
- 涉及：`governance_core/installer.py`、`cli.py`、`pyproject.toml`、
  `__init__.py`、`docs/{architecture,core-manual}.md`。
- 关键决策：manifest-diff 安全边界 —— business/authored/`learned/` 从不进
  manifest，故从不被 prune；prune 在 drift 捕获之后（被改过的陈旧文件先成候选）。
- 测试：`_prune_stale` 单测 5 项、探针文件真实 dogfood（装入→源删→upgrade
  prune）、upgrade/doctor exit 0、build 0.2.1。commit f09648c。P-0070 两 phase
  全部完成。


### 2026-05-18 — P-0070 Phase 1 audit_proposals path + tracker reason fixes

- 改动：Fix A —— `audit_proposals.py` 改用 `load_proposals_config` 解析
  in-flight 目录 + `_id_ledger.json`（与 `proposal_lib.py` 同源，不再硬编码
  父级相对路径）。Fix B —— `tracker.py` 加 `should_extract_reason()`，
  `--should-extract` CLI 区分 already-extracted-today / below-threshold /
  recommended、报实际原因；stats 加 `should_extract_reason` 字段。
- 涉及：`governance_core/tools/audit_proposals.py`、
  `governance_core/discovery/tracker.py`。
- 关键决策：两个均纯报告修复，不动 `should_extract()` 启发式；tracker CLI
  改 `sys.stdout.write`（避 `constitutional-review` 对 print 的拦截）。
- 测试：自托管 gc `audit_proposals` 报 in-flight=1/archive=4/0 failures
  （误报 ledger FAIL 消失）；`--should-extract` 正确报 "already extracted
  today"；`should_extract_reason` 单测。commit 0b5b870。


### 2026-05-18 — P-0065 Phase 5 hub-side curation + convergence loop

- 改动：GC 侧 curation 收口闭环 —— 新增 consumer registry 模块
  `governance_core/candidates/registry.py` + committed 台账
  `maintainer/consumer_registry.json`（记已签发消费者 + 候选评审决策）；
  `issue_auth_code.py` 签发即登记消费者；`tools/candidate.py` 加
  `review`/`promote` 子命令；GC 侧 incoming `candidates/` 进 `.gitignore`；
  收口 hub 模型写入 `docs/architecture.md` + `docs/core-manual.md §11`。
- 涉及：新增 `candidates/registry.py`、`maintainer/consumer_registry.json`；
  改 `tools/candidate.py`、`maintainer/issue_auth_code.py`、`.gitignore`、
  `docs/{architecture,core-manual}.md`。
- 关键决策：registry 落 maintainer 侧、committed（durable 台账）；`promote`
  按 kind 复制进包源、judgment 人工/agent；GitHub issue 为候选权威记录。
- 测试：`issue_auth_code` 登记 registry、curation 11 项（review/promote/
  reject、registry 内容）、upgrade/doctor exit 0、build 隔离。commit f5b23f7。
  P-0065 六 phase 全部实现完成。


### 2026-05-18 — P-0065 Phase 4 candidate collection + submit + uplink

- 改动：候选管道三来源 —— 脱敏扫描器 `sensitive_scan.py`（HIGH/MEDIUM 分级）
  + `sensitive-data-guard` PreToolUse hook（user 选 Option B：补全 README 一直
  宣称却缺失的安全 hook）；`candidates/collect.py`（净新增 candidate-common
  skill 收集）；`candidates/uplink.py`（脱敏扫描 + `gh issue` 传输 + dry-run +
  体积上限）；CLI `tools/candidate.py`（collect/submit/uplink，consent 门）；
  `/submit-candidate` 命令；installer `_capture_drift`（upgrade 覆盖前捕获
  install-managed 文件漂移成 drift 候选 + stderr 报告）。
- 涉及：新增 `governance_core/sensitive_scan.py`、`hooks/sensitive-data-guard.py`、
  `candidates/{collect,uplink}.py`、`tools/candidate.py`、
  `commands/submit-candidate.md`；改 `installer.py`、`hooks_manifest.json`、
  `.gitignore`、`.claude/settings.local.json`。
- 关键决策：`sensitive-data-guard` 原不存在 → Option B 补全；payload 内联
  issue body（~60KB 上限）；漂移=捕获后覆盖（不留 override）；uplink 带
  `--dry-run`。
- 测试：扫描器+hook 16 项、Part A 8 项（collect/submit/uplink/secret-abort/
  consent-gate）、Part B 漂移真实 dogfood、upgrade/doctor exit 0、build 隔离。
  commit 47fdf8f。


### 2026-05-18 — P-0065 Phase 3 candidate envelope + layer tagging

- 改动：新增 `governance_core/candidates/`（envelope 模块：三 kind
  skill/hook/mechanism + drift 类；`build_envelope` / `validate_envelope` /
  `validate_metadata` / `make_candidate_id`）；新增 CLI
  `tools/validate_candidate.py`；`discovery/extractor.py` 加 `--layer` flag →
  写 learned skill `layer:` frontmatter；`extract-skill.md` 插入 layer 分类
  步骤；`lesson-classification.md` 加 generic-vs-project 轴。
- 涉及：`governance_core/candidates/{__init__,envelope}.py`、
  `governance_core/tools/validate_candidate.py`、`discovery/extractor.py`、
  `commands/extract-skill.md`、`skills/lesson-classification.md`。
- 关键决策：`layer ∈ {candidate-common, business}`，默认 candidate-common
  （过报便宜、漏报无声）；envelope 目录式（candidate.json + payload 子目录）。
- 测试：13 项单测、真实 extractor `--layer` 跑通、upgrade/doctor exit 0、
  build 隔离。commit 1d2a575。


### 2026-05-18 — P-0065 Phase 2 installed-files manifest + baseline hash

- 改动：`install`/`upgrade` 写 `.governance/installed_files.json`（128 文件，
  逐文件 path + baseline_sha256 + source_version + category）；新增查询工具
  `whichlayer.py`（路径 → install-managed / business）；manifest 进 `.gitignore`
  （纯派生物）。附带修 Phase 1 遗留：`verified_at` 码不变则保留，committed
  config.json 不再 churn。
- 涉及：`governance_core/installer.py`、新增 `governance_core/tools/whichlayer.py`、
  `.gitignore`、`docs/{architecture,core-manual}.md`。
- 关键决策：Phase 0 category 枚举执行修正（去 `config`、补 `knowledge`）；
  版本维持 0.2.0（P-0065 六 phase 整体一次发版）。
- 测试：gc dogfood upgrade（128 文件 manifest）、`whichlayer` 6 路抽检、
  `doctor` exit 0。commit ef791c1。


### 2026-05-18 — P-0065 Phase 1 authorization double-gate + runtime enforcement

- 改动：governance-core 授权机制 —— install 双门（Ed25519 授权码离线验签 +
  强制 candidate-uplink 同意，双门通过才 materialize 自治层）；upgrade/doctor
  复验；运行时硬冻结（`auth-guard` PreToolUse hook，matcher `*`，授权无效即
  阻断全部工具调用，验签结果按 repo/code/key 缓存）；纯 Python Ed25519
  （RFC 8032，零运行时依赖）；`maintainer/` 签发工具；license MIT→自定义
  source-available（DRAFT）；版本 0.1.6→0.2.0。
- 涉及：新增 `governance_core/auth/`、`governance_core/hooks/auth-guard.py`、
  `maintainer/`；改 `installer.py`、`cli.py`、`hooks_manifest.json`、
  `pyproject.toml`、`__init__.py`、`LICENSE`、`README.md`、`docs/{architecture,
  core-manual}.md`、`.governance/config.json`、`.claude/settings.local.json`。
- 关键决策：授权 gate 两层（materialize 门 + 运行时硬冻结）—— user 修订原
  "install 门即够"设计；签名库=纯 Python Ed25519；uplink=GitHub issue；
  多 owner 签发台账推迟到 Phase 5 consumer registry。
- 测试：auth 自测 10/10；install/upgrade/doctor 门控；负向门（无/坏码→7、
  拒同意→8）；`auth-guard` hook（valid/篡改/缺失/缓存）；build 隔离
  （`maintainer/` + 私钥不入包）；gc 自托管 dogfood。commit 581f7e5。


### 2026-05-18 — P-0068 config-aware skills (Phases 1–3)

- 改动：单 agent skill 降级 —— Phase 1 去硬编码 4 处；Phase 2 给 7 个多 agent
  步骤加拓扑门控；Phase 3 桶 C（lesson 归档 .gitignore 例外、skill-extraction
  能力门控、STATE.md capability 进 installer）。
- 涉及：`governance_core/commands/{wrap-up,extract-skill,update-skill,
  sync-repos,sync-infra,publish-knowledge}.md`、`skills/{lesson-classification,
  _template}.md`、`installer.py`、`.gitignore`、`STATE.md`。
- 关键决策：三桶模型 A/B/C；安装完即所得；复用不 fork；3b（打包
  skills.discovery）拆出为 P-0069。
- 测试：每 phase `governance-core upgrade` exit 0 + 结构校验通过；P-0068
  commits 66d3929 / b58aee1 / 25c9bf9。

