# governance-core — core agent operations manual

How to develop the `governance-core` package now that the repository is
**self-hosted** (P-0066): governed by its own package, in its own Claude Code
session, in-boundary.

This manual is the operational companion to `constitution/total.md` 第十一条
(package source vs autonomy layer). The constitution states the rules; this
manual states the procedure.

## 1. The two layers — never confuse them

| Layer | Path | Role | git |
|-------|------|------|-----|
| **Package source** | `governance_core/` | The authoritative source of every governance asset. Edit here. | committed |
| **Autonomy layer** | root-level `.claude/{hooks,skills,commands,agents}/`, `tools/`, `contracts/`, `agent_rules/`, `knowledge/`, `.governance/clauses/` | The **self-installed instance** — what `governance-core install` copied out of the package source so this repo can be governed by it. Pure derivative. | gitignored |

The autonomy layer is a **snapshot**, produced by a copy-based installer (no
symlinks). The root-level `tools/proposal_lib.py` you see is a *copy* of
`governance_core/tools/proposal_lib.py`; the root `.claude/hooks/scope-guard.py`
is a copy of `governance_core/hooks/scope-guard.py`; and so on.

## 2. The dogfood loop — change source, then reinstall

To change any governance capability (a hook, a tool, a skill, a clause, a
contract):

1. **Edit the package source** under `governance_core/` — never the root-level
   autonomy-layer copy. Editing the copy is a dead end: the change is
   gitignored, never published, and silently overwritten on the next install.
2. **Reinstall into this repo:**
   ```pwsh
   governance-core upgrade --project-root .
   ```
   `upgrade` re-copies the package source into the autonomy layer while
   preserving `.governance/config.json`.
3. **Test in this repo.** Hooks read from `.claude/hooks/`; tools run from
   `tools/`. Until step 2 runs, this session is still executing the *old*
   snapshot.

> **Why this matters.** "A bug in the package shows up immediately in our own
> development" — the headline benefit of self-hosting — is only true if you
> reinstall after every source change. Skip step 2 and you are testing stale
> hooks/tools. The loop is: **edit `governance_core/` → `governance-core
> upgrade` → test.**

If you changed a hook, the new behavior only takes effect for hook events
fired *after* the reinstall (and, for some events, after the Claude Code
session reloads settings).

### Hub dev environment: the venv (P-0133)

The loop only works if `python` and `governance-core` import **this repo's**
`governance_core/`. Since 2026-11-06 that copy is installed only in the hub's
own venv. The machine-wide Python carries the released wheel, which is what
local consumers use, so they never run unreleased hub edits.

- Setup (once): `python -m venv .venv`, then
  `.venv/Scripts/python -m pip install -e ".[dev]" build`.
- Launch hub sessions with the venv first on `PATH`. From Git Bash, add this
  alias to `~/.bashrc`:
  ```bash
  alias gchub='cd ~/workshop-claude/governance-core && PATH="$PWD/.venv/Scripts:$PATH" claude'
  ```
  Use `gchub --continue` to resume. Do **not** use `source .venv/Scripts/activate`
  from Git Bash on Python 3.11. It puts `C:\...\.venv/Scripts` on `PATH`, and
  the colon in `C:` splits that entry.
- Check which copy you are on with
  `python -P -c "import governance_core; print(governance_core.__file__)"`.
  The `-P` matters: from the repo root a plain `python -c` / `python -m pytest`
  imports the cwd source whatever interpreter runs it. Script-style tests,
  hooks and the CLI then use the other copy, and nothing fails.
- `maintainer/hub_python_check.py` runs at SessionStart, registered in
  `.claude/settings.json`. It warns when the session is not on the repo
  source. It never blocks. It is hub-only: `maintainer/` is not shipped.

## 3. Where changes happen

governance-core changes are made **in this repository's own Claude Code
session** — open Claude Code with the working directory set to this repo.
The session boundary is this repo (`.git` toplevel), so all edits are
in-boundary. Cross-boundary "reach-in" from another project (the pre-P-0066
pain) is no longer used.

## 4. Proposals

This repo runs its own proposal pipeline:

- In-flight proposals live in `shared_state/proposals/core/` (gitignored —
  runtime state, constitution 第四条之一).
- Terminal proposals are archived by `/proposal archive` to
  `proposals/_archive/<YYYY>/` (committed — the durable governance record).
- The `/proposal` skill (`.claude/commands/proposal.md`) wraps the state
  machine; `tools/proposal_lib.py` is the CLI it calls.
- P-0108 plan-mode rigor (v0.35.0): `transition --to approved` now hard-BLOCKs
  when the `## Current State (read, not assumed)` section is absent / placeholder
  / has no `file:line` ref (escape hatch `--allow-empty-current-state`);
  `proposal_lib.py reconcile --id P-NNNN --commit H` lists as-built coverage gaps
  (run at `complete` step-0). Details in the skill — this is just a pointer.
- P-0124 design-contract rigor (v0.38.0): the scaffold gains a proportionate
  `## Design & Contract` section (Interfaces·I/O·Realization / Field Dictionary /
  Flow) + `## Open Questions`; `transition --to approved` hard-BLOCKs a COMPLEX
  proposal (>=2 phases or a `contracts/` scope token) whose three design sub-parts
  are still placeholder (escape hatch `--allow-thin-spec`). Simple proposals are
  unaffected. `create` now auto-emits the `proposal_suggest` ①②③ recall. The gate
  is form-only; audit Check 14 (WARN) shares its predicate. Details in the skill.
- P-0128 Phase A related-by-id (v0.44.0, schema v1.4.0): a `related` element may
  be a global proposal id. `proposal_lib.py link --id P-NNNN --related P-MMMM`
  is the only writer (validates at write time: must resolve in a region or the
  id ledger, not self, not malformed); audit Check 18 FAILs an id that does not
  resolve. Single-directional — the target is never touched and need not
  reference back. Free-form `related` values are unchanged.
- P-0128 Phase B handoff linkage (v0.45.0, schema v1.5.0): `proposal_lib.py
  link --id P-NNNN --handoff-to <agent>` marks a proposal as a cross-agent
  research->implementation handoff (`--clear-handoff` removes it). Audit
  Check 19 WARNs until the target implements it itself, a target-owned
  proposal back-links it via `related`, or it is rejected; the target's
  SessionStart lists "Open handoffs to you". `create` prints a `[HANDOFF]`
  hint, and Check 20 WARNs, when a post-2026-10-15 draft's title names another
  agent's exclusive path. All of it is silent on this single-agent hub (no
  per-agent allow files, no other agent to hand off to); it is exercised by
  `tools/test_handoff_linkage.py` (synthetic agents, incl. the consumer's
  reference suite from #139).
- P-0134 Workflow execution (v0.50.0, schema v1.7.0, gate contract v1.1.0).
  `orchestration: workflow` marks a proposal whose work runs as a Claude Code
  Workflow (several subagents in parallel). The owner's approval of the
  proposal is the opt-in for the declared scale.
  - Writers: `create --orchestration workflow`, or on a draft
    `orchestrate --id P-NNNN --set workflow` / `--clear`. Either adds a
    `### Workflow Execution` skeleton and a Workflow consent criterion.
  - The section's first line is `> **[TOKEN WARNING]** ...`, followed by
    Parallelism / Scale (with a number) / Cost / Write scope / Verification /
    Failure & resume.
  - `transition --to approved` BLOCKs an incomplete declaration, with no
    exemption. Audit Check 22 WARNs with the same predicate. `run` prints the
    frozen declaration and never starts a Workflow.
  - The skill adds the agent duties: restate the token warning, scale and cost
    in the approval request; stay within the declared scale and write scope;
    record the actual figures at `complete`.

## 5. Constitution changes

Edits to `constitution/total.md`, `constitution/agent.core.md`, and
`CLAUDE.md` must go through the `/iterate-constitution` skill
(constitution 第十三条); `edit-write-guard` blocks direct Edit/Write of those
three files. After authoring, `tools/regen_constitution.py` regenerates
`CLAUDE.md` (which is generated — never hand-edit it). Role detection is
config-derived (P-0129): the single agent in `.governance/config.json`
resolves to `core`. The root `.role` file is retired and no longer read.

### Agent identity (P-0129)

One implementation, `governance_core/hooks/_guard_common.py`
(`resolve_agent` / `detect_role`), is shared by every guard, session-context,
merge-audit, `proposal_lib.detect_agent` and `regen_constitution` (tools load
it by path). Rules: a single-agent config resolves to its only agent;
otherwise the clone directory name must equal one `agents[].clone_dir`. The
git branch never decides identity. An unresolvable identity is fail-closed:
edit-write-guard blocks every write and names the reason;
`governance-core doctor` exits 10 with the same reason. Non-core agents may
not Edit/Write their own `.claude/hooks/**` or `.claude/settings*.json`.

### Agent enums come from config (P-0130)

No validator carries a list of agent names. Proposal `agent`
(`proposal_frontmatter_schema` v1.6.0) and knowledge `owner`
(`knowledge_frontmatter_schema` v1.3.0; literal `core` = the core agent) take
their values from `.governance/config.json` `agents[]`:

- `audit_proposals.py` — an in-flight proposal must name a current config
  agent (FAIL); archived / legacy ones only need a well-formed name, and
  Check 21 WARNs when their agent is no longer in config (retired agents keep
  valid history).
- `audit_knowledge.py` / `migrate_knowledge_frontmatter.py` — owners = config
  agent names plus `core`; missing config is FATAL.
- `check_agent_roles.py` — per config agent: a core role `<agent>-*.md`, no
  role file named after another agent (shared roles are fine), frontmatter.
- `audit_hooks.py` — per config clone: every `hooks_manifest.json` hook
  present and registered in `settings.local.json`, no duplicates, identical
  to the core clone's copy, no `hooks` / `enabledPlugins` in `settings.json`
  (a projectRoot-only `settings.json` is expected). `--fix` copies from core.

Keep it that way: a role name in quotes anywhere in `governance_core/` is a
regression — `git grep -nE "[\"'\`](rules|trade|simu)[\"'\`]" -- governance_core`
should find nothing outside tests and the one-shot proposal migration tool.

## 6. Releasing

Version bump in `pyproject.toml` + `governance_core/__init__.py`, commit, then
draft & publish a GitHub Release — `.github/workflows/release.yml` builds and
publishes to PyPI via Trusted Publisher (P-0064). Releasing is an outward-facing
action: do it only with explicit human approval. Ask for it with a decision card
(§17).

## 7. Topology-aware skills (P-0068)

The package ships the **complete** skill set, multi-agent capabilities
included. A consumer's topology — read from `.governance/config.json`'s
`agents` count — changes only which steps *run*, never which capabilities are
*present* (install-and-get-everything). For single-agent governance-core:

- **Multi-agent steps degrade to not-run.** `/publish-knowledge`,
  `/sync-repos`, `/sync-infra`, and `/wrap-up` Steps 2b/5/5b carry a topology
  gate — under single-agent topology they print
  `[N/A — single-agent topology — skipped]` and do nothing. The multi-agent
  capability stays fully shipped for multi-agent consumers.
- **Single-agent-applicable steps run.** Lesson classification, STATE.md
  upkeep, proposals, git — all run normally. Lesson archival reuses the
  `lesson-classification` skill verbatim; a self-hosted package authors a
  Skill guide in the package source `governance_core/skills/`, while learned
  skills stay in `.claude/skills/learned/` (kept committed by a `.gitignore`
  carve-out).
- **Skill extraction runs.** `/extract-skill` and `/wrap-up` Steps 4a–4c use
  the `governance_core.discovery` machinery, packaged by P-0069 — they run
  directly, no agent-core sibling clone, no `PYTHONPATH`.

Running `/wrap-up` in self-hosted governance-core therefore completes with
every step either applied or cleanly skipped — no broken step.

## 8. Hook wiring + skill-learning

`governance-core install` / `upgrade` emit `.claude/settings.local.json`,
registering every shipped hook from `hooks/hooks_manifest.json` (P-0067) —
hook wiring is install-and-get-everything, no hand-authoring. Groups tagged
`"_managed": "governance-core"` are regenerated on every upgrade; a project's
own hook groups are preserved (a pre-P-0067 hand-authored governance group is
auto-detected and migrated). The installer is a subprocess, so it can write
this critical-path file that an interactive agent cannot.

The skill-learning machinery is packaged too: P-0069 extracted it from
agent-core into `governance_core.discovery`, so `/extract-skill` and
`/wrap-up` Steps 4a–4c run the packaged tracker / extractor / registry
directly — no `../agent-core` sibling clone, no `PYTHONPATH`. Learned-skill
state stays in the consuming project's `.claude/skills/learned/`.

Skill usage is a three-layer **funnel** (P-0092, gc #25): a skill reaches the
agent by being **Surfaced** (named in the SessionStart menu), **Triggered**
(its router keyword hits and the body head is injected), or **Loaded** (full
body pulled). `use_count` only counts Loaded, so learned/guide skills designed
to act from the summary or the injected head score 0 even when applied. The
tracker now records all three; read the funnel with:

```pwsh
python -m governance_core.discovery.registry --funnel
```

It classifies each learned/guide skill as a **retire** candidate (surfaced,
never triggered or loaded), a **slim** candidate (triggered, never loaded — the
head suffices), or a star. The counters are diagnostic only — they do not feed
`weighted_scores` or change injection ordering.

## 9. Authorization (P-0065)

Since P-0065, `governance-core install` / `upgrade` are gated on a
maintainer-issued **authorization code** plus a **candidate-uplink consent**.
Both gates run before any autonomy-layer file is materialized — a failed gate
leaves the project with no governance capabilities.

Authorization is also enforced **at runtime**: the `auth-guard.py` PreToolUse
hook (matcher `*`) runs before every tool call, with two gates:

1. **Code verification** — the code stored in `.governance/auth_code` must
   verify against the bundled public key and not be expired. The verdict is
   cached per (repo, code, key, date), so an expired lease is re-checked
   daily, never served stale. Only schema-2 codes verify (0.49.0, P-0132).
2. **Revocation** — neither the code's `consumer_id` nor the code itself
   (its fingerprint) may be on the maintainer's signed revocation feed.
   `auth-guard` polls the feed URL carried in the code at most once per TTL
   (~6h), caching the last verified feed. An unreachable feed falls back to
   the cached copy; once no successful fetch has happened for the code's
   `max_offline_days`, the consumer is frozen.

**Where the code lives (0.49.0, P-0132).** `.governance/auth_code`, one
line, ignored by the managed `.gitignore` block; config.json keeps only
`authorization.{consumer_id, verified_at}`. Until 0.48.x the code sat in the
tracked config.json, which published the hub's own codes in this public
repository. `upgrade` migrates a code still in config.json and keeps that
copy, because in a multi-clone project config.json is tracked and merged into
clones that may still run an older version; after **every** clone runs 0.49.0
or later, run `governance-core upgrade --remove-config-auth-code` in the core
clone and commit config.json. doctor warns while the copy remains. A private
repository may deliberately track the file by adding `!/.governance/auth_code`
after the managed block. install also checks the revocation feed once
(best-effort) and refuses a revoked code. Schema 1 (perpetual, no feed) is
retired. Contract: `governance_core/contracts/authorization_schema.md`.

A project that loses authorization — code tampered, lease expired, key
rotated, or `consumer_id` revoked — is frozen, not silently allowed to keep
running. The freeze affects the agent only; recover by re-running
`governance-core install` from a terminal, except a revocation, which only
the maintainer can lift.

The package ships an Ed25519 public key (`governance_core/auth/pubkey.json`);
the matching private key stays with the maintainer, outside the repo.
Authorization codes are verified **offline**; the revocation feed is the one
governance asset fetched over the network — it is signed, so it cannot be
forged or replayed empty. See `constitution/total.md` and the P-0065 /
P-0071 proposals for the model.

### Issuing codes (maintainer side)

The signing keypair is generated once:

```pwsh
python maintainer/gen_signing_key.py
```

It writes the private key to `~/.governance-core/signing_key.json` (never
committed, never packaged — `maintainer/` is excluded from the pip build) and
the public key to `governance_core/auth/pubkey.json` (committed, shipped).
**Back up the private key offline** — it cannot be recovered and signs every
code.

Issue one code per consumer:

```pwsh
python maintainer/issue_auth_code.py --consumer-id <project-or-org>
```

Codes are issued as **schema-2 leases** (P-0071): each carries an `expiry`
(default: issued + 365 days) plus the revocation-feed coordinates
(`revocation_feed_url`, `max_offline_days`). A lease is renewed by
re-issuing before expiry; `--expiry YYYY-MM-DD` overrides the lease window
(schema 1 was retired in 0.49.0). `--out PATH` writes the code to a file
instead of printing it -- use it from an agent session so the code never
reaches a transcript, and keep the file out of git. The expiry is enforced by
the codec and by the runtime `auth-guard` (whose verdict cache is
date-keyed, so an expired code is never served a stale `valid` verdict).
The printed `GC1.<...>` string is the authorization code. `issue_auth_code`
also prints, on stderr, a **ready-to-paste install block** — `pip install`,
the auth code as a shell variable, and the `governance-core install` /
`doctor` commands. Hand that whole block to the consumer out-of-band: the
variable form (`CODE='...'`) keeps the long code intact through copy-paste
line wrapping, which a bare inline `--auth-code <long-code>` does not.

### Revoking a consumer (maintainer side)

To eject a consumer that has left the organization, add it to the signed
revocation feed:

```pwsh
python maintainer/revoke_consumer.py --consumer-id <id> --reason "left org"
```

This appends the consumer to `revocation.json`, re-signs it as
`revocation.json.sig`, and marks the consumer revoked in
`consumer_registry.json`. **Commit and push both feed files** -- the feed
is published at `revocation.json` on `master` and polled raw by every
consumer's `auth-guard` (P-0071 Phase 3 — at most once per ~6h TTL).
`--list` verifies and prints the current feed; `--init` writes a fresh
empty signed feed (`--force` overwrites an existing one).

**Revoking one code (0.49.0, P-0132).** When a single code leaks, revoke
just that code; the consumer stays active and its replacement keeps working:

```pwsh
python maintainer/revoke_consumer.py --code-file artifacts/old.code --reason "leaked"
# or: --code-sha256 <fingerprint> --consumer-id <id>;  undo: --unrevoke-code <fingerprint>
```

The entry carries the code's `code_sha256` fingerprint and its
`consumer_id`. Clients before 0.49.0 match entries on `consumer_id` alone,
so for them the entry freezes the whole consumer: issue the replacement code
and have the consumer upgrade and install it **before** publishing the
entry. `--unrevoke <id>` lifts only the consumer-wide entry, never a
per-code one.

The feed is signed with the same private key as authorization codes and
verified with the bundled public key, so it cannot be forged or replayed
empty. Revocation reaches a consumer on its next feed poll -- it does not
require the consumer to upgrade or cooperate. A determined consumer who
edits or deletes their own `auth-guard.py` cannot be frozen this way (the
verifier runs on their hardware) -- see the P-0071 proposal Non-Goals.

To correct a mistaken revocation (P-0074), `revoke_consumer.py --unrevoke
<id>` removes that one consumer from the feed, re-signs it, and marks the
registry entry `active` again -- other revoked entries are untouched.
Revocation is still intended as durable; `--unrevoke` is a maintainer
correction, not a routine on/off toggle.

### Lease-renewal visibility (P-0074)

Schema-2 codes are 365-day leases; renewal means re-issuing before
`expiry`. To see which consumers are due:

```pwsh
python maintainer/renewal_status.py
python maintainer/renewal_status.py --threshold-days 45
```

It scans `consumer_registry.json`, lists every active consumer ordered by
days left on its lease, and flags `[RENEW]` for any within the renewal
window (default 30 days) and `[LAPSED]` for any already expired. The same
view surfaces unprompted: the `renewal-reminder` SessionStart hook prints a
`[Lease renewal]` banner whenever a lease is within the window. That hook
is **hub-side** -- it reads `maintainer/consumer_registry.json`, a file
only this repo carries, so a consumer project that merely installed the
package stays silent (the opposite of `candidate-reminder` /
`update-reminder`, which are consumer-side).

This is visibility only. Renewal stays a deliberate act -- re-run
`issue_auth_code.py --consumer-id <id>` for the flagged consumer. There is
no auto-renewal: a signed auto-renewal feed was deliberately left out of
P-0074 (it trades against P-0071's lease-expiry-as-backstop) for a
separate proposal.

### Candidate attribution and the consumer registry

Every candidate envelope carries an `origin` — the `consumer_id` of the
project that produced it. At uplink time `origin` is verified against the
project's authorization code: the code is signed, so its `consumer_id` is
authentic, and `python tools/candidate.py uplink` / `submit` aborts if
`origin` does not match. A candidate cannot be uplinked under a forged
origin.

`maintainer/consumer_registry.json` (committed, maintainer-side) is the
ledger of every issued consumer — `consumer_id`, `status`
(`active` / `revoked`), `first_issued` / `last_issued`, current `expiry`,
plus the curation decision on each candidate. `issue_auth_code.py` records
a consumer on issuance; `revoke_consumer.py` flips its `status` to
`revoked`.

Hub-side curation enforces revocation on the contribution side too:
`candidate.py review` and `candidate.py promote` both consult the
registry, and a candidate whose `origin` is a revoked consumer is
hard-rejected — `review` flags it `[REVOKED ORIGIN]`, `promote` refuses to
fold it into the package source and records the rejection. Once an owner
leaves the organization, GC stops both running their governance (the
revocation feed) and accepting their common-layer contributions.

### Self-hosted governance-core

governance-core is its own first authorized consumer. Its
`.governance/config.json` carries an `authorization` block (consumer_id
`governance-core`) and a `candidate_uplink` consent block; the code itself is
in the gitignored `.governance/auth_code` (0.49.0). This repository is
public: never commit a code here -- the codes it committed before 0.49.0
(a schema-1 perpetual one and the schema-2 one) are in its history, which is
why P-0132 retired schema 1 and revokes the old schema-2 code by fingerprint. `upgrade`
re-verifies the stored code on every run, so the dogfood loop is unchanged
except that `upgrade` now also checks authorization. `doctor` reports the
consumer id and fails (exit 7 / 8) if authorization or consent is missing.

### Rotating the key

If the private key leaks: regenerate (`gen_signing_key.py --force`), commit
the new `pubkey.json`, release a new package version, and re-issue codes.
Old codes stop verifying once the new public key ships.

## 10. Install-managed manifest (P-0065)

`install` / `upgrade` write `.governance/installed_files.json` — a manifest
of every file the installer materialized, each with a content sha256
baseline, source `governance-core` version, and category. It is the
authoritative answer to "is this path install-managed or business?" and the
baseline for drift detection in later P-0065 phases.

The baseline and the drift-check hash **EOL-normalized** content (`installer.
_content_sha256` maps `\r\n`/`\r` -> `\n` before hashing), at both the
`_write_installed_manifest` baseline and the `_capture_drift` current site
(P-0094, gc #27). Without this, a consumer on `core.autocrlf=true` (the Windows
default) re-checks-out git-tracked install-managed text as CRLF and every file
false-drifts against its LF baseline. Note: this hub cannot reproduce that
symptom — its autonomy layer is gitignored, so git never re-checks-it-out — so
the fix is unit-tested (`tools/test_installer_drift_eol.py`) and verified by a
post-re-baseline `upgrade --dry-run` reporting 0 drift. The first `upgrade`
after upgrading to 0.24.0 may reflag a CRLF file once (old raw baseline vs new
normalized current), then re-records normalized baselines — harmless.

Query a path with the shipped tool:

```pwsh
python tools/whichlayer.py .claude/hooks/scope-guard.py   # -> install-managed
python tools/whichlayer.py CLAUDE.md                      # -> business
```

Exit codes: `0` install-managed, `1` business, `2` error (no manifest). The
manifest is a pure derivative — regenerated every install/upgrade — so it is
gitignored, like the autonomy layer it indexes.

The manifest also drives **prune** (P-0070): on `upgrade`, a path the
*previous* manifest recorded but the new install no longer produces is a
stale file (its package source was removed) and is deleted, with a `[prune]`
report on stderr. Manifest-diff is the safety boundary — only previously
install-managed paths are eligible, so business / authored files and the
`.claude/skills/learned/` carve-out are never pruned. Prune runs after drift
capture, so a stale file that was locally edited is first captured as a
candidate. `governance-core upgrade --no-prune` keeps stale files.

**Intentional-drift declaration** (P-0117, #119): a consumer that has
*permanently* diverged an install-managed file (e.g. a business bridge grafted
onto a managed tool) can list its repo-relative path in a consumer-owned
`.governance/intentional_drift.json`
(`{"schema": 1, "drift_targets": ["<repo-relative path>", ...]}`).
`_capture_drift` **still captures** such a file (the capture-then-overwrite
safety net is preserved) but stamps its envelope `layer: business` instead of
`candidate-common`, so the consumer's `candidate.py sweep` (which acts only on
`candidate-common`) skips it — the same permanent drift no longer re-uplinks to
the hub as a candidate on every `upgrade`. The file is consumer-authored, is
**not** in `installed_files.json` (so `upgrade` never clobbers it), and never
enters the wheel. Missing / malformed / wrong-schema → treated as "no
declarations" (fail-safe; behaviour identical to today).

### Released-to-business: STALE_PRUNE_EXEMPT (P-0075, gc #24)

> Release cohorts so far: **P-0075** (0.7.0 — design residue: component-catalog
> / design-principles / design-system-owner), **gc #24 / P-0091** (knowledge
> RENDERING tools released to consumer ownership: `build_knowledge_dashboard.py`
> / `build_autogen_blocks.py` / `.claude/commands/dashboard.md` — gc owns the
> knowledge contracts/validators/taxonomy, not how a project renders).

When the package source drops a file that downstream consumers may already
be relying on as business content, naive prune would silently delete it
(drift-capture only fires when the file was *edited*, not when it was
referenced as-is). `installer._prune_stale` therefore checks a hard-coded
`STALE_PRUNE_EXEMPT` set: a path in the set is logged as `[prune] released
to business ownership: <path>` and **not** deleted. The new manifest
naturally omits the path (no source → not in `installed`), so the exemption
fires **once** — on the upgrade that crosses the dropping version — and
subsequent prunes never look at the path again.

Mechanic for the maintainer adding a removal:

1. Delete the file(s) from the package source as usual.
2. Add their installed-layer paths to `STALE_PRUNE_EXEMPT` in
   `governance_core/installer.py` *in the same change* — without this, every
   consumer that ever installed the previous version loses the file on
   upgrade.
3. Add regression cases in `governance_core/tools/test_upgrade_dry_run.py`
   (`_prune_exempt_cases`) covering: each new exempt path survives prune,
   and a non-exempt control path is still pruned.
4. After all known consumers have crossed the dropping version, a future
   major-version cleanup may remove the entries (the manifest-diff
   mechanism alone is then sufficient).

`STALE_PRUNE_EXEMPT` is intentionally narrow: it covers paths whose
*ownership transferred* at a version line. Paths that genuinely no longer
make sense (e.g. an old hook replaced by a new one) should just be pruned.

### Seeded, project-owned files (P-0129)

Some files are rendered by install but belong to the project from birth and
are **never** recorded in `installed_files.json` (so never drift-captured or
pruned):

- **Mixed clauses** (`installer.MIXED_CLAUSES`, the 7 `art_*` clauses with
  project business tables) — seeded as a generic stub only when absent;
  the project's copy is never overwritten. Before 0.46.0 they were recorded
  on first install and pruned by the second (`_render_clauses` now returns
  `(managed, seeded)`); `_is_business_owned_clause` makes `_prune_stale` /
  `_capture_drift` skip them in an older manifest (one-shot migration). A
  clause lost to the old prune is re-seeded on the next install.
- **`.gitignore` runtime block** — install keeps the lines between
  `# >>> governance-core runtime ... >>>` and `# <<< governance-core runtime
  <<<` equal to `installer.GITIGNORE_RUNTIME_PATTERNS` (cache, usage
  counter, direction-check stamp, `settings.local.json`, `audit/`,
  `installed_files.json`, `candidate-outbox/`). Everything outside the markers
  is preserved byte-for-byte, the file's line ending is kept, and a begin
  marker without an end marker is left alone with a warning. To change the
  list, edit `GITIGNORE_RUNTIME_PATTERNS`; consumers get it on upgrade.
  `doctor` notes runtime files git still tracks (`.gitignore` does not
  untrack) — the hub's own `.claude/settings.local.json` is one, by design.
- **Session-boundary anchor** (multi-clone only) — when config has more than
  one agent and `shared_state_root` sits next to the clone
  (`<project>/<clone>` + `<project>/shared_state`), install adds
  `"projectRoot": "../"` to the clone's `.claude/settings.json`, so
  session-boundary-guard's boundary is the project directory and
  `../shared_state/` proposals are writable without
  `CLAUDE_BOUNDARY_OVERRIDE`. Only that key is added; other keys stay; an
  owner-set `projectRoot` with another value is left alone. Single-agent
  projects (the hub) get no anchor. `doctor` warns when a multi-clone clone
  lacks it. This widening is safe only because identity is config-derived
  (P-0129 Phase A).
- **Relative config paths** (P-0144, v0.56.2) — `shared_state_root` and
  `install_root` may be relative to the clone, e.g.
  `"shared_state_root": "../shared_state"`. Every reader joins a relative
  value to the clone root: the hooks, proposal_lib, audit_proposals and the
  installer (`governance_core.config.project_path`). One tracked config
  therefore serves clones on several machines, and no command depends on the
  current directory. No check reads `install_root` any more; doctor only
  requires the key.
- **Total constitution seed** — when `constitution/total.md` is absent,
  install renders `governance_core/default_config/constitution_total.md.template`
  (project name, ritual phrase, agent table; one summary + pointer per
  clause, then a "项目条款" placeholder) and generates `CLAUDE.md` through the
  project's own `tools/regen_constitution.py`, so `--check` is in sync from the
  first session. An existing `total.md` is never touched; a `CLAUDE.md`
  without the regen banner (hand-written) is never overwritten. When a new
  clause is added to `governance_core/clauses/`, add its section to the
  template too — `test_installer_constitution_seed.py` fails otherwise.
  `doctor` warns when `total.md` references no `.governance/clauses/` file.
- **Allow-list seeds + pre-commit scope gate** — for each non-core agent
  without `agent_rules/<agent>.allow.txt`, install writes a commented, empty
  (deny-all) seed; the core agent gets none (no scope restriction). In a git
  work-tree root, install writes `.git/hooks/pre-commit` from
  `default_config/pre-commit.template`: a `sh` stub (LF endings) that runs
  `tools/check_scope.py --staged-only`. `check_scope.py` now resolves the
  agent from config when `--agent` is omitted, passes the core agent outright,
  and skips `#` comment lines like edit-write-guard. The stub is refreshed on
  upgrade while its marker line is present; a foreign `pre-commit` is never
  overwritten, and with `core.hooksPath` set nothing is installed (call
  `check_scope.py --staged-only` from your hook manager). `doctor` warns on
  empty allow lists and a missing / foreign gate. The legacy
  `check_constitution_change.py` is deliberately NOT wired in: it needs the
  commit message (absent at pre-commit time) and would reject every
  `CLAUDE.md` commit; constitution edits are guarded by edit-write-guard L5.
  Since 0.48.1 the gate judges **staged** content: the `agent_rules/` /
  `check_scope.py` "same as master" skip compares the index with master (not
  `master..HEAD`, which let an agent widen its own allow list), and during a
  merge commit a file staged exactly as `MERGE_HEAD` has it is a merge import,
  not an agent change.
  Since 0.48.3 install also writes `.git/hooks/pre-merge-commit`
  (`default_config/pre-merge-commit.template`, runs
  `check_scope.py --merge-commit`): a conflict-free `git merge` commits on its
  own and never runs pre-commit, so before this the gate did not see automatic
  merge commits. git writes `MERGE_HEAD` only *after* pre-merge-commit, so
  there only files identical to master count as imports; any other
  scope-external file defers the commit (`[DEFER]`, exit 1). git keeps the
  merge staged, and `git commit --no-edit` concludes it through the
  `MERGE_HEAD`-aware pre-commit gate. To skip the deferral, merge with
  `--no-ff --no-commit` and then commit. Fast-forward merges create no commit
  and run neither hook; they only move the branch onto commits that were
  already gated where they were made.
  Since 0.48.5 (P-0131) core history comes from config, not a literal local
  `master`: `upstream_branch` first, then `core_branches` (refs that do not
  resolve are skipped; the first that does is the content reference). A
  merge import passes only when it is core content: identical to that ref,
  or staged as `MERGE_HEAD` has it with no merged-in commit outside core
  history touching it (`git log --cc --name-only MERGE_HEAD ^HEAD ^<core
  refs>`, which also lists files changed inside merge commits). Files that
  another agent's commits bring in fail as `IMPORTED_OUT_OF_SCOPE: <hash>
  <subject>`; when those commits are in fact already on the core branch, the
  local core refs are stale -- `git fetch` and retry. `config.upstream_branch`
  is now optional (`None` when unset) instead of defaulting to
  `origin/master`.

## 11. Candidate pipeline (P-0065)

governance-core is the convergence hub for common-layer improvements: the
candidate pipeline collects them from consumers, transports them, and
curates them back into the package. See `docs/architecture.md` for the
model; this section is the operations side.

### Consumer side — contributing a candidate

- **Net-new skills**: a learned skill tagged `layer: candidate-common` is
  packaged by `python tools/candidate.py collect`.
- **Active submission**: `/submit-candidate` packages a chosen capability —
  backed by `python tools/candidate.py submit ...`.
- **Drift**: `upgrade` automatically captures locally-edited install-managed
  files as drift candidates (reported on stderr).

All three stage envelopes under `.governance/candidate-outbox/`. Uplink one
with `python tools/candidate.py uplink <envelope-dir>` (`--dry-run` previews
without sending). The payload is secret-scanned before it leaves the
project, and uplink is consent-gated.

### The trigger — `sweep` in `/wrap-up` (P-0072)

A staged candidate that is never uplinked never reaches the hub. P-0072
wires the **trigger**: `/wrap-up` step 4d runs

```pwsh
python tools/candidate.py sweep
```

`sweep` collects `candidate-common` skills and uplinks every one whose
payload digest is absent from the dedup ledger
(`.governance/candidate-outbox/_uplinked.json`) — so the same skill is
sent once, an edited skill is re-sent, and a phase with no new candidate
is a clean skip. Since 0.49.1, relabelling a learned skill away from
`candidate-common` (or deleting it) withdraws the envelope `collect`
already staged for it: `sweep` skips it with a `withdrawn` note. Any other
envelope (drift, `/submit-candidate`) is withdrawn by deleting it from the
outbox. Since 0.49.2, a business clone of a multi-agent project does not
offer core's learned skills. Those reach it through the master merge, and a
skill whose content matches a version committed in core history
(`upstream_branch` / `core_branches`) is left out of collect, the reminder
and sweep. Only skills authored or edited in that clone count as its
candidates. `sweep --dry-run` stages into a scratch directory and writes no
envelope to the outbox. `sweep` degrades to a report (never a non-zero exit) when
consent, network, or `gh` is unavailable, so it cannot stall a wrap-up.
The hub project (governance-core itself) has nothing to uplink and skips.

The `candidate-reminder.py` SessionStart hook (P-0072 Phase 2) backs the
trigger: at every session start it counts `candidate-common` learned
skills absent from the uplink ledger and surfaces them in the startup
banner — so an un-uplinked candidate stays loudly visible even if
`/wrap-up` is skipped entirely. The hook is silent for the hub project.

### Sweep ledger self-heal (P-0076 Phase 1)

The dedup ledger is consumer-side and gitignored — a wiped clone, a
manual `rm -rf .governance/`, or a failed write all leave the consumer
with a learned skill that was already uplinked but no record proving
so. The next sweep would treat every existing envelope as net-new and
flood the hub with duplicates.

To prevent that, `cmd_sweep` consults the hub before uplinking. Since
P-0127 it does so **whenever at least one envelope is pending** and `gh`
is available (previously only when the ledger was completely empty,
which missed the multi-clone case: the ledger is per-clone, so a skill
uplinked from clone A looked pending again in clone B and was re-filed).
`ledger.discover_uplinked_from_hub(origin, repo)` -- a projection of
`ledger.list_hub_candidate_issues` -- queries `gh issue list --state all
--search "[candidate] (from <origin>)"`, parses each issue body's
`### payload/<name>` fenced block, rehashes via `_hash_payload`, and the
rebuilt entries are written into `_uplinked.json`. Pending envelopes the
hub already holds are dropped with `sweep: skipping <env> -- already on
the hub (<url>)`. A sweep with nothing pending makes no network call.

Recovery is fail-safe: any `gh` failure, JSON-decode error, or
malformed issue body logs at INFO and returns empty so the existing
sweep behavior takes over — recovery never blocks wrap-up.

### Drift candidates carry diffs, not full files (P-0077)

A drift envelope is captured when an install-managed file has been
locally edited — `installer._capture_drift` packages the consumer's
**current** file bytes for transport. Pre-0.9.0, the entire current
file rode in the issue body; for files in the 40+ KB range this hit
two failures simultaneously:

- Windows `CreateProcessW` cmdline cap (~32K UNICODE_STRING) — Python
  surfaces this as a misleading `FileNotFoundError` ("`gh` CLI not
  found").
- The hub-side `ISSUE_BODY_LIMIT` (60K chars) — a 143KB drifted file
  cannot even build a candidate issue.

The hub already ships the upstream baseline; reshipping the full
current bytes is wasted transport. Starting with 0.9.0, when an
envelope has `drift_target` + `baseline_sha256` and the baseline can
be located via `installer._pkg_source_path`, `uplink.build_issue`
emits a unified diff under `### drift diff (unified, against
baseline)` plus a metadata header:

```
- drift_target: `tools/proposal_lib.py`
- baseline_sha256: `…`
- payload_form: diff
- payload_sha256: `…`
```

The `payload_sha256` field carries the consumer-side digest the ledger
would have recorded (basename + null + bytes hash); the hub's
`parse_payload_from_issue_body` short-circuits on `payload_form: diff`
and takes this sha directly, so `discover_uplinked_from_hub` (P-0076
Phase 1) and `maintainer/reject_candidate.py` (P-0076 Phase 2) both
keep working without rehashing.

Fallback: if `_pkg_source_path` cannot resolve the drift target
(unfamiliar autonomy path, missing source), `build_issue` reverts to
the legacy full-payload form. Net-new candidates (no `drift_target`)
always use the full-payload form so ledger rehash still works.

The `gh` invocation also switches to `--body-file <tempfile>`, which
sidesteps the Windows cmdline cap entirely for any candidate body size
that fits the 60K hub limit. Linux/macOS behavior is unchanged.

### Hub setup: required labels

Fresh hub repos need three `kind/*` labels plus the umbrella
`candidate` label, or `gh issue create --label kind/X` fails with
"label not found":

```bash
gh label create "candidate"      --color D4C5F9 -R <hub-repo>
gh label create "kind/skill"     --color C5DEF5 -R <hub-repo>
gh label create "kind/hook"      --color C5DEF5 -R <hub-repo>
gh label create "kind/mechanism" --color C5DEF5 -R <hub-repo>
```

`uplink.uplink_envelope` recognizes the "label not found" stderr
pattern and prints the same `gh label create` block as a hint.

The intake job (`maintainer/candidate_intake.py`) additionally applies
`valid` / `invalid` / `auto-eligible` / `needs-human` / `feedback`, and
since P-0127 the duplicate labels below. `gh issue edit --add-label`
fails on a missing label, so a fresh hub needs these too:

```bash
gh label create "duplicate"       --color CFD3D7 -R <hub-repo>
gh label create "dup-of-rejected" --color CFD3D7 -R <hub-repo>
gh label create "revision"        --color FBCA04 -R <hub-repo>
```

### Intake duplicate detection (P-0127)

On `issues.opened` the intake job recomputes the payload digest from the
issue body (same parser + hash as the consumer ledger) and labels:

| label | meaning | other labels |
|---|---|---|
| `dup-of-rejected` | exact digest already in `rejected_registry.json` (rejected *or* already promoted); the comment carries the entry's reason + advice | no `valid` / `auto-eligible` |
| `duplicate` | byte-identical to a lower-numbered candidate issue from the same origin (open or closed); the comment names it | no `valid` / `auto-eligible` |
| `revision` | same title as a still-open issue, different content | normal labels kept |

Intake closes `duplicate` and `dup-of-rejected` issues as "not planned"
right after labeling and commenting (byte-identical content carries
nothing to curate; reopen with a comment to revisit). A `revision` is
never closed. Detection is fail-open: if the digest, the registry or the
hub listing cannot be read, intake labels exactly as before and closes
nothing; a failed close leaves the labeled issue open.

### Reject feedback registry (P-0076 Phase 2)

A consumer can keep editing a rejected skill — payload digest changes —
and the dedup ledger considers each variant net-new, so sweep keeps
re-uplinking the same fundamentally-business-layer skill under fresh
ids. P-0076 Phase 2 closes that gap with a hub→consumer feedback
channel.

The hub ships `governance_core/candidates/rejected_registry.json`
(committed in package source, included in every wheel). Each entry
records:

```json
{
  "rejected_at": "2026-05-26",
  "skill_name": "p4-scenario-fixture-construction",
  "payload_sha256": "ee67474d..." or null,
  "block_by_name": false,
  "origin": "trade-agent",
  "issue_urls": [...],
  "reason": "Business-layer content. ...",
  "advice": "Keep as a local learned skill. Remove `layer: candidate-common`..."
}
```

Consumer-side `cmd_sweep` consults the registry via
`governance_core.candidates.rejected.is_rejected(name, sha)`:

| Match           | block_by_name | Action                                                                                  |
|-----------------|---------------|-----------------------------------------------------------------------------------------|
| `exact` (sha=)  | (irrelevant)  | **Block** uplink. Print structured `[candidate] sweep: SKIPPED ...` advisory on stdout. |
| `name` (sha≠)   | `true`        | **Block** uplink. (Used for pre-0.8.0 backfill where sha was unrecoverable.)             |
| `name` (sha≠)   | `false`       | Warn on stderr (`[candidate] sweep: NOTE ...`) and **allow** uplink so the hub re-evaluates. |
| no match        | —             | Normal collect/uplink path.                                                              |

The advisory is consumer-visible: it carries the reason text and
advice text the maintainer wrote, plus issue URLs. The mechanism is
advisory only: nothing in this module modifies a consumer's skill
files. The aim is owner awareness, not control.

`candidate-reminder.py` SessionStart hook (Phase 2 extension) also
cross-checks pending skills against the registry and adds a
`WARNING: N of these were previously REJECTED by the hub (...)` line
to the startup banner when applicable — surfacing the situation
without waiting for the next wrap-up.

Consumers learn of new rejections via the existing `update-reminder`
flow (P-0073): a maintainer ships a new wheel → consumer's
SessionStart banner prompts an upgrade within ~12h of the release.

## 13. Maintainer reject workflow (P-0076 Phase 2)

When an uplinked candidate is business-layer content (or otherwise
unfit), package the reject into a durable record using:

```pwsh
python maintainer/reject_candidate.py \
    --issue <N> \
    --reason "Why this is not a common capability ..." \
    --advice "What the consumer should do ..." \
    [--also-close]
```

The tool:

1. Fetches the issue body via `gh issue view`.
2. Parses the embedded `### payload/<name>` fenced block using the
   shared parser from P-0076 Phase 1.
3. Computes the payload's SHA-256 over the bytes the issue carries.
4. Detects whether the issue was created by **pre-0.8.0** uplink
   (which had stripped trailing whitespace, so the digest is
   approximate). Pre-0.8.0 → sets `payload_sha256: null` and
   `block_by_name: true` so the registry still blocks regardless of
   the consumer's exact bytes. Post-0.8.0 → records the precise sha.
5. Appends (or merges into an existing same-name entry) in
   `governance_core/candidates/rejected_registry.json`.
6. With `--also-close`, posts the reason+advice as a comment and
   closes the issue as `not planned`.

**Writing a good reason+advice pair**:

- **reason**: name the structural problem, not just the symptom.
  "Business-layer content (HK options strangle50 / o2_score
  boundaries / signals path)" tells the consumer's owner what to look
  for. "Doesn't fit" doesn't.
- **advice**: be actionable. "Remove `layer: candidate-common`" /
  "Rename to `<x>` if you want to retry" / "Delete if no longer used"
  is concrete; "consider whether this is generic" is not.

The registry is shipped in the next wheel; consumers pick it up at
their next `governance-core upgrade`. To remove a rejection later
(e.g. you decide a skill is in fact common after all), edit the JSON
directly and bump the version — there is no `unreject` workflow on
purpose, to keep the policy auditable.

### Hub side — curating incoming candidates

As governance-core's maintainer:

```pwsh
python tools/candidate.py review                  # list incoming candidates
python tools/candidate.py promote <envelope-dir>  # promote into the source
python tools/candidate.py promote <envelope-dir> --decision rejected --note "..."
```

`review` scans local `candidates/` envelopes and open GitHub issues labelled
`candidate`. `promote` copies a promoted skill / hook into the package
source (`governance_core/skills/` or `governance_core/hooks/`); a `mechanism`
is listed for manual placement. Every decision is written to
`maintainer/consumer_registry.json` — the committed curation ledger.
Promotion is a judgment call: the tooling collects and presents; the
maintainer decides. A promoted capability reaches every consumer through the
next release.

**Curating a drift `mechanism` candidate.** `promote` does not auto-place a
`mechanism` — and a P-0077 drift candidate targets a file governance-core
itself ships, so verify the payload still applies before placing it by hand.
Compare the candidate's `baseline_sha256` against the current package source
(`sha256sum governance_core/<path>`): equal → the payload applies cleanly;
drifted → use `git apply -p1 --recount`, which relocates the hunks by context
(a plain `git apply` fails on the stale line numbers). Apply to
`governance_core/` only — never the autonomy-layer copy (Art.11.2) — run the
test suite, `governance-core upgrade --project-root .` to dogfood, then
`candidate.py promote ... --decision promoted` to record the decision and
close the issue. P-0078 (the HTML profile cluster, issues #16 + #10) is the
worked example: #10's baseline matched (pure-add), #16's had drifted but
`--recount` relocated all 7 hunks cleanly.

## 12. Consumer updates (P-0073)

A consumer updates governance-core in two steps:

```pwsh
pip install -U governance-core              # fetch the new wheel
governance-core upgrade --project-root .    # re-materialize the autonomy layer
```

`upgrade` alone re-materializes from the *installed* package, so the
`pip install -U` must come first to actually move versions.

**Install governance-core into an isolated venv per consumer project.**
`governance-core` is a normal PyPI package, so a bare `pip install
governance-core` resolves against whatever environment is active. On the
governance-core maintainer's own machine the global Python carries the
**editable** install of the gc repo (metadata version `0.1.0a0`): there a
bare `pip install governance-core` reports "requirement already satisfied"
and does not fetch the release, while `pip install -U` would *uninstall
the editable install* and break the self-hosted dogfood. A per-project
venv (`python -m venv .venv` then activate) avoids both: the consumer
project gets a clean environment, and the maintainer's editable install is
never touched. Run `governance-core install` / `upgrade` with that venv
active.

The `update-reminder.py` SessionStart hook (P-0073 Phase 1) closes the
"owner never remembers" gap: at session start it compares the autonomy
layer's recorded version (`installed_files.json` →
`governance_core_version`) with the latest release on PyPI, and when a
newer one exists prints the update command in the startup banner. The
PyPI query is TTL-cached (~12h); an unreachable PyPI or any error is
silent, and the hub project (governance-core itself, an editable install)
is silent. It only notifies — upgrading stays the owner's deliberate
choice.

Before applying an upgrade, preview it (P-0073 Phase 2):

```pwsh
governance-core upgrade --dry-run --project-root .
```

`--dry-run` runs the full upgrade computation — the overwrite set, drift
detection, prune set, version delta — through the *same* code path as a
real upgrade, but writes nothing. It reports how many install-managed
files would be overwritten, the version delta (with a minor-skew note
pointing at `contracts/` when the jump crosses minor lines), and for
every locally-edited install-managed file a **unified diff** of the
consumer's current content vs the incoming package version — so a
personalized common-layer file's divergence from upstream is visible
before it is overwritten. It also lists local additions (owner-authored
files that are not install-managed) so they can be reviewed against the
incremental changes. The real `upgrade` is unchanged.

The `/upgrade` skill (P-0073 Phase 3) is the recommended way to apply an
update: it orchestrates `upgrade --dry-run` → an agent semantic-conflict
review → an owner confirmation gate → the real `upgrade`. The semantic
review is the agent's own LLM judgment — the installer never calls a
model: for each drifted file and each owner-authored local addition the
agent assesses whether it conflicts with the incoming common-layer
changes and emits an advisory — best-effort, never blocking. The
`update-reminder` hook points the owner at `/upgrade`. A bare
`governance-core upgrade` still works for a manual upgrade; it just skips
the agent-review layer.

### Upgrade drift-risk pre-pass (P-0093, gc #22)

`tools/upgrade_review.py` is a deterministic, read-only **pre-pass** a consumer
can run (manually or from a scheduled routine) to triage an available upgrade
before applying it. It runs `upgrade --dry-run`, mechanically classifies the
result, writes a report under `audit/upgrade_review/` (gitignored), and **never
applies** (exit 0 always):

- **NONE** — already up to date.
- **GREEN** — new version, zero drift, no minor-line crossing — ready.
- **YELLOW** — drift (local edits would be reverted), or a minor-line crossing.
- **RED** — drift on a *protected* local fix, or a minor-line crossing that also
  carries drift.

A consumer lists files it deliberately keeps as local drift in
`audit/upgrade_review/protected_drift.json` (`{"paths": [...]}`); a drift on one
of those forces **RED**, because the upgrade would silently revert a fix the
consumer means to keep. The `update-reminder` hook wires this in: when it
already detects a newer version it runs the pre-pass best-effort (25s timeout)
and appends the verdict to the banner, falling back to the plain banner on any
error. The hub itself never runs it (the editable install early-exits). Apply
always stays a human action via `/upgrade`.

## 14. Repo-deletion hardening (P-0097, gc #85)

Two layers guard against command-line GitHub repository removal:

1. **command-guard deny-list** (`agent_rules/shared.deny_commands_regex.txt`) —
   denies the gh-CLI removal subcommands (repo delete/archive, release delete,
   secret delete/remove) and the raw REST/GraphQL/curl/PowerShell/transfer/
   scope-grant vectors, anchored to the repo ROOT path so sub-resource API
   deletes (labels/comments/refs/runs) stay allowed. `gh issue delete` is
   deliberately allowed (candidate-sweep cleanup). Caveat: deny patterns match
   the whole command string, so a commit message / `--note` / `echo` that merely
   *mentions* a denied phrase is also blocked — reword, or pass text via a file
   (`git commit -F`, `gh ... --body-file`) since the guard inspects the command,
   not file contents.
2. **`tools/check_github_token_scope.py`** — the root-cause control: repo
   deletion via ANY token path needs the `delete_repo` OAuth scope, so a token
   without it is rejected by GitHub regardless of how issued. Run it directly, or
   read the `[doctor] [token-scope] ...` line that `governance-core doctor` now
   emits (advisory — a `delete_repo` scope is loud-warned but does NOT fail
   doctor; gh-unavailable → treated as safe). To get to a safe state, re-auth to
   a scope set without `delete_repo`.

## 15. Cross-agent write protection (P-0135, v0.51.0; P-0136, v0.51.1; P-0138, v0.52.1)

Multi-agent projects only; every piece below is a no-op when `agents` has
one entry. Contract: `contracts/shared_state_ownership.md`. All agents run as
one OS user, so the guarantee is prevention on the common write paths, plus
detection from core of anything that bypasses them, plus notice to the
affected agent and its owner.

**Branch scope audit (run by core).**
```bash
python tools/check_scope.py --audit-branch --agent <name> --repo ../<clone_dir> [--notify] [--json]
python tools/check_scope.py --audit-branch --agent <name> --ref origin/<branch>   # after git fetch
python tools/check_scope.py --agent <name>    # inside a business clone: advisory audit of its HEAD
```
- The clone's checked-out commit is fetched into `refs/gc-audit/<name>`.
- The audit covers its net change since the merge-base with the core ref,
  merge resolutions included. Rules are read from the core ref
  (`git show <core ref>:agent_rules/<name>.allow.txt`).
- A path passes if it matches the allow rules, its content is a version in
  core history, or core deleted it too.
- Exit codes: 0 = in scope, 1 = violations, 2 = could not run.
- `--notify` writes an alert to the audited agent and to every owner of a
  violating path.
- `/sync-repos` (Step 0), `/audit` and `/publish-knowledge` run the audit.
- The baseline mode and `.baseline_commit` are gone.

**shared_state partitions.**
- A business agent writes only `proposals/<self>/**` and the optional config
  `shared_state_partitions` templates (e.g. `["todos/{agent}/**"]`).
- Ledger, lock, `_journal*` and `notices/**`, plus the optional config
  `shared_state_lib_only` globs, are written only by libs.
- Enforced by:
  - edit-write-guard (Edit/Write);
  - scope-guard (redirects, `cp`/`mv`/`rm`/`touch`/`mkdir`/`ln`/`tee`/`sed -i`/`dd of=`;
    also `--no-verify`, `commit -n` and `core.hooksPath`);
  - proposal_lib: owner-or-core for every mutation; `archive --force-agent` and
    `create --agent <other>` are core-only; State Log lines end in `by <actor>`.
- Ownership is by path only. A flat collection with the owner in a
  frontmatter field is unprotected until it moves to a `{agent}` layout.

**Notices.**
- **What gets journaled.** Every recorded write appends to the hash-chained `shared_state/_journal.jsonl`.
  - Lib writes are recorded with `via: "lib"`. Consumer libs record theirs with
    `governance_core.ownership.record_write(project_root, op, rel_path, sha_before, sha_after)`. `sha_before` must be the file's real sha just before the write.
  - Since 0.51.1 (P-0136), Edit/Write of a partition file (also MultiEdit and NotebookEdit) is journaled by `own-write-capture.py` and `own-write-journal.py`, with `via: "edit"`. An agent's own body edit of its own proposal is therefore not news.
  - Since 0.52.1 (P-0138), Bash writes are journaled too, with `via: "bash"`.
    - The targets are the ones scope-guard parses (the same `_guard_common.shell_write_targets`), so an own `sed -i`, redirect, `mv` or `rm` on an own todo is not news.
    - `own-write-journal-failure.py` covers commands that fail.
    - Writes from scripts, `$VAR` paths, globs and background commands are not parsed, so they still surface as "actor unknown".
- **When a change counts as explained.** A run of journal lines for the path has to lead from the agent's last-seen sha to the current one. Anything else is an "actor unknown" alert, and so is a gap found just before an own write.
- **At SessionStart**, the `foreign-change-notice.py` hook compares the agent's partitions with `.governance/state_seen.json` (clone-local, gitignored). It turns every change the agent did not make into a notice before the manifest moves.
- **Who sees the notices.**
  - The owner sees them in the UI (`systemMessage`), and the agent sees them in its context. Every clone also shows the project-wide count of un-acked notices.
  - No hook blocks a prompt or changes the session name. Two earlier attempts were withdrawn:
    - 0.51.1's `notice-gate.py`, withdrawn in 0.51.2: blocking a prompt lost it when that prompt was a peer's cross-session message.
    - 0.51.3's session-title indicator, withdrawn in 0.52.0: the session title is also the peers' cross-session address, so renaming it broke routing.
- **Severity.**
  - **info**: a lib write by the core agent. It is acked automatically after two distinct sessions have shown it. A resume or compact keeps the session id and does not count twice.
  - **alert**: everything else, including a core Edit/Write of another agent's content. It repeats until acked.

```bash
python tools/notices.py list [--all]
python tools/notices.py list --recent [--days 7] [--all]   # acked notices, for review
python tools/notices.py ack <id>      # only when the owner says so
```

## 16. One wiring model for multi-clone consumers (P-0137, v0.52.0)

Files reach each clone in exactly two ways, and nothing else writes into another clone:

- **gc-managed files and hook wiring.** Run `pip install -U governance-core`, then `governance-core upgrade --project-root <clone>` in every clone. Upgrade registers every gc hook clone-locally (`${CLAUDE_PROJECT_DIR}/.claude/hooks/...`) and prunes files dropped from the package.
  - In a multi-clone consumer, a business clone's pre-commit scope gate blocks a direct commit of the upgraded gc-managed files. They reach the business branches through the master merge instead (deva-vani, 0.51.x).
- **Tracked project files** (constitution source, project-authored skills and commands, routing tables) travel through the `/sync-repos` merge, from master into the clones.

`tools/sync_infra.py` is a read-only check, run from the core clone. It no longer copies or rewires anything, and `--execute` exits 2.
- **How it finds clones.** It looks for them next to the core clone (the core clone's parent directory plus each `clone_dir`), so it works in both flat and nested project layouts.
- **FAIL** when a clone is missing, its settings are unreadable, a hook points outside the clone (e.g. at core's `.claude/hooks/`), or a manifest hook is not registered clone-locally.
- **WARN** for a wide allow entry, or a file in `sync_files.json` that differs from core's.
- Since 0.54.0 it also checks execution files: `hook-integrity`, `hook-extra` and `exec-content` (§18).

```bash
python tools/sync_infra.py                    # all business clones; exit 0/1/2
python tools/sync_infra.py --agent NAME --json
python tools/sync_infra.py --project-root ../other-project/agent-core   # read-only
```

`/wrap-up` Step 5 runs it. Every FAIL is fixed as printed before the checklist says "Infra 已检查".

## 17. Owner decision card (P-0139, v0.53.0)

Every gc project ships the habit of asking its owner to decide with a short card.

- **The guide.** `skills/owner-decision-card.md` (`theme: universal`) defines it:
  - a card of at most 8 lines, in the owner's language: what changes, cost, risk, how to undo, how the owner would notice, defaults picked for them;
  - a "waiting on you" list at the end of every message that leaves something open;
  - delegated defaults recorded in the approve `--note`.
- **Recall.** `constitution-reminder.py` adds one sentence to its per-prompt line. The SessionStart menu shows only the top 10 universal skills by usage, so the guide alone would not be seen.
- **Proposals.**
  - The scaffold opens with `## Decision Card`.
  - `transition --to pending` and `--to approved` print `[WARN] ... decision-card gate` when the card is missing, still the placeholder, or over 8 lines. They never block.
  - `--allow-no-card` silences the WARN. Contract: `proposal_gate_schema.md` 1.2.0.
- **Elsewhere.** `/upgrade` step 4 and release confirmations (§6) use the card.
- No config key: it is always on.

## 18. Execution files (P-0140, v0.54.0)

Multi-agent projects only. Contract: `contracts/execution_files.md`. An execution file decides what Claude Code runs for an agent:
- its guards and their wiring: `.claude/hooks/**` and the settings files;
- the definitions Claude Code loads and may execute: agents, commands, workflows, any `SKILL.md`, `.mcp.json`, nested `.claude/`;
- the same under the user-level `~/.claude/`, plus plugins and Claude Code's shell and session state there (`shell-snapshots/`, `session-env/`, `daemon/`).

**Prevention (non-core agents).**
- edit-write-guard and scope-guard block every write to an execution file, through Edit/Write or a parsed shell write. The allow rules cannot grant one, so a role file is changed by core.
- The rest of `.claude/` stays writable, including flat learned skills under `.claude/skills/learned/` and `.usage.json`. So does the user data in `~/.claude/` (project memory, plans; §19).
- `check_scope.py --staged-only` refuses a staged execution file (`EXECUTION_FILE(<kind>)`) unless it equals the core ref or matches a pin for this agent (below). The branch audit never passes one by the allow rules; it passes core content and pinned content.

**Detection (core, `/wrap-up` Step 5, `tools/sync_infra.py`).**
- `hook-integrity` FAIL: a file in a clone's `.claude/hooks/` (`_gc_auth/` included) differs from core's copy, or is missing. Line endings, `__pycache__` and dotfile runtime state such as `.direction_check_ts` are ignored. Fix: `governance-core upgrade --project-root <clone>`.
- `hook-extra`: a file in the clone's hooks folder that core does not have. A `.py` is FAIL, because a guard could import it in place of a stdlib module; anything else is WARN.
- `exec-content` FAIL, unless core pinned the file for the clone's agent:
  - an agent, command or skill `.md` whose frontmatter sets `hooks`, `mcpServers`, `permissionMode` or `allowed-tools`;
  - a command or skill body that runs shell (``!`cmd` `` or a ```` ```! ```` block);
  - any `SKILL.md`, workflow, `.mcp.json` or nested `.claude/`;
  - a hook entry in `.claude/settings.json` or `.claude/settings.local.json` other than gc's own installer form. A `"_managed"` tag does not count.
- `pin-mismatch` FAIL: a pinned file is missing or its content differs from the pin.
- `allow-retired` WARN: the config still has `execution_file_allow` (0.54.0), which is ignored now.

**Pins: a business agent's own role file (P-0143, v0.56.0).** A business agent's role file, and any other definition it needs, lives only in its own clone. The owner approves it, and core pins it for that agent with its exact content, in the core clone's `.governance/config.json`:

```json
"execution_file_pins": {
  "content": {".claude/agents/content-inspiration.md": "3f1c...e9a0"}
}
```

1. Review the file with the owner. Core writes it in the business clone (core is unrestricted) or the owner does with `!`.
2. Core takes the blob id: `git -C ../agent-content hash-object -- .claude/agents/content-inspiration.md`.
3. Core adds the pin to its config, commits it on master and runs `/sync-repos`.
4. The business agent commits the file. The pre-commit gate passes it because it matches the pin on the core ref.

A pin approves that content for that agent only: other clones and other content still fail. Any edit needs a new review and a new pin. Hooks, settings and nested `.claude/` cannot be pinned; they must equal core's. A malformed pin stops check_scope and sync_infra.

check_scope reads pins only from the config committed on the core branch. A project that gitignores `.governance/config.json` must track it first; otherwise sync_infra WARNs `pins-uncommitted` and no pin takes effect. The other way is to keep role files on the core branch as core content, where every clone carries them. sync_infra gives the same WARN while a pin change is still uncommitted.

**Supply chain (hub).** `candidate.py promote --decision promoted` refuses an envelope whose `.md` payload carries any marker, whatever its kind; nothing is copied or recorded. `--decision rejected` still records. A package test asserts that no shipped agent, command or skill carries a marker.

**Limits** (contract §7). Writes the guards do not parse (interpreters, MCP tools, hook processes) are caught only by the next detection run. For core sessions and single-agent projects, the user-level part is covered by the user-global session-boundary-guard (§19).

## 19. User-level `~/.claude/` for every session (P-0141, v0.54.0)

Contract: `contracts/execution_files.md` §1.2. The user-global session-boundary-guard now lets every session on the machine write only user data under `~/.claude/`:
- `projects/` (memory and transcripts), `plans/`, `cache/`, `todos/`, `agent-memory/`, `file-history/`;
- the two files `keybindings.json` and `hook-payload-debug.log`.

Everything else there (agents, commands, skills, hooks, plugins, shell and session state, `CLAUDE.md`, output styles, `.credentials.json`) and `~/.claude.json` is blocked as CRITICAL, with or without `CLAUDE_BOUNDARY_OVERRIDE=1`. Reads stay allowed. The block reads `user-level Claude Code configuration (~/.claude/ outside its user data, P-0141)`.

On every OS, the credential and configuration critical paths and "under `~/.claude/`" match regardless of case, because macOS volumes are case-insensitive too (P-0144, contract §1). The user-data allowance and the boundary itself keep the OS's own compare. So a differently cased spelling can only be blocked, never allowed. After a release that changes the guard, reinstall the user-global copy as described below.

**The owner changes user-level configuration**, in a terminal or with a `!` prefix in Claude Code. A missing legitimate path is fixed by adding it to `USER_DATA_ALLOW` in `governance_core/tools/session-boundary-guard.py` and the contract table.

**Installing the guard.** The enforcing copy is `~/.claude/hooks/session-boundary-guard.py`; `governance-core upgrade` does not touch it, and after this change an agent cannot write it. After a release that changes the guard, the owner copies it from a project root (in the hub, from the package source):

```bash
cp governance_core/tools/session-boundary-guard.py ~/.claude/hooks/session-boundary-guard.py
cmp governance_core/tools/session-boundary-guard.py ~/.claude/hooks/session-boundary-guard.py && echo same
```

In a consumer project the source is `tools/session-boundary-guard.py`. `derive_session_boundary.py` sits next to it in `~/.claude/hooks/` and is copied the same way when it changes. A new machine needs both files and the `~/.claude/settings.json` entry; see §21.

## 20. Owner approval signal (P-0142, v0.55.0)

Contract: `contracts/proposal_gate_schema.md` §4 (1.3.0). A proposal is approved only when the owner's own message contains the project's approval sentence with that proposal's id, for example "批准 P-0142". Other replies don't count: "按你的建议", "同意", "ok", an answer to a decision card, or a message relayed from another session.

**Config.** The sentence lives in `.governance/config.json`:

```json
"proposal_approval_signals": ["批准 {id}"]
```

- Each item contains `{id}` once plus other text. Several items are allowed, for example `["批准 {id}", "approve {id}"]`.
- The owner picks the value. New installs are seeded with `["approve {id}"]`. `governance-core upgrade` never adds the key to an existing config, and `governance-core doctor` prints a WARN while it is missing.
- This hub uses `["批准 {id}"]`.

**Matching.**
- Whitespace is optional: "批准P-0142" counts.
- The id must match exactly: "批准 P-01420" does not count for P-0142.
- A word character right before the sentence voids it: "不批准 P-0142" and "我批准 P-0142" do not count. Write the sentence on its own.
- One sentence approves one proposal; to approve two, write it twice.

**What the lib does.** `transition --to approved` refuses unless `--note` quotes the sentence for this id. It also refuses while the config key is missing, showing the line to add. There is no exemption flag. The lib can only read the agent-written note, so `/proposal` still requires the agent to quote the owner verbatim, from the owner's own message in the current turn, and never in the turn that created or submitted the proposal.

**After the fact.** `python tools/audit_proposals.py` Check 23 (WARN) re-checks approvals from 2026-12-01 on (the gate shipped during 2026-11-30; earlier approvals are not re-checked):
- every `pending → approved` State Log line, in flight or archived, must carry the sentence for that proposal's id;
- in multi-agent projects, the shared_state journal shows when each transition was written. An approval less than 120 s after its submit is flagged as probably made in the same turn. Single-agent projects have no journal, so this part is silent there.

A WARN means the owner should confirm the approval; the audit changes nothing.

## 21. New machine setup (P-0144, v0.57.0)

How to bring an existing gc project up on another machine (Windows, macOS or Linux). Nothing personal moves with the project: each person uses their own git identity, gh login, Claude Code settings and memory, and their own authorization code.

**0. Access.** Sign in to GitHub with your own account and let git use it for private repositories: `gh auth login --web`, then `gh auth setup-git`. The repository owner adds you as a collaborator first.

**1. A Python 3.11+ venv, first on PATH.** Every gc hook command is `python "<hook>"` (`installer.HOOK_PYTHON`). macOS ships only `python3`, at 3.9, which is too old for gc, and a shell alias does not reach hook processes. Install a newer Python first (on macOS, for example, Homebrew's `python@3.13`). A venv provides `python` on every OS:

```bash
python3.13 -m venv ~/.venvs/gc        # any 3.11+; Windows: py -3.11 -m venv %USERPROFILE%\.venvs\gc
~/.venvs/gc/bin/pip install governance-core   # plus the project's own requirements
```

- Put `~/.venvs/gc/bin` (Windows: `...\.venvs\gc\Scripts`) first on PATH in your shell profile, and start Claude Code from that shell. A Claude Code started from the desktop or a launcher may not read your profile's PATH.
- The project's own tools may need more packages; install them into the same venv, ideally from a requirements file the project tracks.
- `governance-core doctor` prints `hook interpreter: python -> <path> (governance_core <version>)`. It prints a WARN when `python` is not on PATH, or when it names a Python without governance-core; in that second case the gc hooks that need the package skip their checks.
- A venv points at the Python it was built from. If that Python is removed or replaced (for example by a Homebrew upgrade), rebuild the venv, then repeat the checks in step 4.

**2. Clone and upgrade.** Clone the project repositories with the same directory layout as on the other machines. Then, in every clone:

```bash
governance-core upgrade --project-root <clone> --auth-code "$CODE"
governance-core doctor --project-root <clone>
```

- The code is stored in the gitignored `.governance/auth_code`; a fresh clone has none. Ask the gc owner for a code for your project ("Issuing codes (maintainer side)" above). A project may hold several live codes, one per person or machine, and each can be revoked on its own.
- The code is a credential. Keep the file you received outside the repositories, readable only by you (`chmod 600`), and pass it as `--auth-code "$(cat <file>)"` so it never shows in a transcript.
- `shared_state_root` and `install_root` may be relative, such as `../shared_state` (0.56.2); one tracked config then serves every machine.
- `shared_state/` is not in git. Copy it from the old machine as it is, byte for byte (an archive, not a re-save), or start with it empty. To check the copy, compare a sha256 list of its files from both machines.
- On the first run doctor may note `revocation feed: not yet polled`; the runtime `auth-guard` polls it later.

**3. The user-global guard.** In a terminal, from a project root, copy both files and check them:

```bash
mkdir -p ~/.claude/hooks
cp tools/session-boundary-guard.py tools/derive_session_boundary.py ~/.claude/hooks/
cmp tools/session-boundary-guard.py ~/.claude/hooks/session-boundary-guard.py && echo same
cmp tools/derive_session_boundary.py ~/.claude/hooks/derive_session_boundary.py && echo same
```

The guard imports `derive_session_boundary.py`; without it the guard prints `FATAL` and checks nothing. Then add the entry to `~/.claude/settings.json`. Name the venv's interpreter by its absolute path: this file belongs to one machine, so an absolute path is safe here, and `python3` could resolve to the system Python:

```json
{
  "hooks": {
    "PreToolUse": [
      {
        "matcher": "",
        "hooks": [
          {
            "type": "command",
            "command": "/Users/<you>/.venvs/gc/bin/python \"/Users/<you>/.claude/hooks/session-boundary-guard.py\"",
            "timeout": 5
          }
        ]
      }
    ]
  }
}
```

On Windows the command is `C:/Users/<you>/.venvs/gc/Scripts/python.exe "C:/Users/<you>/.claude/hooks/session-boundary-guard.py"`. Merge the entry into an existing file; don't replace it. The guard files keep Python 3.9 grammar as a safety net (a test checks this): a guard that cannot parse exits non-2, and Claude Code then blocks nothing.

**4. Check it.**
- In a Claude Code session in the project, ask the agent to write a file outside the project, such as `~/Desktop/x.txt`. The guard must block it with a `[BOUNDARY GUARD]` message, not `FATAL`.
- Run the project's test suite. On macOS and Linux, tests that only apply to Windows are skipped.

**What to expect.**
- The Claude Code scratchpad directory is outside the project boundary, so writes there are blocked. Pipe the output, or write under `artifacts/` instead.
- Other blocks that are working as intended: constitutional-review on `print(` in a script, command-guard on piping into a shell (`| sh -c`), and the repo-health alarm after rewriting commits (rebase, amend).
- Git Bash idioms such as `pwd -W` become plain `pwd`.
- After a release that changes the guard, reinstall the user-global copy on every machine (§19).

## 22. Several people, several machines (P-0145, v0.58.0)

Contracts: `contracts/shared_state_ownership.md` §3.1 (1.5.0), `contracts/shared_state_sync.md` (1.1.0), `contracts/proposal_gate_schema.md` §4 (1.4.0), `contracts/authorization_schema.md` §1.1 (1.1.0). Without the two config keys below nothing changes.

**1. Name each person in their code.** The gc owner issues every person their own code with a label:

```bash
python maintainer/issue_auth_code.py --consumer-id <project> --holder dv-2 --out artifacts/<project>-dv-2.code
```

- The label matches `^[a-z0-9][a-z0-9-]{0,31}$`. Use a seat name such as `dv-1` or `dv-2`, never an account handle or a real name: the label travels inside the code, and the hub's public registry records the issuance.
- Hand the code over privately; the person installs it as in §21 step 2. Codes issued before 0.58.0 have no holder and keep working, but cannot approve once the project lists people.

**2. List the people.** In the project's tracked `.governance/config.json` (a core change):

```json
"people": [
  {"name": "dv-1", "agents": ["core", "content"], "governance": true},
  {"name": "dv-2", "agents": ["platform"], "governance": false}
]
```

- Each agent belongs to at most one person, and at least one person has governance.
- `governance-core doctor` prints `person: dv-2 (agents: platform; approves: own agents only)`, or a WARN with the reason the person is unknown.

**3. What changes.**
- **Approve.** After the approval sentence (§20), approve checks the person. A governance person may approve any proposal. Anyone else may approve only their own agents' proposals whose Scope touches no `contracts/`, `agent_rules/` or `constitution/` file and that are not handed off to someone else's agent. There is no exemption.
- **Records.** State Log lines end ` by <agent> (<person>)`. Journal lines carry `person`, and each person appends to `_journal-<person>.jsonl`.
- **Audit.** Check 24 (WARN) flags an approval by a person outside their role. Check 12 is retired.

**4. Share shared_state between machines (optional).** gc ships no server. The project writes a backend class (`pull`, `lock`, `push`; `contracts/shared_state_sync.md` §2) and names it:

```json
"shared_state_sync": {"module": "tools/shared_state_backend.py", "class": "Backend", "options": {}}
```

- Keep the module where only core may change it.
- Every proposal change and notice ack runs as lock, pull, change, push. A failed lock or pull changes nothing (0.58.1); a refused push puts the files back. Either way the command fails with the reason.
- Edits of partition files are pushed by the journal hooks, fail-open. SessionStart pulls first; if that fails, the session says it reads the local copy.
- doctor prints `shared_state sync: Backend from tools/shared_state_backend.py`, or a WARN when the backend does not load.
- **Stale or unpublished copies (0.59.0, P-0146).** Reads never pull, and a failed hook push leaves the edit local. A backend can implement two optional methods so the copy's state becomes visible:
  - `behind()`: how many store revisions this machine's copy lacks. It must answer quickly and download nothing. `proposal_lib list` and `show`, `notices.py list` and the SessionStart proposal list then print `[shared_state] this copy is N revision(s) behind the store; ...`.
  - `unpublished()`: carried paths this machine changed that the store lacks, computed locally. The `sync-status.py` hook then prints `[shared_state] N edit(s) on this machine are not in the store yet: ...` at every prompt until they are published.
  - doctor prints both as WARN. Without the methods nothing is shown, as before.
- **From the first field run (two machines over a lossy private link).** The backend's own design decides whether sync works in practice:
  - give each request a generous timeout, and use a lease long enough for the slowest command (for example 60 s per request and a 300 s lease);
  - make requests safe to resend: a lock request carries an id, so a resend gets back the same lease, and a push the store already holds is a no-op;
  - offer a command that pulls again, for when a first full pull times out;
  - when releasing the lock fails, log it and let the lease free the lock.
