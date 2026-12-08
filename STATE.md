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
