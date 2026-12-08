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
