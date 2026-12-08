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
