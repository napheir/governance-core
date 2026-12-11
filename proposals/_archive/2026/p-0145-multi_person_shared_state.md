---
id: P-0145
agent: core
status: implemented
created: 2026-12-08
approved_at: 2026-12-08
started_at: 2026-12-08
implemented_in: 25f7aa4
implemented_at: 2026-12-11
owner: core
---

# Proposal P-0145: Several people on several machines: person roles and a shared_state store every machine can reach (#151)

## Decision Card

- 改什么：gc 只做两件事。一是认人：授权码里写进持有人名字；项目配置写明每个人负责哪些 agent、能不能批跨组和改规则的提案；批准时按这张表核对，记录里带上人名。二是同步接口：在建提案、改状态、开会话等几个固定时刻，调用项目自己的同步模块。deva-vani 的服务器由他们自己接进来。
- 成本：约 2 次发布。服务器、网络和运维都由 deva-vani 自己负责。
- 风险：认的是"这台机器装的是谁的码"，不是键盘前坐的是谁；同一组内的越权写入，仍是事后报警。
- 怎么撤：配置里不写人员表、不写同步模块，行为就和现在一样。
- 你怎么发现：码里没写名字，或名字不在表里，doctor 会报，批准会被拒；同步失败时，建提案和改状态会直接报错。
- 替你选的默认：不配同步模块就用本机文件夹；跨组的提案、改契约和规则的提案，只有有治理权的人能批；撤掉 Check 12。

## Trigger

- **Hub issue #151 (2026-12-08)** comes from a multi-agent consumer: one core clone plus three business clones, gc 0.56.2.
  - It now has two people on two machines, one macOS and one Windows.
  - shared_state is one physical folder, so only one machine can write it. The other person cannot create, approve or advance proposals for the agents they run.
  - The issue asks five questions:
    1. a supported remote backend;
    2. an extension point;
    3. person identity in approvals and audits;
    4. id allocation;
    5. an interim relay through core.
- **Owner decisions (2026-12-08):**
  1. Keep it simple and identify a person by their authorization code. Each person already holds their own code.
  2. Split the work. gc ships what only gc can change: identity and roles in the gc-managed approval gate, records and audits, plus a supported sync extension point. deva-vani builds its own backend on its own server, in its own proposal.
- **Why proposal governance applies:**
  - the change touches contracts, a shipped constitution clause, the approval gate, hooks and audits;
  - it spans several phases;
  - it is security-relevant.

## Current State (read, not assumed)

**One person, one OS user, one folder.**
- The actors are defined in `governance_core/contracts/shared_state_ownership.md:20`: "All agents are Claude Code sessions running as one OS user".
- `:26` puts "a server-side store" out of scope.
- No contract, config key or record has a notion of a person.

**The shipped clause forbids syncing.**
- `governance_core/clauses/art_04b_shared_runtime_state.md`, rule 2: "单一物理副本：不允许跨 clone 复制或同步（git 不是传输层）".
- Rule 3: writes take `filelock` plus `os.replace()`.

**Identity is the clone, not the person.**
- `governance_core/tools/proposal_lib.py:130-149` (`detect_agent`) matches the clone directory against `agents[].clone_dir`.
- `:161-175` (`_require_owner_or_core`) allows the owner agent or core. Nothing records which human was behind either.

**Approval is a quoted sentence.**
- `proposal_lib.py:1075-1078`: "The lib reads only the agent-written note: a reminder plus a record, not proof".
- `:1592-1601`: approve requires the configured signal in `--note`.
- Nothing ties an approval to a person or limits a person to some agents.

**Each person already holds their own code, with no name in it.**
- The schema-2 payload is `consumer_id`, `issued`, `expiry`, `revocation_feed_url`, `max_offline_days` (`governance_core/contracts/authorization_schema.md` §1.1).
- Every code has its own fingerprint and can be revoked alone (§1.2, §3).
- `governance_core/auth/codec.py:168-186` (`verify_auth_code`) checks the signature and the required keys only. An extra payload field verifies on every released client.
- `maintainer/issue_auth_code.py:96-97` records each issuance in the committed, public consumer registry.

**Agents edit shared_state files directly.**
- The proposal skill has the agent fill the body with Edit (`governance_core/commands/proposal.md:120`). The local folder must stay the working copy whatever the backend.

**Id allocation is a local lock plus a local scan.**
- `proposal_lib.py:1509-1533`: `create` holds `filelock` on `<shared_state_root>/proposals/_id_ledger.json.lock` (`governance_core/config.py:178-182`) while it reads the ledger, writes the file and bumps `next_id`.
- `:559-569` takes the max of the ledger's `next_id` and a local filename scan plus one.

**Other local-folder readers and writers.**
- `governance_core/ownership.py:149`: the journal append.
- `ownership.py:242-306`: notices.
- `governance_core/hooks/session-context.py:527-529`: the proposal list.
- `governance_core/tools/audit_proposals.py:381-432`: Checks 9 and 10.

**Check 12 cannot work in this model.**
- `audit_proposals.py:533-572` compares the archive commit author's email prefix with the agent name.
- It stays quiet only for a hardcoded set of handles. The second person triggers its WARN on every archive.

## Scope

1. **The holder in the authorization code.**
   - `maintainer/issue_auth_code.py --holder <label>`.
   - The codec reads the optional `holder`.
   - `contracts/authorization_schema.md` 1.1.0.
2. **People and roles.**
   - Config `people`, `governance_core/people.py`.
   - The approve gate checks the approver's role.
   - State Log lines and journal lines carry the person.
   - A doctor line.
   - Check 12 is retired; the new Check 24 covers approvals.
3. **Sync points.**
   - Config `shared_state_sync` names a module in the consumer's repository.
   - gc calls it at fixed points: every lib mutation, Edit/Write journaling and SessionStart.
   - There is a public entry for consumer libs.
   - The local folder stays the working copy, and gc ships no remote backend.
4. **Governance texts.**
   - `contracts/shared_state_ownership.md` 1.5.0 (people, person on journal lines).
   - New `contracts/shared_state_sync.md`.
   - `contracts/proposal_gate_schema.md` section 4 (approver role).
   - `contracts/execution_files.md` (the sync module is an execution file).
   - `clauses/art_04b_shared_runtime_state.md`, rule 2.
5. **Field test and documentation.**
   - deva-vani runs it on both machines with its own backend.
   - A core-manual section.

## Design & Contract

### Interfaces, I/O & Realization

- **Code holder.**
  - The payload gains an optional `holder` string, matching `^[a-z0-9][a-z0-9-]{0,31}$`.
  - `issue_auth_code.py --holder <label>` signs it in, and the registry entry records the label next to the fingerprint.
  - Realized by: the maintainer CLI (the owner runs it) and `codec.verify_auth_code` (returns the payload, `holder` included).
- **`governance_core/people.py`** (new).
  - `load_people(cfg) -> list[dict] | None`: `None` when config has no `people` key, i.e. a single-person project. Every person check is then a no-op, like the `agents` length-1 topology gate.
  - `resolve_person(project_root) -> str`:
    - reads `.governance/auth_code`, verifies it with the bundled key, and returns `holder`;
    - raises when `holder` is missing or not in `people`, with a hint to re-issue with `--holder`;
    - never prints the code.
  - `may_approve(people, person, fm, body) -> tuple[bool, str]`. A governance person may approve any proposal. Anyone else only when all of these hold:
    - the proposal's `agent` is one of theirs;
    - its `## Scope` file tokens (`_extract_scope_file_tokens`, shared with the P-0124 gate) touch none of `contracts/`, `agent_rules/`, `constitution/`;
    - its `handoff_to` is empty or one of their agents.
  - Realized by: the `proposal_lib` approve gate, audit Check 24, doctor.
- **`proposal_lib`.**
  - Approve runs `may_approve` right after the signal check, and refuses with the reason.
  - With `people` set, State Log lines end ` by <agent> (<person>)`.
- **`ownership.record_write`.** With `people` set, journal lines carry `person`.
- **`governance_core/shared_sync.py`** (new).
  - `load_sync(project_root) -> Sync`. Config `shared_state_sync` absent means `LocalSync`, where every call is a no-op.
  - Config form: `{"module": "<repo-relative .py>", "class": "<name>", "options": {...}}`.
  - The `Sync` protocol:
    - `pull() -> None`: bring the local copy up to date;
    - `lock(op, actor) -> ContextManager`: an exclusive section across machines;
    - `push(paths, actor) -> None`: publish changed or deleted paths, raising when rejected.
    - `actor` is `{"agent", "person"}`.
  - gc's call points:
    - (a) every `proposal_lib` mutation and `notices.py ack`: `with sync.lock(op, actor): sync.pull(); <today's local-locked read-modify-write>; sync.push(changed, actor)`. A failed push restores the changed files' previous bytes and exits non-zero.
    - (b) the own-write journal hooks: `sync.push(paths, actor)`, fail-open. Unpushed changes are the backend's to retry.
    - (c) one `sync.pull()` at the start of SessionStart, before the proposal list and the foreign-change scan. It is fail-open and prints a stale-copy line.
    - (d) the public `shared_sync.transaction(project_root, op, paths)` for consumer libs.
  - Realized by: gc's libs and hooks call it. The consumer's module implements it; deva-vani's is a client for its server.
- **Audit Check 24** (replaces Check 12). WARN-only, like Check 23. With `people` set, every `pending -> approved` State Log line after the cutover carries a person, and `may_approve` allows that person for that proposal.

### Field Dictionary

| field | type | meaning | producer | consumer | constraints / allowed values |
|-------|------|---------|----------|----------|------------------------------|
| code `holder` | str | the person a code was issued to | owner via `issue_auth_code.py` | `resolve_person` | optional; `^[a-z0-9][a-z0-9-]{0,31}$`; not a handle or real name; `contracts/authorization_schema.md` §1.1 |
| `people[].name` | str | a holder label used in this project | owner, config | `may_approve`, Check 24 | unique; equals a code `holder`; `contracts/shared_state_ownership.md` §3 |
| `people[].agents` | list[str] | agents this person owns | owner, config | `may_approve` | each in `agents[].name`; each agent owned by exactly one person; same contract §3 |
| `people[].governance` | bool | may approve any proposal | owner, config | `may_approve` | at least one person true; same contract §3 |
| `shared_state_sync` | object | the project's sync module | owner, config | `load_sync` | optional; `module` repo-relative `.py`, `class`, `options`; `contracts/shared_state_sync.md` |
| `actor` | dict | `{"agent", "person"}` passed to the sync module | gc libs and hooks | consumer sync module | `person` absent in single-person projects; `contracts/shared_state_sync.md` |
| journal `person` | str | person behind a write | `ownership.record_write` | foreign-change scan, audits | optional; `contracts/shared_state_ownership.md` §4 |
| State Log actor | str | ` by <agent> (<person>)` | `proposal_lib` | humans, Check 24 | `(<person>)` only with `people`; `contracts/proposal_frontmatter_schema.md` State Log |

### Flow

```
lib mutation (create / transition / link / archive / ack)
  -> resolve agent (clone) + person (code holder)
  -> sync.lock -> sync.pull -> local filelock -> re-read, validate
     (owner-or-core, approve: signal + may_approve)
  -> write files + journal line (person) -> sync.push(changed)
       push rejected -> restore previous bytes, exit non-zero
Edit/Write of a partition file -> journal hook -> sync.push (fail-open)
SessionStart -> sync.pull (fail-open, stale line) -> proposal list
  -> foreign-change scan -> notices
audit -> Check 24: each approval's person may approve it
```

## Non-Goals

- **gc ships no remote backend: no service, no git store.** deva-vani builds its backend on its own server, in its own proposal, against `contracts/shared_state_sync.md`. Revisit trigger: a second consumer needs a remote store. Their backend then comes in through the candidate pipeline.
- **No storage abstraction replacing file access.** Agents edit proposal bodies with Edit, so the local folder stays the working copy and gc adds sync points around it.
- **No SSH signing keys or signed commits.** This was the previous draft. The owner chose the simpler code holder.
- **No proof that the human, rather than their own agent, acted.** A code identifies whose installation it is.
- **No server-side prevention inside gc.** A backend may refuse a push by person and path; that is deva-vani's choice. gc keeps lib checks plus detection.
- **No shared-folder mode** (network share, cloud sync). Locks are unreliable across machines.
- **No several people on one machine.** A clone holds one code.

## Open Questions

1. **Holder labels.** Default: the owner picks them at issuance, e.g. `dv-1` for the owner and `dv-2` for the second person. The public hub registry then shows only those labels.
2. **A project with `people` whose code has no holder.** Default:
   - approvals are refused and doctor WARNs;
   - other operations proceed, with the person recorded as `unknown`.
3. **A failed push from an Edit/Write hook.** Default: the change stays local and the backend retries.
4. **The hub constitution.** Resolved: no change. The hub has no `people` and no sync module, so 第四条之一 still describes it.

## Alternatives & Rationale

- **Signing keys plus a gc git store** (this proposal's first draft). Rejected by the owner on 2026-12-08 as too complex:
  - SSH signing setup on two operating systems;
  - public keys in config;
  - a sync layer gc would own.
- **A storage abstraction replacing every file access** in 10 modules. Rejected: Edit/Write needs real local files, and the refactor touches every reader.
- **Chosen: code holder plus sync points.**
  - It reuses what each person already holds, a separately revocable code that only the owner can issue.
  - A backend can verify the same code with the bundled public key, so a server and gc agree on who a request came from.
  - gc's change stays small and backend-agnostic.

## Guardrails

- **edit-write-guard and scope-guard.** Unchanged: the local folder and its partitions stay as they are.
- **The sync module is consumer code that gc's libs and hooks import.** It becomes an execution file (`contracts/execution_files.md` §1), so a business clone cannot change it.
- **sensitive-data-guard.**
  - `resolve_person` reads `.governance/auth_code` but never logs it.
  - The holder label is not secret.
  - Backends keep their own credentials.
- **session-boundary-guard.** No new paths.
- **Public hub.** Only neutral holder labels reach the committed registry. People lists live in consumer configs.

## Phases

### Phase 0: Governance texts

- Deliverables:
  - `authorization_schema.md` 1.1.0;
  - `shared_state_ownership.md` 1.5.0;
  - new `shared_state_sync.md`;
  - `proposal_gate_schema.md` section 4;
  - `execution_files.md`;
  - art_04b rule 2: "no copying between clones; across machines only through the configured sync module".
- Validation: `audit_knowledge`; grep each planned version number first.
- Exit criteria: owner approves the texts. deva-vani may start its backend against the sync contract from here.

### Phase 1: People and roles

- Deliverables:
  - `--holder` in the code and the codec;
  - `people.py`;
  - the approve role check;
  - the State Log suffix and journal `person`;
  - the doctor line;
  - Check 12 retired, Check 24 added;
  - tests.
- Validation:
  - calibration against HEAD: an approve by a person without the role passes at HEAD and is refused after;
  - a code with `holder` verifies under the 0.57.0 codec.
- Exit criteria: release. Projects without `people` show no change.

### Phase 2: Sync points

- Deliverables:
  - `shared_sync.py` with `LocalSync`;
  - the call points (a) to (d);
  - restore on a failed push;
  - the consumer-facing guide;
  - tests with a fake backend: a second folder plus a lock, simulating two machines.
- Validation:
  - the full suite unchanged without `shared_state_sync`;
  - the fake backend sees every mutation;
  - two simulated machines get distinct ids;
  - a rejected push leaves no local change.
- Exit criteria: release.

### Phase 3: Field test and documentation

- Deliverables:
  - the owner re-issues deva-vani's two codes with holders;
  - deva-vani runs its backend on both machines;
  - core-manual section "Several people, several machines";
  - the interim guidance retired.
- Validation: deva-vani's report.
- Exit criteria: both people create, approve and archive their own agents' proposals from their own machines; audit 0 errors.

## Approval Criteria

- [ ] Every Field Dictionary entry names its governing `contracts/` file (or is N/A) — human-verify: each field row cites a contracts/ file
- [ ] Every user-facing capability / mutation has a named realizer — human-verify: nothing implied-but-unbuilt
- [ ] All Open Questions are resolved or explicitly deferred — human-verify: none left undecided
- [ ] An approve is refused for a person without the role, for a code without a holder, and for a non-governance person on a contracts/ proposal — cmd: python -m pytest tools/test_person_roles.py -q
- [ ] A code carrying `holder` verifies under the released codec — cmd: python -m pytest tools/test_auth_codec.py -q
- [ ] Without `people` and `shared_state_sync` nothing changes — cmd: python -m pytest tools -q
- [ ] A fake backend sees pull, lock and push at every mutation; ids stay distinct across two simulated machines; a rejected push leaves no local change — cmd: python -m pytest tools/test_shared_state_sync.py -q
- [ ] Two people on two machines close their own proposals end to end — human-verify: deva-vani's field report shows create, approve and archive from both machines with audit 0 errors
- [ ] After implementation the Non-Goals still hold (no gc-shipped backend, no signing keys) — agent-rubric: reread Non-Goals against the as-built diff

## Validation Plan

- **Every phase.** New tests plus the full suite. Each new check is calibrated against HEAD: the negative case passes at HEAD and fails after.
- **Phase 1.** Verify a holder-bearing code with the 0.57.0 codec, executed from `git show`.
- **Phase 3.** The two-machine run in deva-vani, reported on #151.

## Rollback / Recovery

- **Phase 1:** remove `people` from config to return to single-person behaviour. Old codes keep working.
- **Phase 2:** remove `shared_state_sync` to return to the local folder. The working copy is a normal shared_state folder.
- Each release can be reverted on its own.

## Risks

- **A slow or unreachable backend inside hooks.**
  - Mitigation: hooks push fail-open, and SessionStart pulls fail-open with a stale line.
  - Lib mutations fail closed with a clear message.
- **The interface does not fit deva-vani's server.** Mitigation: Phase 0 sends the contract to deva-vani before any code is written.
- **Re-issuing codes.** The second person needs a new code. Mitigation: old codes keep working until replaced, and the replacement is a normal re-issue plus a per-code revocation.

## As-built (2026-12-09)

Phases 0 to 2 are done. Phases 1 and 2 ship together in 0.58.0, in one code commit, because they touch the same functions (the State Log actor and the journal writer).

**Phase 0 (contracts).**
- `authorization_schema.md` 1.1.0: optional `holder`.
- `shared_state_ownership.md` 1.5.0: §3.1 People, and one journal per person.
- New `shared_state_sync.md` 1.0.0.
- `proposal_gate_schema.md` 1.4.0: §4 approver role.
- art_04b rule 2: one copy per machine; across machines only through the configured backend.

**Phase 1 (people).**
- `governance_core/people.py`; codec `holder`; `issue_auth_code.py --holder`.
- The approve gate runs `_require_approver` right after the signal check.
- State Log actor ` by <agent> (<person>)`; journal `person`.
- doctor `collaboration_findings`.
- Check 12 retired; Check 24 added.

**Phase 2 (sync).**
- `governance_core/shared_sync.py`: `transaction`, `note_write`, `hook_push`, `session_pull`, `LocalSync`.
- `proposal_lib` mutations wrapped by `@_synced`; `notices.py ack`.
- The own-write journal hooks push; `foreign-change-notice` pulls and pushes.

**Tests and calibration.**
- `test_person_roles.py` (38), `test_shared_state_sync.py` (15), and 3 holder tests in `test_auth_codec.py`.
- `artifacts/p0145/calibrate_roles.py`: HEAD approves dv-2 on a core proposal; the work tree refuses it.
- `test_without_sync_the_ids_collide` is the negative case for ids.

**Deviations from the approved text.**
1. **One journal per person** (`_journal-<person>.jsonl`). This was not in the design. Without it, two machines append to the same file, and the hash chain forks on the first sync.
2. **Records read the holder without re-verifying the signature**; only approve and doctor verify.
   - One verification takes about 0.9 s with the bundled pure-Python Ed25519, too slow for every hook.
   - auth-guard already verifies the code on every tool call.
3. **The sync module is not an execution file.** `execution_file_kind` is a pure path function with no config.
   - A changed copy affects only its own clone and cannot change the signed person.
   - `shared_state_sync.md` §1 asks for a core-only path, and the branch audit reports a business change.
4. **The public consumer registry does not record the holder.** The issuance log prints it, and the registry schema is unchanged.
5. **The State Log actor format is in `shared_state_ownership.md` §3**, where the actor rule already lives, not in `proposal_frontmatter_schema.md`.
6. **The sync module path must stay inside the project:** no leading slash, no `..`.

**Release and handover (2026-12-09).**
- 0.58.0 released (target fa5f91b): GitHub Latest; PyPI has the wheel and the sdist.
- New deva-vani codes with holders `dv-1` and `dv-2` were issued into gitignored files under `artifacts/`; handover is private.
- #151 got the next steps (issuecomment-7537708078) and the release note (issuecomment-7537841101).
- Phase 3 waits on deva-vani's field run. The old codes are revoked one by one once the new ones are installed.

**Backend review (2026-12-09).**
- deva-vani reviewed the sync contract and asked six questions. The answers are in #151 (issuecomment-7538784856) and in `shared_state_sync.md` 1.0.1 (0f1bd29, pushed).
- The review found that a failed `lock` surfaced unwrapped. The fix is version 0.58.1, local only: first 0f755b8, now e11d4ef. It was cherry-picked onto the revocation commit so it would not be pushed with it.
- Owner decision (2026-12-09): do not release 0.58.1 now. Release it together with whatever else Phase 3 needs, once all the work is done.

**Old codes revoked (2026-12-09).**
- deva-vani reported all eight clones on the holder codes (Steps 3 to 5 done). The backend is built and tested but not switched on.
- Both old codes are revoked per code (5ed3864, pushed): `dc2c618a…` and `f142af01…`. The live feed was checked: both read as revoked, the two new codes as active, and the consumer is not revoked as a whole.
- #151 (issuecomment-7540446899) tells them step 6 need not wait for 0.58.1.

**Field run (2026-12-10, deva-vani on 0.58.0; reported on #151 by the second person's core).** Phase 3's exit criteria are met.
- Sync is on for both machines. Every session pulls when it starts. deva-vani's own backend runs on the always-on machine and is reachable over the private network only.
- **Own work on own machines.**
  - dv-1 created P-0093 (content), approved it with their own sentence about 7 minutes after submitting, then implemented and archived it. They later approved P-0095 and P-0098 the same way.
  - dv-2 created P-0094 (core); the owner approved it in a later turn; it was implemented and archived on the always-on machine.
- **Concurrent creates.** dv-1's create held the lock from 05:03:47.5 to 05:03:52.4. dv-2's create, started at the same moment, got the lock at 05:03:52.7. Store revs 46 and 47 hold P-0093 and P-0094; no id was given out twice.
- **Role check.** dv-1's approve of P-0094 was refused with `dv-1 may not approve it -- its agent 'core' is not one of dv-1's agents`, exit 1. Nothing was written: 0 local changes before and after, and no store revision after rev 50 touches P-0094.
- **Audit.** 0/98 failures on both machines, with 5 warnings. The Check 23 warning on P-0092 (approved 42 s after submit) was traced to a separate owner message 18 s after the agent's turn ended: a quick genuine reply.
- **doctor.** Both machines print their person and the sync backend. The revocation feed reads "not revoked" for the new codes.
- **Their two notes, answered in `shared_state_sync.md` 1.0.2.**
  - A leftover edit that the next transaction's `pull` publishes was labelled with that transaction's operation. The content was right, only the backend's revision label was wrong. The contract now says such a publish is recorded as the earlier edit's.
  - One `ack` did not release its lock, and the lease freed it. Their backend already logs a failed release and does not raise; the contract now requires that.
- **Backend changes on their side for a lossy link** (30-40% loss, 300-450 ms RTT): 60 s per request, 180 s lock wait, 300 s lease, safe resends, and a `pull` command. core-manual §22 now carries these as general advice.
- **Interim retired.** The interim guidance below applied only until sync was on.
- #151 reply (issuecomment-7617375276, 2026-12-11): phase 3 exit met, the two notes answered in 1.0.2, 0.58.1 to follow once the owner confirms the release.

**Close-out (2026-12-11).**
- 0.58.1 released on the owner's "确认发布" (target 25f7aa4): GitHub Latest; PyPI has the wheel and the sdist; CI run 48763714407 succeeded.
- Reconcile over the whole range (eb79a43..25f7aa4): every Scope file was touched except `contracts/execution_files.md`, which deviation 3 above leaves unchanged on purpose. Outside Scope, only STATE and core-manual §22 changed; §22 is a Phase 3 deliverable.
- Follow-up outside this proposal: #152 (deva-vani, 2026-12-10, not urgent). It reports two gaps: read commands use the copy from the last pull, and a failed hook push is never shown to the agent. It goes to a new proposal if the owner takes it up.

## Interim (until Phase 2 ships) — answer to the issue's question 5 [RETIRED 2026-12-10: sync is on in deva-vani]

- **Supported today:**
  - core may file and advance proposals for agents run on the other machine (`create --agent`, `transition`; contract section 3), and State Log lines read `by core`;
  - each such lib write gives the owning agent an info notice, which is auto-acked after two sessions and is not an alert;
  - audits report no errors; Check 12 may WARN on archives.
- **Approvals:**
  - an approval must be the words of the person at the core session's terminal;
  - an issue comment is a request, not an approval (`contracts/proposal_gate_schema.md` section 4: peer or cross-session relays do not count);
  - in the interim, the person at the writing machine approves for both groups, quoting the issue URL in `--note`.
- **The other machine's copy:** treat it as a read-only snapshot and refresh it whole, journal and notices included. A local write there is overwritten at the next refresh, and the ownership scan then raises an unexplained-change alert.

## State Log

- 2026-12-08: draft created by core agent (P-0145)
- 2026-12-08: draft → pending (submit for review: owner chose code-holder identity and the gc/deva-vani split (2026-12-08)) by core
- 2026-12-08: pending → approved (owner: 批准 P-0145 (2026-12-08, in-session message)) by core
- 2026-12-08: approved → in-progress (Phase 0 start) by core
- 2026-12-11: in-progress → implemented (Phase 3 field run passed (#151); 0.58.1 released on owner's confirm (2026-12-11)) by core
