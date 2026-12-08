"""Shared utilities for the PreToolUse guards (scope / edit-write / data-source).

Every guard needs:
  - agent identity: which agent owns the clone this hook is installed in
  - block() helper that prints a uniform banner to stderr + exit 2
  - cross-repo path patterns (the project's other clones)

Identity (P-0129) is derived from .governance/config.json, NOT from the git
branch: the clone directory name is matched against agents[].clone_dir, and a
single-agent config resolves to its only agent. Identity therefore does not
change when a clone checks out another branch, and needs no git call. An
identity that cannot be resolved (config missing / malformed, clone not
registered) raises TopologyError; detect_role() maps it to UNRESOLVED_ROLE,
which guards treat as the most restricted role -- the 0.45.x fallback
"unknown branch -> core" granted full authority to every agent of a consumer
whose roles were absent from a hard-coded upstream table.

Stdlib-only and self-contained: fail-closed hooks must not import
governance_core (knowledge/governance/runtime-import-discipline.md). Tools
that need the agent identity (proposal_lib, regen_constitution, the
pre-commit gate) load THIS file by path, so there is one implementation.

Install: governance-core upgrade puts a copy in every clone (each guard
resolves _REPO_ROOT relative to its own clone).
"""
import json
import os
import re
import sys

# Role token for the agent named by config core_agent_name (governance
# authority: guards bypass their scope layers for it).
CORE_ROLE = "core"

# Role token for a clone whose identity cannot be resolved. No allow-list
# file can carry this name, so it is denied everything a role needs rules for.
UNRESOLVED_ROLE = "<unresolved>"


class TopologyError(Exception):
    """This clone's agent identity cannot be resolved from config.json."""


def hook_repo_root() -> str:
    """Return the root of the repo this module is installed in.

    Installed layout: <repo>/.claude/hooks/_guard_common.py. Package-source
    layout: <repo>/governance_core/hooks/_guard_common.py. Both are two
    levels below the repo root.
    """
    return os.path.normpath(
        os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
    )


def _root(repo_root: str) -> str:
    """Absolute, normalized `repo_root`; empty means the repo this module lives in.

    abspath matters for a relative argument: normpath('.') keeps '.', whose
    basename is '' -- identity would always be unresolved for detect_role('.').
    """
    return os.path.normpath(os.path.abspath(repo_root or hook_repo_root()))


def load_topology(repo_root: str) -> dict:
    """Load the agent topology from <repo_root>/.governance/config.json.

    Returns {"agents": [<agent dict>, ...], "core": <core_agent_name>}; each
    agent dict has at least non-empty str "name" and "clone_dir".

    Raises:
        TopologyError: config missing / unreadable / not an object, a
            required field missing or ill-typed, or core_agent_name not
            among agents[].name. Membership is tested explicitly (no
            fallback defaults, Art.4).
    """
    cfg_path = os.path.join(repo_root, ".governance", "config.json")
    try:
        with open(cfg_path, encoding="utf-8") as f:
            cfg = json.load(f)
    except FileNotFoundError:
        raise TopologyError(f"config not found: {cfg_path}") from None
    except (OSError, ValueError) as exc:
        raise TopologyError(f"config unreadable: {cfg_path} ({exc})") from None
    if not isinstance(cfg, dict):
        raise TopologyError(f"config is not a JSON object: {cfg_path}")
    for key in ("agents", "core_agent_name"):
        if key not in cfg:
            raise TopologyError(f"config has no '{key}': {cfg_path}")
    agents = cfg["agents"]
    if not isinstance(agents, list) or not agents:
        raise TopologyError(f"config 'agents' must be a non-empty list: {cfg_path}")
    for agent in agents:
        if (not isinstance(agent, dict)
                or "name" not in agent or "clone_dir" not in agent
                or not isinstance(agent["name"], str)
                or not isinstance(agent["clone_dir"], str)
                or not agent["name"] or not agent["clone_dir"]):
            raise TopologyError(
                f"config agents[] entry needs non-empty 'name' and "
                f"'clone_dir': {agent!r}"
            )
    core = cfg["core_agent_name"]
    if core not in {a["name"] for a in agents}:
        raise TopologyError(
            f"core_agent_name {core!r} is not one of agents[].name"
        )
    return {"agents": agents, "core": core}


def _resolve(root: str) -> tuple:
    """Return (agent name, topology) for the clone at normalized `root`."""
    topo = load_topology(root)
    agents = topo["agents"]
    if len(agents) == 1:
        return agents[0]["name"], topo
    clone = os.path.basename(root).lower()
    for agent in agents:
        if agent["clone_dir"].lower() == clone:
            return agent["name"], topo
    registered = ", ".join(a["clone_dir"] for a in agents)
    raise TopologyError(
        f"clone directory '{os.path.basename(root)}' is not registered in "
        f"config agents[].clone_dir ({registered})"
    )


def resolve_agent(repo_root: str = "") -> str:
    """Return the agent name that owns the clone at `repo_root`.

    Rules, in order: a single-agent config -> its only agent; otherwise the
    agent whose clone_dir equals the clone directory name (case-insensitive).

    Args:
        repo_root: clone root; empty -> the repo this module is installed in.

    Raises:
        TopologyError: identity cannot be resolved (see load_topology).
    """
    return _resolve(_root(repo_root))[0]


def detect_role(repo_root: str = "") -> str:
    """Return the guard role for the clone at `repo_root`.

    CORE_ROLE for the config's core agent, the agent name for any other
    agent, UNRESOLVED_ROLE when identity cannot be resolved (fail-closed:
    the caller treats it as the most restricted role).

    Args:
        repo_root: clone root; empty -> the repo this module is installed in
            (the hook's own clone, never the process cwd).
    """
    try:
        name, topo = _resolve(_root(repo_root))
    except TopologyError:
        return UNRESOLVED_ROLE
    return CORE_ROLE if name == topo["core"] else name


def identity_failure(repo_root: str = "") -> str:
    """Return why identity resolution fails for `repo_root` ("" if it works)."""
    try:
        _resolve(_root(repo_root))
    except TopologyError as exc:
        return str(exc)
    return ""


def sibling_clone_patterns(repo_root: str = "") -> list:
    """Return Bash cross-repo block patterns for this project's other clones.

    For each other non-core clone <c> sitting next to this clone under the
    project directory <p>: '<p>/<c>' (matches absolute paths in Windows and
    POSIX drive forms, and ../../<p>/<c>) and '../<c>' (sibling-relative).
    Lowercased, '/'-separated, matched as substrings of the normalized
    command. Derived from the real clone location, so it holds whether
    config install_root names the project's parent or the clones' parent
    (P-0129 F7).

    The core clone is not listed: business clones legitimately reference
    core (centrally referenced hooks / tools) -- the policy of the original
    literal table, unchanged. Edit/Write into core stays blocked by
    edit-write-guard's path-prefix check. Returns [] when the topology is
    unresolvable; detect_role() reports that failure to the guard.
    """
    root = _root(repo_root)
    try:
        topo = load_topology(root)
    except TopologyError:
        return []
    own = os.path.basename(root).lower()
    project = os.path.basename(os.path.dirname(root)).lower()
    patterns = []
    for agent in topo["agents"]:
        clone = agent["clone_dir"].lower()
        if agent["name"] == topo["core"] or clone == own:
            continue
        patterns.append(f"{project}/{clone}")
        patterns.append(f"../{clone}")
    return patterns


# Cross-repo patterns blocked for non-core agents. shared_state/ is
# intentionally absent: writes there are judged per path by
# shared_state_access() below (P-0135).
CROSS_REPO_PATTERNS = sibling_clone_patterns()


# ---------------------------------------------------------------------------
# shared_state ownership (P-0135; contracts/shared_state_ownership.md §2).
# Every agent's partitions are proposals/<agent>/** plus the config
# `shared_state_partitions` templates; ledger, lock, journal and notices
# (plus config `shared_state_lib_only`) are written only by the libs.
# ---------------------------------------------------------------------------

PROPOSAL_PARTITION = "proposals/{agent}/**"
LIB_ONLY_PATTERNS = ("proposals/_id_ledger.json*", "_journal*", "notices/**")


def _config(repo_root: str) -> dict:
    """The clone's config.json as a dict ({} when unreadable)."""
    try:
        with open(os.path.join(repo_root, ".governance", "config.json"),
                  encoding="utf-8") as f:
            cfg = json.load(f)
    except (OSError, ValueError):
        return {}
    return cfg if isinstance(cfg, dict) else {}


def _str_list(cfg: dict, key: str) -> list:
    """Optional list-of-str config value ([] when absent or ill-typed)."""
    value = cfg[key] if key in cfg else []
    if not isinstance(value, list):
        return []
    return [v.replace("\\", "/").strip("/") for v in value
            if isinstance(v, str) and v.strip()]


def native_path(path: str) -> str:
    """`path` with a Git Bash drive prefix (/c/...) turned into C:/... on Windows."""
    if os.name == "nt" and len(path) >= 3 and path[0] == "/" and path[2] == "/" \
            and path[1].isalpha():
        return f"{path[1]}:/{path[3:]}"
    return path


def shared_state_root(repo_root: str = "") -> str:
    """Absolute shared_state root of the project (config `shared_state_root`).

    Falls back to the historical layout `<clone>/../shared_state` only when the
    config does not name one, so a malformed config never turns the guard off.
    """
    root = _root(repo_root)
    cfg = _config(root)
    value = cfg["shared_state_root"] if "shared_state_root" in cfg else None
    if isinstance(value, str) and value.strip():
        path = native_path(value.strip())
        if not os.path.isabs(path):
            path = os.path.join(root, path)
        return os.path.normpath(path)
    return os.path.normpath(os.path.join(root, "..", "shared_state"))


def _matches(rel: str, pattern: str, fold: bool = False) -> bool:
    """`pattern` (`dir/**`, or an fnmatch glob) matches shared_state-relative `rel`.

    The OS's own compare (os.path.normcase: case-insensitive on Windows);
    with `fold`, case-insensitive on every OS (P-0144: for the
    classifications that lead to a block, since macOS volumes are
    case-insensitive too).
    """
    import fnmatch
    if fold or os.path.normcase("A") == "a":
        rel, pattern = rel.lower(), pattern.lower()
    if pattern.endswith("/**"):
        prefix = pattern[:-3]
        return rel == prefix or rel.startswith(prefix + "/")
    return fnmatch.fnmatchcase(rel, pattern)


def partition_patterns(agent: str, repo_root: str = "") -> list:
    """shared_state-relative patterns of `agent`'s partitions."""
    templates = [PROPOSAL_PARTITION] + _str_list(_config(_root(repo_root)),
                                                 "shared_state_partitions")
    return [t.replace("{agent}", agent) for t in templates]


def shared_state_access(target: str, role: str, repo_root: str = "") -> tuple:
    """Classify a write to absolute path `target` by agent `role`.

    Returns (kind, rel): kind is "outside" (not under shared_state), "own"
    (one of `role`'s partitions), "lib-only" (ledger / lock / journal /
    notices / config shared_state_lib_only: libs only), "foreign" (another
    agent's partition; rel names it) or "other" (any other shared_state
    path). rel is the path relative to the shared_state root, '/'-separated.
    """
    root = _root(repo_root)
    base = os.path.normpath(os.path.abspath(shared_state_root(root)))
    tgt = os.path.normpath(os.path.abspath(native_path(target)))
    base_cmp, tgt_cmp = os.path.normcase(base), os.path.normcase(tgt)
    exact = tgt_cmp == base_cmp or tgt_cmp.startswith(base_cmp + os.sep)
    # P-0144: a case variant of the root (macOS volumes are case-insensitive,
    # normcase is not) is still shared_state, but it may only be classified
    # for a block: never "own".
    folded = exact or (tgt_cmp.lower() == base_cmp.lower()
                       or tgt_cmp.lower().startswith(base_cmp.lower() + os.sep))
    if not folded:
        return "outside", ""
    rel = tgt[len(base):].lstrip("\\/").replace("\\", "/")
    lib_only = list(LIB_ONLY_PATTERNS) + _str_list(_config(root), "shared_state_lib_only")
    if any(_matches(rel, p, fold=True) for p in lib_only):
        return "lib-only", rel
    if exact and any(_matches(rel, p) for p in partition_patterns(role, root)):
        return "own", rel
    try:
        names = [a["name"] for a in load_topology(root)["agents"]]
    except TopologyError:
        names = []
    for name in names:
        if name != role and any(_matches(rel, p, fold=True)
                                for p in partition_patterns(name, root)):
            return "foreign", rel
    return "other", rel


# Commands whose path arguments are written (all of them), and those that
# write only their last argument. `sed` writes its files only with -i.
WRITES_ALL_ARGS = {"mv", "rm", "rmdir", "touch", "mkdir", "ln", "tee",
                   "truncate", "unlink", "chmod"}
WRITES_LAST_ARG = {"cp", "install"}
SHELL_SEPARATORS = {";", "&&", "||", "|", "&", "|&"}
SHELL_REDIRECTS = {">", ">>", ">|", "&>", "&>>", ">&"}


def shell_segments(command: str) -> list:
    """Split `command` into simple commands (token lists), quotes honoured."""
    import shlex
    try:
        lex = shlex.shlex(command, posix=True, punctuation_chars=True)
        lex.whitespace_split = True
        tokens = list(lex)
    except ValueError:  # unbalanced quotes: fall back to a plain split
        tokens = command.split()
    segments, cur = [], []
    for tok in tokens:
        if tok in SHELL_SEPARATORS:
            segments.append(cur)
            cur = []
        else:
            cur.append(tok)
    segments.append(cur)
    return [s for s in segments if s]


def shell_write_targets(command: str, cwd: str) -> list:
    """Absolute paths a shell `command` would write (redirects + write
    commands), resolved against `cwd` and any `cd` before them (P-0135).

    Heuristic by design: writes from scripts or $VARS are not seen here --
    the SessionStart change detection covers those. One implementation for
    scope-guard (block decision) and the own-write journal hooks (P-0138).
    """
    targets = []
    here = cwd
    for seg in shell_segments(command):
        words = []
        i = 0
        while i < len(seg):
            if seg[i] in SHELL_REDIRECTS and i + 1 < len(seg):
                targets.append((here, seg[i + 1]))
                i += 2
                continue
            words.append(seg[i])
            i += 1
        while words and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0]):
            words.pop(0)
        if not words:
            continue
        name = os.path.basename(words[0])
        args = [w for w in words[1:] if not w.startswith("-")]
        if name == "cd":
            if args:
                here = os.path.join(here, native_path(os.path.expanduser(args[0])))
            continue
        if name in WRITES_ALL_ARGS:
            targets += [(here, a) for a in args]
        elif name in WRITES_LAST_ARG:
            targets += [(here, a) for a in args[-1:]]
        elif name == "sed" and any(w.startswith("-i") or w == "--in-place"
                                   for w in words[1:]):
            targets += [(here, a) for a in args[1:]]
        elif name == "dd":
            targets += [(here, w[3:]) for w in words[1:] if w.startswith("of=")]
    return [os.path.normpath(os.path.join(base, native_path(os.path.expanduser(t))))
            for base, t in targets]


# P-0140 (contracts/execution_files.md): files that decide what Claude Code
# runs for an agent -- its guards and their wiring, and the definitions Claude
# Code loads and may execute from. Non-core agents never write them.
EXECUTION_FILES = {
    ".claude": "guard",
    ".claude/settings.json": "guard",
    ".claude/settings.local.json": "guard",
    ".claude/skills": "skill",
    ".mcp.json": "mcp",
}
EXECUTION_TREES = (
    (".claude/hooks", "guard"),
    (".claude/agents", "agent"),
    (".claude/commands", "command"),
    (".claude/workflows", "workflow"),
)
# The same definitions under the user-level ~/.claude/ reach every project on
# the machine, and user-level agent hooks run without the folder-trust prompt.
# Claude Code also runs from its own state there: plugins (hooks, MCP servers,
# agents), the shell snapshot sourced before each Bash command, the session
# env files and the session daemon.
USER_EXECUTION_TREES = (
    (".claude/plugins", "plugin"),
    (".claude/shell-snapshots", "harness"),
    (".claude/session-env", "harness"),
    (".claude/daemon", "harness"),
)
# gc's learned skills are flat .md files; Claude Code loads a skill only from
# .claude/skills/<name>/SKILL.md, so learned/ stays writable except SKILL.md.
LEARNED_SKILLS_DIR = "learned"
EXECUTION_FRONTMATTER_KEYS = ("hooks", "mcpservers", "permissionmode", "allowed-tools")
_FRONTMATTER_KEY = re.compile(r"""^["']?([A-Za-z][\w-]*)["']?\s*:""")
_INLINE_INJECTION = re.compile(r"(?<![`\\])!`[^`\n]+`")
_FENCED_INJECTION = re.compile(r"^\s*```!", re.MULTILINE)


def _norm_parts(rel: str) -> list:
    """Lower-cased components of relative path `rel`; on Windows each loses
    trailing dots and spaces, as the file system drops them."""
    parts = [p for p in rel.replace("\\", "/").lower().split("/") if p not in ("", ".")]
    if os.name == "nt":
        parts = [p if p == ".." else (p.rstrip(". ") or p) for p in parts]
    return parts


def execution_file_kind(rel: str):
    """Execution-file kind of clone-relative path `rel`, or None.

    Kinds: guard / agent / command / workflow / skill / mcp / nested
    (contracts/execution_files.md §1). Compared case-insensitively; on Windows
    trailing dots and spaces of each component are dropped, as the file system
    drops them. A path outside the clone ('..') is None.
    """
    parts = _norm_parts(rel)
    if not parts or parts[0] == "..":
        return None
    path = "/".join(parts)
    if path in EXECUTION_FILES:
        return EXECUTION_FILES[path]
    for tree, kind in EXECUTION_TREES:
        if path == tree or path.startswith(tree + "/"):
            return kind
    if parts[0] != ".claude" and ".claude" in parts[1:]:
        return "nested"
    if parts[:2] == [".claude", "skills"]:
        below = parts[2:]
        if below[-1] == "skill.md":
            return "skill"
        if len(below) >= 2 and below[0] != LEARNED_SKILLS_DIR:
            return "skill"
    return None


def user_execution_file_kind(rel: str):
    """Execution-file kind of `rel`, a path relative to the user's home, or None.

    Only ~/.claude/ counts (contracts/execution_files.md §1): the clone kinds
    apply there too, plus USER_EXECUTION_TREES (plugin / harness).
    """
    parts = _norm_parts(rel)
    if not parts or parts[0] != ".claude":
        return None
    kind = execution_file_kind(rel)
    if kind is not None:
        return kind
    path = "/".join(parts)
    for tree, tree_kind in USER_EXECUTION_TREES:
        if path == tree or path.startswith(tree + "/"):
            return tree_kind
    return None


def _relative_to(root: str, target: str):
    """`target` relative to `root` (both resolved), or None when outside it.

    Case-insensitive on every OS (P-0144): it only serves execution-file
    classification, which leads to a block.
    """
    root_cmp, tgt_cmp = os.path.normcase(root).lower(), os.path.normcase(target).lower()
    if not tgt_cmp.startswith(root_cmp.rstrip(os.sep) + os.sep):
        return None
    return target[len(root):].lstrip("\\/")


def execution_target_kind(target: str, repo_root: str = "", home: str = ""):
    """Execution-file kind a write to absolute `target` would hit, or None.

    Checked in this clone, then under the user-level ~/.claude/ (`home`
    defaults to the user's home directory). realpath on every side resolves
    symlinks and Windows short names, so an alias of .claude/ cannot hide
    the target.
    """
    tgt = os.path.realpath(native_path(target))
    rel = _relative_to(os.path.realpath(_root(repo_root)), tgt)
    kind = execution_file_kind(rel) if rel is not None else None
    if kind is None:
        home_rel = _relative_to(os.path.realpath(home or os.path.expanduser("~")), tgt)
        kind = user_execution_file_kind(home_rel) if home_rel is not None else None
    return kind


def execution_markers(text: str, kind: str) -> list:
    """Execution markers in a definition file's text (contracts/execution_files.md §3).

    Frontmatter keys hooks / mcpServers / permissionMode / allowed-tools for
    kinds agent, command and skill; ``!`cmd` `` and ```! blocks for command
    and skill. Returns the markers found, in order, without duplicates.
    """
    lines = text.lstrip("﻿").replace("\r\n", "\n").split("\n")
    found = []
    body = lines
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                if kind in ("agent", "command", "skill"):
                    for line in lines[1:i]:
                        m = _FRONTMATTER_KEY.match(line)
                        if m and m.group(1).lower() in EXECUTION_FRONTMATTER_KEYS:
                            found.append(m.group(1))
                body = lines[i + 1:]
                break
    if kind in ("command", "skill"):
        rest = "\n".join(body)
        if _INLINE_INJECTION.search(rest):
            found.append("!`cmd`")
        if _FENCED_INJECTION.search(rest):
            found.append("```!")
    return list(dict.fromkeys(found))


# P-0143 (contracts/execution_files.md §6): execution files the owner approved
# for one business agent, bound to exact content. Core clone's config:
#   "execution_file_pins": {"<agent>": {"<clone-relative path>": "<git blob id>"}}
# Guards and nested .claude/ are never pinnable: they must equal core's.
PIN_KINDS = ("agent", "command", "skill", "workflow", "mcp")
_BLOB_ID = re.compile(r"^[0-9a-f]{40}(?:[0-9a-f]{24})?$")


class PinError(ValueError):
    """Config execution_file_pins is malformed."""


def execution_file_pins(cfg: dict) -> dict:
    """Validated config `execution_file_pins` as {agent: {path: blob id}}.

    Optional: absent means no pins. Raises PinError when the value is not an
    object, an agent is unknown or the core agent, a path is not a pinnable
    execution file (PIN_KINDS) or repeats another path of the same agent
    case-insensitively, or a blob id is not lowercase hex.
    """
    if "execution_file_pins" not in cfg:
        return {}
    raw = cfg["execution_file_pins"]
    if not isinstance(raw, dict):
        raise PinError("config execution_file_pins must be an object "
                       "{agent: {clone-relative path: git blob id}}")
    names = ({a["name"] for a in cfg["agents"] if isinstance(a, dict) and "name" in a}
             if "agents" in cfg and isinstance(cfg["agents"], list) else set())
    core = cfg["core_agent_name"] if "core_agent_name" in cfg else None
    pins = {}
    for agent, table in raw.items():
        if agent not in names or agent == core:
            raise PinError(f"execution_file_pins: {agent!r} is not a business agent "
                           f"of this config")
        if not isinstance(table, dict):
            raise PinError(f"execution_file_pins[{agent!r}] must be an object "
                           f"{{path: git blob id}}")
        seen = set()
        for path, blob in table.items():
            kind = execution_file_kind(path) if isinstance(path, str) else None
            if kind not in PIN_KINDS:
                raise PinError(f"execution_file_pins[{agent!r}]: {path!r} is not a "
                               f"pinnable execution file (kinds {', '.join(PIN_KINDS)}; "
                               f"hooks, settings and nested .claude/ must equal core's)")
            key = "/".join(_norm_parts(path))
            if key in seen:
                raise PinError(f"execution_file_pins[{agent!r}]: {path!r} is listed twice")
            seen.add(key)
            if not isinstance(blob, str) or not _BLOB_ID.match(blob):
                raise PinError(f"execution_file_pins[{agent!r}][{path!r}] must be a "
                               f"lowercase git blob id (git hash-object <path>)")
        pins[agent] = dict(table)
    return pins


def pinned_blob(pins: dict, agent: str, rel: str):
    """The blob id pinned for `agent`'s clone-relative `rel`, or None.

    `pins` comes from execution_file_pins(); paths compare case-insensitively,
    as execution_file_kind does.
    """
    if agent not in pins:
        return None
    key = "/".join(_norm_parts(rel))
    for path, blob in pins[agent].items():
        if "/".join(_norm_parts(path)) == key:
            return blob
    return None


def block(guard_name: str, reason: str, detail: str) -> None:
    """Print a uniform block banner to stderr and sys.exit(2).

    Both guards use the same banner format so user sees a consistent
    diagnostic regardless of which guard fired.
    """
    sys.stderr.write("\n")
    sys.stderr.write("=========================================\n")
    sys.stderr.write(f"[{guard_name}] {reason}\n")
    sys.stderr.write("=========================================\n")
    sys.stderr.write("\n")
    sys.stderr.write(detail + "\n")
    sys.stderr.write("\n")
    sys.exit(2)


def own_repo_pattern(hook_file: str) -> str:
    """Return the cross-repo pattern matching the hook's own repo.

    Used by scope-guard to skip blocking when a Bash command references
    its own clone (which is legitimate; only OTHER clones are off-limits).

    Args:
        hook_file: __file__ of the calling hook script.
    """
    # Hook lives at <repo>/.claude/hooks/<name>.py
    repo_root = os.path.normpath(
        os.path.join(os.path.dirname(os.path.abspath(hook_file)), "..", "..")
    )
    install_root_name = os.path.basename(os.path.dirname(repo_root)).lower()
    return f"{install_root_name}/{os.path.basename(repo_root).lower()}"
