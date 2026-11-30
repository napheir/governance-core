---
theme: universal
owner: core
---

# /proposal - Proposal 状态机操作 v2

封装 proposal 生命周期：起草 / 审批 / 实施 / 归档。**所有原子操作通过
`tools/proposal_lib.py` CLI 完成**（filelock + 原子写 + 自动 State Log + audit
ledger snapshot）。Agent 不直接 Edit frontmatter / 不直接动 body 之外的字段。

存储与状态机契约：
- `contracts/proposal_frontmatter_schema.md` v1.4.0（id / agent / status / 三方一致 / mutex）
- 物理位置：`shared_state/proposals/<agent>/p-NNNN-<slug>.md`（in-flight，不进 git）
- 归档位置：`proposals/_archive/<YYYY>/p-NNNN-<slug>.md`（terminal 后进 git）
- 配置：`config/proposals_config.json`（路径 / lock / agents 枚举）

---

## 子命令一览

| 命令 | 作用 | 状态转移 |
|------|------|---------|
| `/proposal classify <description>` | 三值 gate：决定是否需要 proposal | （只读） |
| `/proposal create --slug X --title "Y" [--agent Z]` | 起草新 proposal，自动分配 P-NNNN | (新文件) → draft |
| `/proposal submit <id>` | 请 user 评审 | draft → pending |
| `/proposal approve <id>` | owner 本人写了本提案编号的批准句（P-0142 批准信号门，不设豁免；P-0108 研究门：Current State 须达标；P-0124 设计门：复杂提案 Design & Contract 须达标，否则 BLOCK） | pending → approved |
| `/proposal start <id>` | 实施开始（可选；短任务可跳过） | approved → in-progress |
| `/proposal complete <id> [--commit <hash>]` | reconcile + 实施完成 + 自动归档 | (approved\|in-progress) → implemented → archive |
| `/proposal run <id> [--execute]` | 执行 execution-class 提案的 per-phase gate（dry-run 默认）；orchestrated 提案先显示 Workflow 声明 | （只读 / 执行） |
| `/proposal orchestrate <id> --set workflow` | 把草稿标为 Workflow 执行（`--clear` 撤销），P-0134 | （不转移状态） |
| `proposal_lib.py reconcile --id X --commit H` | as-built 覆盖差（advisory，complete step-0） | （只读） |
| `/proposal reject <id> --reason "..."` | user 明确否决 | pending → rejected |
| `/proposal supersede <id> --by <new-path>` | 被新方案替代（**本仓库内**） | (任意) → superseded |
| `/proposal upstream <id> --to-hub <ref>` | 替代方案已上送到 hub（**另一仓库**） | (任意) → upstreamed |
| `/proposal link <id> --related <ref>` | 加 `related` 交叉引用（`P-NNNN` 会被校验） | （不转移状态） |
| `/proposal link <id> --handoff-to <agent>` | 标记跨 agent handoff（`--clear-handoff` 撤销） | （不转移状态） |
| `/proposal list [--include-terminal]` | 列出 in-flight + (可选) archive | （只读） |
| `/proposal show <id>` | 显示 frontmatter + body 预览 | （只读） |
| `/proposal path <id>` | 解析 id 到当前文件路径 | （只读） |

`<id>` 始终是 `P-NNNN` 形式（大写 P，四位数）。

---

## `classify` — 入口三值 gate（codex-inspired）

任何非平凡 Edit/Write 之前，先做分类。**返回三值之一**：

| 输出 | 含义 | 下一步 |
|------|------|--------|
| `NO_PROPOSAL` | 任务清晰、单 scope、低风险 | 直接 commit / Plan mode |
| `PROPOSAL_REQUIRED` | 跨 scope / 跨 clone / 治理 / 多 phase / 需审 | 调 `/proposal create` |
| `NEEDS_CLARIFICATION` | scope 模糊，能影响实施方式 | 找 user 问最小必要问题 |

### 必判 PROPOSAL_REQUIRED 的条件

- 改全局治理：`CLAUDE.md` / `contracts/` / `agent_rules/` / hook 源 / skill 体系 / scope 规则
- 多 phase / 跨仓库 / 跨目录 / 架构级 / security-sensitive / 需 rollback
- 安装依赖 / 改 secrets handling / 改自动化策略 / 改 generated state
- User 明确要求 proposal / plan approval / staged execution

### 可判 NO_PROPOSAL 的条件

- 单 agent scope 内、本 session 可执行完毕的局部修改
- 简单 bug fix（窄文件 + 清晰复现）
- 纯解释 / 翻译 / 总结 / 只读检查
- User 明确要求"立即查 X"类命令

### 输出格式

```
[classify] PROPOSAL_REQUIRED
reason: 触及 `agent_rules/` 写权限规则，是跨 agent 治理变更
evidence: 已读 `agent_rules/rules.allow.txt:1-20`、`hooks/edit-write-guard.py:40`
scope (建议): 加 rules.allow.txt 一行 + Phase 0 走 /iterate-constitution
```

`evidence:` 行记录"判定前实读了哪些源"（file:line / 度量），是 P-0108 研究范式
的 point-of-change 维度在 classify 出口的落点；空着 = 凭印象判定，应补读。

判 `NEEDS_CLARIFICATION` 时附最小必要问题（1–2 条）。

---

## 执行流程

### `classify <description>`

1. 读 `.claude/skills/proposal-vs-plan-mode-vs-commit.md` decision flow（指导 NO_PROPOSAL 判定）
2. 应用上述"必判 / 可判"条件表
3. 不动文件，输出三值 + reason + 建议 scope（如 PROPOSAL_REQUIRED）或最小问题（如 NEEDS_CLARIFICATION）

> **召回模块（P-0124：必跑，非可选）**：classify 时**必须**跑
> `python tools/proposal_suggest.py "<description>"` surface 三路机械召回 ——
> ① 类似 / 相关 proposal、② 起草检查项 / 历史经验、③ likely scope owner
> （按 `agent_rules/*.allow.txt`）。`create` 子命令在写完 scaffold 后**自动 emit**
> 这三节（不再是单独 opt-in 步骤）。输出只读、不阻断、决策权在起草 agent；每节
> 空集显式渲染 `（无）`。② 数据源为 `knowledge/governance/proposal-drafting-checklist.md`
> （通用 seed，消费者自维护其条目）。

### `create --slug X --title "Y" [--agent Z]`

调 `python tools/proposal_lib.py create --slug X --title "Y" [--agent Z]`：

1. lib 内部 filelock 内扫所有 in-flight + archive + legacy 文件，求 max NNNN + 1
2. 写 v2 scaffold 到 `shared_state/proposals/<agent>/p-NNNN-<slug>.md`
3. frontmatter: `id` / `agent` / `status: draft` / `created` / `owner`
4. body 段序：**Decision Card**（P-0139，给 owner 先读）/ Trigger / **Current State (read, not assumed)** / Scope /
   **Design & Contract** / Non-Goals / **Open Questions** / Alternatives & Rationale /
   Guardrails / Phases（含 Phase 0 governance bootstrap slot）/ Approval Criteria
   （checklist 形式）/ Validation Plan / Rollback / Risks / State Log
5. State Log 已有一行 `YYYY-MM-DD: draft created by <agent> agent (P-NNNN)`
6. **自动 emit** proposal_suggest 三路召回 ①②③ 到 stdout（P-0124；best-effort，
   召回失败只 WARN 不阻断 create）

`--agent` 缺省时按本 clone 的身份自动确定：clone 目录对照 `.governance/config.json` 的
`agents[].clone_dir`（单 agent 配置即唯一 agent），与检出的分支无关；身份无法解析时报错，需显式传 `--agent`。

Agent 收到 scaffold 路径后，**填充各段内容**（直接 Edit 文件 body 部分，不动 frontmatter）。
多 agent 项目里，这类 body Edit 会由 own-write hook 记入 shared_state 写日志，并记在本 agent 名下，所以不会被当成"别人改了你的内容"（P-0136）。用 shell 命令改则不会记入日志，照样会报警。

> **P-0108 研究段**：
> - `## Current State (read, not assumed)` —— 实读 point-of-change 现状并 cite ≥1
>   `file:line`；**approve 时硬门校验**（form：段在、非占位、有具体引用），不达标
>   `approve` 被 lib BLOCK，须补研究或 `--allow-empty-current-state` 豁免。
> - `## Alternatives & Rationale` —— proportionate：单一显然解写"单一显然解 + 理由"；
>   设计抉择权衡 ≥2 方案 + 取舍。

> **P-0124 设计段（比例化、有条件 gate）**：
> - `## Design & Contract` —— 记录 HOW-designed。三个 H3 子项：
>   - **Interfaces, I/O & Realization**：每个新/改边界（fn / CLI / file / endpoint）
>     的签名 + 消费的 INPUT（哪些字段）+ 产出的 OUTPUT（哪些字段）。**每个用户可见
>     能力 / 每处 mutation 都要点名 end-to-end 执行组件**（server / daemon / CLI /
>     agent / static-file）；能力无命名执行机制 = 设计错误，要么建、要么在 Non-Goals
>     显式 defer，不留模糊中间态（防 Todo-Board 式"静态页当后端交付"漂移）。
>   - **Field Dictionary**：每个跨边界字段；若持久化 / 跨 agent，点名治理它的
>     `contracts/` 文件（不另起平行词表与 `contracts/` 漂移）。
>   - **Flow**：producer → transform → consumer → sink。
> - **条件门**：仅**复杂提案**（≥2 个非占位 `### Phase`，**或** `## Scope`
>   file-token 触及 `contracts/`）在 approve 时硬门校验三子项 form（剥占位后非空、
>   或显式 `N/A — <reason>`）；简单提案空 Design & Contract 仍可 approve。不达标
>   `approve` 被 lib BLOCK，须补设计或 `--allow-thin-spec`（在 `--note` 说明理由）豁免。
> - `## Open Questions` —— approve 前应解决 / 显式 defer 的已知未决设计点；
>   **轻量、不 gate**，approver 逐条裁定，无内容写 `None`。
> - `## Approval Criteria` 为 **checklist**：从上面规格派生可勾选的具体检查项
>   （非复述 goals），含"每个 Field Dictionary 项点名 `contracts/`"、"每个能力/mutation
>   有命名 realizer"、"Open Questions 已决/已 defer"等。

### `submit <id>`

调 `python tools/proposal_lib.py transition --id P-NNNN --to pending --note "submit for review"`。

语义：**draft → pending = "请 user 看"**。此后 proposal 进入 session-context.py 的 pending 列表，user 会在 SessionStart 时看见。

**决策卡（P-0139）**：submit 前先把文件顶部的 `## Decision Card` 填好（不超过 8 行，用 owner 的语言；格式见 skill `owner-decision-card`）。请 owner 审时，消息开头就给这张卡，结尾列"等你处理"。缺卡、仍是占位符或超过 8 行时，lib 打印 WARN，但不会阻断；确实不需要卡时可用 `--allow-no-card`，并在 `--note` 写明理由。

### `approve <id>`

**批准信号（P-0142）**：只有 owner **本人在本 turn 的消息**里写出本项目配置的批准句、且编号就是这个提案，才算批准。批准句配置在 `.governance/config.json` 的 `proposal_approval_signals`，例如 `["批准 {id}"]` 表示"批准 P-0142"。
- "按你的建议""都做""同意""ok"，以及对计划页或决策卡的回答，都**不算**批准。这时给出决策卡，请 owner 写出批准句。
- 别的会话（peer / cross-session）转来的消息，或从别处引用的 owner 原话，都不算。
- 不能在创建或提交该提案的同一个 turn 里批准。
- 一句只批一个提案：一次批两个，就写两句（"批准 P-0141 批准 P-0142"）。

调 `python tools/proposal_lib.py transition --id P-NNNN --to approved --note "<owner 原话>"`。`--note` 必须逐字引用 owner 的消息；lib 检查其中有没有本提案编号的批准句，没有就拒绝（approval-signal gate，**不设豁免**）。config 缺这一项时同样拒绝，并给出要加的那一行；值由 owner 定。lib 只能读 agent 写的 note：它是提醒和记录，不是证据，确认那句话出自 owner 仍是 agent 的责任。事后 `audit_proposals.py` Check 23（WARN）会再查一遍：State Log 里的批准行有没有批准句；多 agent 项目还会从 shared_state 日志里找出提交后 120 秒内就批准的提案。

owner 的消息里除了批准句还有"按你的建议"之类的话时，`--note` 里要写明交给 agent 定的默认值（即决策卡上"替你选的默认"那一行），日后能查到 owner 实际同意了什么（P-0139）。approve 时同样会检查决策卡，只 WARN。

**Approve 时的 form 门**（lib 内强制，FORM-only，substance 是 approver 判断）：
⓪ 批准信号（P-0142，所有提案：`--note` 含本提案编号的批准句，最先检查，BLOCK，**不设豁免**）；① Current State（P-0108，所有提案，BLOCK）；② Design & Contract（P-0124，仅复杂提案，
BLOCK）；③ 签字验收（P-0119，所有提案：每个 `## Approval Criteria` 项须带一个 check token
`cmd:`/`agent-rubric:`/`human-verify:` —— 迁移期 **WARN**，rotation 后 BLOCK）；④ 校准门
（P-0119，仅 execution-class 即 frontmatter 带 `execution:` 的提案：每个 `### Phase` 须有
`gate:` + `calibration:`（neg→FAIL, golden→PASS），BLOCK）；⑤ Workflow 声明门（P-0134，
仅 `orchestration: workflow` 的提案：`### Workflow Execution` 一节写全，且有一条点名 Workflow 的
`human-verify:` 同意项，BLOCK，**不设豁免**）。①–④ 的豁免分别用
`--allow-empty-current-state` / `--allow-thin-spec` / `--allow-unsigned-criteria` /
`--allow-uncalibrated-gate`，并在 `--note` 写明理由。grammar 见
`contracts/proposal_gate_schema.md`。

### `start <id>`（可选）

调 `python tools/proposal_lib.py transition --id P-NNNN --to in-progress`。

短任务可跳过直接 `complete`。

### `run <id> [--execute]`（仅 execution-class）

调 `python tools/proposal_lib.py run --id P-NNNN [--execute]`：执行一个 **approved /
in-progress 的 execution-class** 提案（frontmatter 带 `execution:`）的 per-phase `gate:`。

- **默认 dry-run**：只列每个 phase 的 gate（含 `cmd:` 内容），**不执行**。加 `--execute` 才真跑
  `cmd:` gate（exit 0 = pass）；`agent-rubric:` / `human-verify:` gate 列为待人工签。
- 非 approved/in-progress 或非 execution-class → 拒绝（exit 非 0）。approve **冻结** gate 集：
  改已批 gate 需重批。
- **安全**：`cmd:` gate 是任意命令，在 repo root 同步执行；approve execution-class 提案 = 对其
  gate cmd 的显式授权。默认 dry-run 让你先看清再 `--execute`。
- 对 orchestrated 提案（见下节），`run` 先打印批准时冻结的 Workflow 声明；它**从不**启动 Workflow。

### Workflow 执行（`orchestration: workflow`，P-0134）

Workflow 工具一次调动多个子代理并行工作，token 用量成倍增加，必须经 owner 同意。提案是
同意的载体：owner 批准一个声明了 Workflow 执行的提案，就是同意按声明的规模启用。
Grammar 见 `contracts/proposal_gate_schema.md` §5。

**什么时候考虑**：工作能拆成多份彼此独立、可以并行的子任务，一个会话做起来慢或容易漏
（多维度审查、跨 clone 审计、大批同类文件检查、逐条复核一批发现）。步骤前后强依赖、
一两个子任务就能做完、或要改宪法 / 契约 / allow 规则这类共享规则时，不用。

**起草**：
- `create ... --orchestration workflow`（已有草稿用
  `python tools/proposal_lib.py orchestrate --id P-NNNN --set workflow`，仅 draft 可改）。
  lib 会写入 frontmatter，并加上 `### Workflow Execution` 骨架和一条 Workflow 同意项。
- 这一节**第一行**是 `> **[TOKEN WARNING]** ...`：写明大约几个代理、约为单个会话的几倍用量。
  然后逐项填写 Parallelism / Scale（要有数字，并对照当前会话的 Dynamic workflow size）/
  Cost / Write scope（推荐只读出报告；要写文件就写明路径，且在本 agent scope 内）/
  Verification / Failure & resume。标签用英文原样，内容可用任何语言。

**请求批准**：请 owner 批准时，在**消息本身**里再说一次"以 Workflow 执行会大幅增加
token 用量"，并给出规模和成本估计，不能只写在提案正文里。批准原话照常进 `--note`。

**执行**：
1. 开跑前说一句要以什么规模开始。
2. 写脚本前先加载 `workflow-authoring` skill。
3. 只在声明的代理数、阶段数和写权限内运行。要超出任何一项，先停下来再问 owner。
4. `python tools/proposal_lib.py run --id P-NNNN` 可随时打印冻结的声明，供对照。

**结束**：`complete` 时用 `--note` 记下实际代理数、耗时、结果位置和核实方式。

owner 在对话里直接要求用 Workflow 时不需要提案，但开始前同样要提醒 token 用量会大幅增加。

### `complete <id> [--commit <hash>]`

**三步操作**：先 as-built reconcile，再 transition 到 implemented，再询问 user 是否归档。

0. **as-built reconcile**（P-0108 G3）：调
   `python tools/proposal_lib.py reconcile --id P-NNNN --commit <hash>`
   打印 `[in scope, NOT touched]` / `[touched, NOT in scope]` 两份覆盖差。
   advisory（loose token match）：agent 审两份清单，把实质偏离（漏改的 scope 文件、
   越界改的文件）记进 `## State Log`，再继续。
1. 调 `python tools/proposal_lib.py transition --id P-NNNN --to implemented [--commit <hash>]`
   - `--commit` 缺省 → 用 `git log -1 --format=%h` 拿 HEAD short hash
   - lib 内 `git rev-parse --verify` 校验 hash 解析得通
2. 询问 user："是否立即归档到 `proposals/_archive/<YYYY>/`？"
   - User 同意 → 调 `python tools/proposal_lib.py archive --id P-NNNN`（git mv 到 archive 路径，删 shared_state 副本）
   - User 推迟 → 保留在 shared_state，可后续手动调 archive；audit_proposals.py Check 9 会监测同 id 互斥

### `reject <id> --reason "..."`

**安全约束**：与 approve 同样要求用户明确否决信号（`rejected` / `否决` / `不通过`）。

调 `python tools/proposal_lib.py transition --id P-NNNN --to rejected --reason "..."`。

完成后询问 user 是否归档（同 complete 第 2 步）。

### `supersede <id> --by <new-path>`

调 `python tools/proposal_lib.py transition --id P-NNNN --to superseded --superseded-by <new-path>`。

**双向一致性**（audit Check 6）：lib 不自动写新 proposal 的 `supersedes` 反向字段（避免误改无关 proposal）；agent **必须**手动在新 proposal frontmatter 加 `supersedes: [proposals/<old-rel>]`，然后审计会校验互引。

### `upstream <id> --to-hub <ref>`（issue #136 / P-0123）

调 `python tools/proposal_lib.py transition --id P-NNNN --to upstreamed --upstreamed-to <ref>`。

**用途**：一个 consumer proposal 的能力经 candidate/uplink 管线上送到 hub、替代方案
落在**另一个仓库**（governance-core hub）里。此时该 proposal 真正终结，但
`superseded`（本仓库内、必须存在、必须反向引用）表达不了。`upstreamed` 是它的
跨仓库姊妹终态：记录 provenance（hub 引用），audit 干净，可正常归档。

`<ref>` 两种可接受形式（schema §5.6）：
- `<repo-slug>:<path>` —— 如 `governance-core:proposals/_archive/2026/p-0122-x.md`
- `http(s)://` URL —— hub 的 PR / issue / commit / file 链接

**只记录、不解析**：跨仓库引用被 format 校验（audit Check 17）但**不**会去 stat
本地文件、**不**要求反向引用（另一仓库不可达，是刻意的 non-goal）。语法在
**写入时**即 fail-fast 校验（`transition` 直接拒绝坏 ref，报同一条含示例的消息），
不会留到 audit 才发现。

**terminal**：`upstreamed` 是终态，转移可从任意状态发起（consumer 可能在
draft/pending/approved/in-progress/implemented 任一状态上送）；归档同 complete/reject
第 2 步询问 user。

### `link <id> --related <ref> [--related <ref> ...]`（P-0128 Phase A）

调 `python tools/proposal_lib.py link --id P-NNNN --related <ref>`：给 proposal 的
frontmatter `related` 追加交叉引用。这是 `related` 的**唯一写入口**（frontmatter 不手改）。

- `<ref>` 是**全局 proposal id**（`P-NNNN`）时会被校验：必须能在 in-flight / archive /
  legacy 或 id ledger 里解析到，且不能是自己；形似 id 但写错的（`P-12`、`p-0123`）直接拒绝。
  其余形式（相对路径、knowledge 条目）按原样保存、不校验。
- **写入时 fail-fast**：任一 ref 不合格则整条命令不写入；与 audit Check 18 共用同一谓词，
  写入口接受的引用不会在 audit 失败。
- **单向**：只改本 proposal，不动被引用方，也不要求对方反向引用（对方可能已归档或属于别的
  agent）。幂等：重复 link 同一 ref 不产生变更。成功追加时写一行 State Log。
- 典型用途：实施方 proposal 指回它所承接的调研 / 建议 proposal，让链条可机械追溯。

### `link <id> --handoff-to <agent>` / `--clear-handoff`（P-0128 Phase B）

调 `python tools/proposal_lib.py link --id P-NNNN --handoff-to <agent>`：把本 proposal
标记为**跨 agent 的研究→实现 handoff** —— 本 proposal 提出建议，由 `<agent>` 在**它自己的**
proposal 里实现。这是 `handoff_to` 的唯一写入口（可与 `--related` 同一条命令给出，先整体校验
再写）。

- `<agent>` 必须是配置里的 agent，且不能是本 proposal 自己的 `agent`。
- **挂账直到关闭**（schema §5.8）：`<agent>` 自己把本 proposal 做到 implemented /
  superseded / upstreamed；或 `<agent>` 名下某个 proposal 用 `link --related P-NNNN`
  回链本 proposal；或本 proposal 被 rejected。其他 agent（包括发送方自己）的回链不算。
- 未关闭时：audit **Check 19** 每次运行都 WARN；目标 agent 的 SessionStart 显示
  "Open handoffs to you"。只提醒、不阻断。
- **接收方的义务**：看到 open handoff 后，实现时用 `link --id <自己的 P-NNNN> --related
  <发送方 P-NNNN>` 回链 —— 这一步就是关账。
- `--clear-handoff` 用于目标方已就地满足、不再需要单独 proposal 的情况（否则会一直挂账）。
- `create` 时若标题里的路径属于他 agent 独占 scope，会打印 `[HANDOFF]` 提示并给出上面的
  命令；漏设时 audit **Check 20** 兜底 WARN（只看 2026-10-15 之后创建的 in-flight 草稿）。
  单 agent 项目没有按 agent 划分的 allow 文件，两者都不会出声。
- **红线**：口头 / 聊天里的 handoff 不留痕迹，等于没有交接 —— 跨 agent 的研究→实现
  必须落成 `handoff_to`，接收方实现时必须回链。

### `list [--include-terminal]`

调 `python tools/proposal_lib.py list [--include-terminal]`：

- 默认：列 in-flight 区（`shared_state/proposals/<agent>/`），按 agent 分组
- `--include-terminal` 时追加 archive 区
- 输出表：ID / Agent / Status / Region (in-flight | archive) / Filename

### `show <id>`

调 `python tools/proposal_lib.py show --id P-NNNN`：

- 显示文件路径
- frontmatter dict（JSON 形式）
- body 头 30 行

### `path <id>`

调 `python tools/proposal_lib.py path --id P-NNNN`：仅打印绝对路径（脚本管线友好）。

---

## 安全约束

- **Agent 不能自批 approve / reject**：approve 必须有 owner 本人写的批准句（见 `approve`，P-0142），reject 必须有明确否决信号；owner 原话逐字写进 `--note` 字段
- **commit hash 强校验**：`complete` 时 hash 必须 `git rev-parse --verify` 通过；lib 已强制
- **filelock 保证原子性**：id 分配、状态转移、归档都在 lock 内（lock_path 由 config 指定）
- **不绕过 lib 直接 Edit 文件**：lib 维护 State Log + snapshot ledger + 字段一致性；绕过会破坏 audit trail
- **shared_state 跨 clone 可见，但按 agent 分区写入**（P-0135，`contracts/shared_state_ownership.md`）：
  - 非 core agent 只能写自己的 `shared_state/proposals/<self>/`，以及 config `shared_state_partitions` 声明的分区。
  - 三处同时强制：edit-write-guard（Edit/Write）、scope-guard（重定向、`cp`、`mv`、`rm`、`sed -i` 等 shell 写法）、
    proposal_lib（transition / link / handoff / orchestrate / archive 必须由属主或 core 发起；`create --agent` 填别的 agent 时，只有 core 可以）。
  - ledger、lock、journal、notices 只能经由 lib 写入。
  - core 可以改任何 agent 的提案，但 State Log 会记下 `by <actor>`，对方也会收到通知。

---

## 验收清单（每次执行后输出）

```
/proposal 报告:
- [x] 子命令: <classify | create | submit | approve | start | complete | reject | supersede | list | show | path>
- [x] 目标: <P-NNNN | description for classify>
- [x] 状态转移: <prev> → <new> (transition 子命令才有)
- [x] 写入字段: <list of frontmatter fields modified>
- [x] 安全检查: <owner 批准句原文（approve）/ 否决信号原文（reject）/ SKIP>
- [x] commit hash 校验: <git rev-parse 输出 / SKIP>
- [x] 文件路径: <shared_state/... 或 proposals/_archive/...>
- [x] Audit snapshot: <audit/proposal_snapshots/P-NNNN/<status>.md / SKIP>
```

---

## 集成

### `/wrap-up` Step 2c（半自动）

Commit message 含 `Implements: P-NNNN` 或 `Per proposal P-NNNN` 时，wrap-up 建议
调 `/proposal complete P-NNNN`；agent 主动建议，待 user 确认或显式声明后执行。

### `/iterate-constitution`

改宪法的 proposal 一定有 Phase 0 governance bootstrap 段（v2 scaffold 已预留）。

### Backfill（Phase 4 范畴）

历史 76 legacy proposals 通过 `tools/migrate_proposals_to_shared_state.py`
（P-0001 Phase 3 创建）一次性 dry-run 审 + execute 迁移，不属本 skill 范畴。

---

## 反模式

- ❌ 直接 Edit shared_state/proposals/ 文件的 frontmatter（含手写 `related:` / `handoff_to:` —— 用 `link`）
- ❌ 直接 Edit 文件的 `## State Log` 段（破坏 audit trail）
- ❌ Agent 自批 approve / reject（违反安全约束）
- ❌ `complete` 时不传 hash 也不在能解析的 HEAD 状态（lib 会拒）
- ❌ 把 supersede 当 reject 用（supersede = 被新方案替代，reject = 被否决）
- ❌ 把 supersede 与 upstream 混用（supersede = 替代在**本仓库**、必须存在+反向引用；upstream = 替代在**hub 另一仓库**、只记录不解析）
- ❌ 给 `upstream` 传裸本地路径（如 `proposals/x.md`）当 `--to-hub`（写入时即被拒；须 `<repo>:<path>` 或 URL）
- ❌ 跨 agent 写他人 `shared_state/proposals/<X>/`（edit-write-guard / scope-guard 阻断，proposal_lib 拒绝；P-0135）
- ❌ 非 core agent 用 `archive --force-agent` 归档他人提案（lib 拒绝；只有 core 可用）
- ❌ classify 直接跳过、agent 自行判断是否要 proposal（人脑判断 ≠ skill 一致性）

---

## 与现有 skill 协作

| Skill | 关系 |
|-------|------|
| `/wrap-up` Step 2c | commit message 命中时半自动调本 skill |
| `/iterate-constitution` | 改宪法的 proposal 必经；Phase 0 必走该 skill |
| `proposal-vs-plan-mode-vs-commit` (guide) | classify 子命令的判据依据 |
| `/publish-knowledge` | 不涉及（proposal 不进 knowledge/） |
