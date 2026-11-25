# Contract: Execution files in multi-agent projects

**Version**: 1.0.0
**Status**: active
**Owner**: core
**Consumers**:
- `hooks/_guard_common.py` (`execution_file_kind`, `user_execution_file_kind`, `execution_target_kind`, `execution_markers`);
- `hooks/edit-write-guard.py`, `hooks/scope-guard.py` (prevention);
- `tools/check_scope.py` (pre-commit gate and branch audit);
- `tools/sync_infra.py` (detection, run by core);
- `tools/candidate.py` (hub promote check);
- `tools/session-boundary-guard.py` (`USER_DATA_ALLOW`, user-global copy, §1.2);
- `clauses/art_12_scope_enforcement.md` §2.

An execution file decides what Claude Code runs for an agent. It is either one of the agent's own guards and their wiring, or a definition that Claude Code loads and may execute: hooks, MCP servers, permission modes, pre-approved tools, shell injection. Non-core agents never write execution files; core does (P-0140).

## 0. Threat model

- **Actors** are the same as in `shared_state_ownership.md` §0: Claude Code sessions running as one OS user.
- **What is at stake.** A command in a frontmatter hook, an inline MCP server, or a ``!`cmd` `` injection runs outside every PreToolUse guard. A changed guard script that fails to run exits non-zero but not 2, which Claude Code treats as non-blocking. Either way, one write gives the writer unguarded execution.
- **Three layers.**
  - **Prevention** on the Edit/Write tools and on the shell writes the guards parse (§2).
  - **Detection** by core from its own clone, which business agents cannot write (§4).
  - **Supply chain:** the hub refuses candidates that carry execution content (§5).
- **Single-agent projects** (`agents` length 1) are unaffected. The only agent is core.

## 1. Path set

Paths are clone-relative, `/`-separated, and compared case-insensitively (Windows file systems are). `execution_file_kind(rel)` returns the kind, or None.

| kind | paths |
|------|-------|
| `guard` | `.claude` itself; `.claude/hooks` and everything under it; `.claude/settings.json`; `.claude/settings.local.json` |
| `agent` | `.claude/agents` and everything under it |
| `command` | `.claude/commands` and everything under it |
| `workflow` | `.claude/workflows` and everything under it |
| `skill` | `.claude/skills` itself; any file named `SKILL.md` under it; anything inside a skill directory `.claude/skills/<d>/` other than `learned` |
| `mcp` | `.mcp.json` |
| `nested` | any path with a `.claude` segment after the first segment |

Not execution files:
- the rest of `.claude/`: flat guides `.claude/skills/<x>.md`, learned skills and their usage data under `.claude/skills/learned/`, caches;
- every path outside `.claude/`, other than `.mcp.json` and nested `.claude/`.

Claude Code discovers skills only as `.claude/skills/<name>/SKILL.md`, so flat files are not loaded as skills.

### 1.1 User level

The user-level `~/.claude/` reaches every project on the machine, and Claude Code runs a user-level agent's hooks without the folder-trust prompt. `user_execution_file_kind(rel)` takes a path relative to the user's home. Only paths under `.claude/` count. Every kind in the table above applies there too, plus:

| kind | paths |
|------|-------|
| `plugin` | `.claude/plugins` and everything under it (plugin hooks, MCP servers, agents, commands, skills) |
| `harness` | `.claude/shell-snapshots`, `.claude/session-env` and `.claude/daemon`, and everything under them. These hold Claude Code's own shell and session state: the shell snapshot is sourced before each Bash command. |

The rest of `~/.claude/` is not an execution file: project memory and transcripts under `.claude/projects/`, plans, logs, caches, file history. `execution_target_kind(target, repo_root, home)` checks an absolute target in the clone first, then under `home` (default: the user's home).

### 1.2 User level, every session

§1.1 binds business agents. For every session on the machine, core and single-agent projects included, the user-global session-boundary-guard allows writes under `~/.claude/` only to user data (P-0141). `USER_DATA_ALLOW` lists it, relative to `~/.claude/`:

| entry | covers |
|-------|--------|
| `projects/` | project memory and transcripts |
| `plans/`, `todos/`, `file-history/` | plan files, todo lists, file history |
| `cache/` | caches, including the repo-health alarm the owner clears with `rm` |
| `agent-memory/` | sub-agent memory |
| `keybindings.json`, `hook-payload-debug.log` | these two files only |

An entry ending in `/` covers that directory and everything below it. Everything else under `~/.claude/` is blocked as a critical path, override or not: agents, commands, skills, hooks, plugins, shell and session state, `CLAUDE.md`, output styles, `.credentials.json`. So is `~/.claude.json`. The list is default-deny: a location a later Claude Code release adds is blocked until it is listed. The owner changes user-level configuration with `!`.

## 2. Prevention

For a non-core role:
- **edit-write-guard** (Edit, Write, MultiEdit, NotebookEdit) blocks a target whose kind is not None, in the clone or at user level (§1.1).
- **scope-guard** (Bash) blocks every parsed write target (`_guard_common.shell_write_targets`) whose kind is not None, in the clone or at user level. `~` in a target is expanded.

Both run before the allow rules and before edit-write-guard's exemption for the rest of `~/.claude/`, so neither ever grants an execution file. Core is unrestricted. An unresolved identity is already blocked (P-0129).

**Pre-commit gate** (`check_scope.py --staged-only`): a staged execution file is a violation (`EXECUTION_FILE(<kind>)`) unless it is identical to the core ref. In a merge, it also passes when it is staged as the merged-in commit has it and no commit outside core history touched it.

**Branch audit** (`check_scope.py --audit-branch`, `shared_state_ownership.md` §1): an execution file never passes by the allow rules. It passes only as core content, or when it is deleted and absent at the core tip. The violation carries `"kind"`.

## 3. Execution markers

`execution_markers(text, kind)` returns the markers found in a definition file's text:
- **Frontmatter keys** (kinds `agent`, `command`, `skill`). The frontmatter is the YAML between a leading `---` line and the next `---` line. The markers are the top-level keys `hooks`, `mcpServers`, `permissionMode` and `allowed-tools`, compared case-insensitively.
- **Shell injection** (kinds `command`, `skill`):
  - an inline ``!`cmd` ``, meaning a `!` not preceded by a backtick or a backslash, followed by a backtick span on the same line;
  - a fenced block that opens with ```` ```! ````.

Prose such as "a `!` command" is not a marker, because its `!` is preceded by a backtick.

## 4. Detection (sync_infra, run by core)

These checks are per business clone, read-only, and run in core's `/wrap-up` Step 5.
The hooks folder is compared recursively, `_gc_auth/` included. `__pycache__/` is skipped (compiled per clone; §2 blocks writes there), and so are dotfiles other than `.py` (hook runtime state such as `.direction_check_ts`).
- **`hook-integrity` FAIL.** A file in core's `.claude/hooks/` is missing from the clone's, or differs from core's copy (line endings ignored). The fix is to run `governance-core upgrade --project-root <clone>`. Intended changes are made in gc's package source.
- **`hook-extra`.** A file in the clone's `.claude/hooks/` does not exist in core's. A `.py` file is FAIL, because a guard that puts its folder on `sys.path` could import it in place of a stdlib module. Any other file is WARN.
- **`exec-content` FAIL**, for a path not matched by config `execution_file_allow`:
  - an `agent`, `command` or `skill` `.md` file with a marker (§3);
  - any `SKILL.md`, any `workflow` file, `.mcp.json`, or any nested `.claude/` directory in the clone (the directory path is reported and checked against the allow list);
  - a hook entry in the clone's `.claude/settings.json` or `.claude/settings.local.json` that is not gc's installer form (`type: command`, command `python "${CLAUDE_PROJECT_DIR}/.claude/hooks/<file>"`, `<file>` in core's hooks manifest). A `"_managed"` tag does not make an entry gc's own. The path checked against the allow list is the settings file. An entry pointing outside the clone is already the `foreign-hook-ref` FAIL.
- The walk covers the whole clone except `.git/`.

## 5. Supply chain (hub)

`candidate.py promote --decision promoted` refuses an envelope when any `.md` payload has a marker. Every marker kind counts here, frontmatter and injection alike, whatever the candidate kind. A hook candidate's code is reviewed as before. A package test asserts that no shipped file under `agents/`, `commands/` or `skills/` has a marker.

## 6. Config

`execution_file_allow`: an optional list in `.governance/config.json` of clone-relative paths or fnmatch globs, compared case-insensitively. These are files the owner approved to carry execution content. The default is empty. Only §4 reads it; prevention ignores it. Core adds an entry on the owner's word.

## 7. Known limits

- **Writes that bypass the guards.** The guards do not see writes made by interpreters (a script, `node -e`, PowerShell cmdlets), by MCP tools or by hook processes. §4 detects the effect at core's next wrap-up. Until then, a broken guard stays broken.
- **MCP tool calls** are not guarded (P-0140 OQ3, deferred). Which tools an agent has is set in files that are core-only under §1.
- **Nested skill directories under `learned/`.** A business agent can write `learned/<d>/<file>` unless the file is named `SKILL.md`. §4 still reports any `SKILL.md`.
- **User level, writes the guards do not parse.** §1.2 covers the writes session-boundary-guard parses: Edit/Write paths and the shell patterns it recognizes. A session can still write `~/.claude/` through an interpreter script, an MCP tool or a hook process.
- **The user-global guard is installed by hand.** §1.2 holds on a machine only once the owner has copied the hook into `~/.claude/hooks/`. `governance-core upgrade` does not touch that copy.
- **User level is a listed set for business agents.** §1.1 lists the locations known on 2026-11-20 for edit-write-guard and scope-guard. §1.2 is default-deny, so a newer location is still blocked there.
- **No detection at user level.** §4 reads only clones; nothing re-checks `~/.claude/` after the fact.
- **Settings keys other than `hooks`.** Command-bearing settings such as a status line are covered by §2 only; §4 checks hook entries. An allow-listed settings file is not checked at all.
- **Bytecode.** §4 does not compare `__pycache__/`; a planted `.pyc` is stopped by §2 only.

## 8. Versioning

SemVer. Minor = a new kind, path or marker. Major = a change to who may write execution files (needs a `proposals/` entry).

**Changes.**
- **1.0.0** (P-0140, P-0141): initial version.
