# -*- coding: utf-8 -*-
"""Check that every business clone is wired the one way (P-0137).

There is one wiring model. `governance-core upgrade --project-root <clone>`
installs gc-managed files into each clone and registers every gc hook
clone-locally (`${CLAUDE_PROJECT_DIR}/.claude/hooks/...`). Tracked project
files reach the clones through the `/sync-repos` merge. This tool no longer
copies or rewires anything. It reads each clone and reports what is off.

Clones are found next to the core clone: `<core clone's parent>/<clone_dir>`,
the same rule as audit_hooks and check_agent_roles. Config `install_root` is
not used: in a nested `<root>/<project>/<clone>` layout it names the
project's parent, and the old copy-and-rewire tool silently skipped every
clone there.

Checks per business clone:
  FAIL clone-missing       the configured clone directory does not exist
  FAIL settings-missing    no readable .claude/settings.local.json
  FAIL foreign-hook-ref    a hook command points outside this clone
  FAIL hook-unregistered   a hook in the clone's hooks_manifest.json is not
                           registered clone-locally
  WARN wide-allow          a wide permissions.allow entry from the
                           destructive-command hardening list is present
  WARN copy-drift          a file in always_copy_files differs from core's
                           (line endings ignored)

Execution files (P-0140, contracts/execution_files.md §4):
  FAIL hook-integrity      a file in the clone's .claude/hooks/ differs from
                           core's copy (line endings ignored), or one of
                           core's is missing
  FAIL hook-extra          a .py file in the clone's .claude/hooks/ that core
                           does not have (a guard could import it); WARN for
                           any other extra file
  FAIL exec-content        execution content core has not pinned for the
                           clone's agent: a definition with an execution
                           marker, a SKILL.md, a workflow, .mcp.json, a nested
                           .claude/, or a hook entry in a settings file other
                           than gc's own
  FAIL pin-mismatch        a file pinned in config execution_file_pins for
                           the clone's agent is missing or its git blob id
                           differs from the pin (P-0143)
  WARN allow-retired       config still has execution_file_allow, which
                           P-0143 retired; it is ignored
  WARN pins-uncommitted    execution_file_pins are not committed on core's
                           branch as they stand, so check_scope (which reads
                           the committed config) does not see them yet

Usage:
    python tools/sync_infra.py [--project-root <core clone>] [--agent X] [--json]

Exit codes: 0 = no FAIL, 1 = at least one FAIL, 2 = the check could not run.
`--execute` (the retired copy-and-rewire mode) is refused with exit 2.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

CORE_ROOT = Path(__file__).resolve().parent.parent
_HERE = Path(__file__).resolve().parent

# Wide allow entries narrowed by the destructive-command hardening
# (harden_destructive_command_guard §2.5): wide entry -> suggested narrow ones.
WIDE_ALLOW = {
    "Bash(rm:*)": ["Bash(rm /tmp/*)", "Bash(rm -f /tmp/*)",
                   "Bash(rm -f ~/.claude/cache/*)", "Bash(rm -f *.tmp)",
                   "Bash(rm -f *.log)"],
    "Bash(del:*)": ["Bash(del /q *.tmp)"],
    "Bash(powershell:*)": ["Bash(powershell -NoProfile -Command Get-*)",
                           "Bash(powershell -NoProfile -Command Test-Path*)",
                           "Bash(powershell -NoProfile -Command Select-String*)"],
    "Bash(pwsh:*)": ["Bash(pwsh -NoProfile -Command Get-*)",
                     "Bash(pwsh -NoProfile -Command Test-Path*)",
                     "Bash(pwsh -NoProfile -Command Select-String*)"],
}

# Used for the drift WARN when the project has no .governance/sync_files.json
# (P-0059 Phase 2.3b kept this list as the fallback).
FALLBACK_ALWAYS_COPY_FILES = [
    "constitution/total.md",
    ".claude/hooks/edit-write-guard.py",
    ".claude/hooks/scope-guard.py",
    ".claude/hooks/data-source-guard.py",
    ".claude/hooks/_guard_common.py",
    "contracts/__init__.py",
    "contracts/versions.json",
    "knowledge/governance/resource-layer-hardening.md",
]

RETIRED_EXECUTE = ("[FAIL] sync_infra no longer copies or rewires (P-0137). "
                   "Distribute with /sync-repos (tracked files) and "
                   "`governance-core upgrade --project-root <clone>` in each "
                   "clone (gc files and hook wiring); then run this check.")

_PY_PATH = re.compile(r'"([^"]+\.py)"|(\S+\.py)')
_LOCAL_PREFIX = "${CLAUDE_PROJECT_DIR}"
# The one hook command form the installer writes (installer._build_hooks_block).
_GC_HOOK = re.compile(r'^python "\$\{CLAUDE_PROJECT_DIR\}/\.claude/hooks/([^"/\\]+)"$')
HOOKS_REL = Path(".claude") / "hooks"
SETTINGS_FILES = (".claude/settings.json", ".claude/settings.local.json")
MARKER_KINDS = ("agent", "command", "skill")
ALWAYS_REPORTED_KINDS = ("workflow", "mcp")


class CheckError(Exception):
    """The check could not run."""


def _out(line: str = "") -> None:
    sys.stdout.write(line + "\n")


def _read_json(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def load_config(core_root: Path) -> dict:
    """The core clone's .governance/config.json."""
    path = core_root / ".governance" / "config.json"
    if not path.is_file():
        raise CheckError(f"no config: {path}")
    try:
        cfg = _read_json(path)
    except ValueError as exc:
        raise CheckError(f"unreadable config {path}: {exc}") from None
    for key in ("agents", "core_agent_name"):
        if not isinstance(cfg, dict) or key not in cfg:
            raise CheckError(f"config {path} lacks `{key}`")
    return cfg


def _committed_config(core_root: Path) -> dict | None:
    """core's .governance/config.json as committed at HEAD, or None when it
    is not committed (or core is not a git repo)."""
    res = subprocess.run(["git", "-C", str(core_root), "show", "HEAD:.governance/config.json"],
                         capture_output=True, encoding="utf-8")
    if res.returncode != 0:
        return None
    try:
        data = json.loads(res.stdout)
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def config_findings(cfg: dict, core_root: Path) -> list:
    """Project-level findings from core's config (P-0143).

    allow-retired: execution_file_allow is still set. pins-uncommitted:
    check_scope reads pins from the committed config on the core branch, so
    pins that are not committed there, or differ from it, do not take effect
    in the business clones' gate and branch audit yet.
    """
    findings = []
    if "execution_file_allow" in cfg:
        findings.append(_finding("allow-retired", "WARN",
                                 "config execution_file_allow is retired and ignored",
                                 "remove it; core pins an approved file for one agent in "
                                 "execution_file_pins (contracts/execution_files.md §6)"))
    if "execution_file_pins" in cfg and cfg["execution_file_pins"]:
        committed = _committed_config(core_root)
        if committed is None:
            findings.append(_finding(
                "pins-uncommitted", "WARN",
                ".governance/config.json is not committed on core's branch; check_scope "
                "reads execution_file_pins from the committed config, so no pin takes effect",
                "track and commit .governance/config.json on the core branch, then /sync-repos"))
        elif ("execution_file_pins" not in committed
              or committed["execution_file_pins"] != cfg["execution_file_pins"]):
            findings.append(_finding(
                "pins-uncommitted", "WARN",
                "execution_file_pins in the working config differ from the committed config",
                "commit the config on the core branch and /sync-repos before the business "
                "agent commits the pinned file"))
    return findings


def execution_file_pins(cfg: dict, guard_common) -> dict:
    """Config `execution_file_pins`, validated by _guard_common (P-0143)."""
    try:
        return guard_common.execution_file_pins(cfg)
    except guard_common.PinError as exc:
        raise CheckError(str(exc)) from None


def load_guard_common():
    """The hooks' _guard_common module, loaded by path (one predicate for the
    guards, check_scope and this check). Installed layout: .claude/hooks/
    beside tools/; package-source layout: governance_core/hooks/."""
    for candidate in (_HERE.parent / HOOKS_REL / "_guard_common.py",
                      _HERE.parent / "hooks" / "_guard_common.py"):
        if candidate.is_file():
            spec = importlib.util.spec_from_file_location("_gc_guard_common_infra", candidate)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
    raise CheckError("cannot locate _guard_common.py; run governance-core upgrade")


def business_clones(core_root: Path, cfg: dict) -> dict:
    """{agent name: clone path} for every non-core agent, next to the core clone."""
    return {a["name"]: core_root.parent / a["clone_dir"]
            for a in cfg["agents"] if a["name"] != cfg["core_agent_name"]}


def always_copy_files(core_root: Path) -> list:
    """Paths whose core copy each clone should match."""
    path = core_root / ".governance" / "sync_files.json"
    if path.is_file():
        data = _read_json(path)
        if isinstance(data, dict) and "always_copy_files" in data \
                and isinstance(data["always_copy_files"], list):
            return list(data["always_copy_files"])
    return list(FALLBACK_ALWAYS_COPY_FILES)


def hook_script(command: str) -> str | None:
    """The .py path in a hook command, or None."""
    m = _PY_PATH.search(command)
    return (m.group(1) or m.group(2)) if m else None


def _is_local(script: str, clone: Path) -> bool:
    """True when hook script path `script` lies inside `clone`."""
    if script.startswith(_LOCAL_PREFIX):
        return True
    path = Path(script)
    if not path.is_absolute():
        return True
    try:
        path.resolve().relative_to(clone.resolve())
        return True
    except ValueError:
        return False


def _hook_entries(settings: dict) -> list:
    """[(event, entry)] for every hook entry in a settings object."""
    hooks = settings["hooks"] if "hooks" in settings else {}
    out = []
    if not isinstance(hooks, dict):
        return [("hooks", hooks)]
    for event, groups in hooks.items():
        for group in groups if isinstance(groups, list) else [groups]:
            entries = group["hooks"] if isinstance(group, dict) and "hooks" in group else [group]
            out.extend((event, h) for h in entries)
    return out


def _gc_hook_name(entry: object) -> str | None:
    """The hook file of an entry in exactly gc's installer form, else None."""
    if not isinstance(entry, dict) or "type" not in entry or entry["type"] != "command":
        return None
    command = entry["command"] if "command" in entry else ""
    m = _GC_HOOK.match(command) if isinstance(command, str) else None
    return m.group(1) if m else None


def _hook_files(hooks_dir: Path) -> dict:
    """{posix path below hooks_dir: file} for the files a guard may load.

    __pycache__ is skipped (compiled per clone; prevention blocks writes
    there), and so are dotfiles other than .py (hook runtime state such as
    .direction_check_ts).
    """
    out = {}
    if not hooks_dir.is_dir():
        return out
    for root, dirs, files in os.walk(hooks_dir):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for name in sorted(files):
            if name.startswith(".") and not name.lower().endswith(".py"):
                continue
            path = Path(root) / name
            out[path.relative_to(hooks_dir).as_posix()] = path
    return out


def check_hooks(core_root: Path, clone: Path) -> list:
    """hook-integrity / hook-extra: the clone's guards against core's copies."""
    upgrade = f"governance-core upgrade --project-root {clone}"
    core_files = _hook_files(core_root / HOOKS_REL)
    clone_files = _hook_files(clone / HOOKS_REL)
    findings = []
    for rel, path in sorted(core_files.items()):
        if rel not in clone_files:
            findings.append(_finding("hook-integrity", "FAIL",
                                     f".claude/hooks/{rel} is missing", upgrade))
        elif not _same_text(path, clone_files[rel]):
            findings.append(_finding(
                "hook-integrity", "FAIL", f".claude/hooks/{rel} differs from core's copy",
                f"{upgrade}; make intended changes in gc's package source"))
    for rel in sorted(set(clone_files) - set(core_files)):
        level = "FAIL" if rel.lower().endswith(".py") else "WARN"
        findings.append(_finding("hook-extra", level,
                                 f".claude/hooks/{rel} is not in core's .claude/hooks/",
                                 "remove it; a project hook is added through core"))
    return findings


def _exec_finding(rel: str, what: str, pinnable: bool = True) -> dict:
    fix = ("remove it, or core pins it for this agent in config "
           "execution_file_pins on the owner's word" if pinnable else
           "remove it; hooks, settings and nested .claude/ must equal core's")
    return _finding("exec-content", "FAIL", f"{rel}: {what}", fix)


def _hash_object(clone: Path, rel: str) -> str | None:
    """git blob id of the clone's `rel` as git stores it (the clone's EOL
    filters applied), or None when the file is missing."""
    if not (clone / rel).is_file():
        return None
    res = subprocess.run(["git", "-C", str(clone), "hash-object", "--", rel],
                         capture_output=True, encoding="utf-8")
    if res.returncode != 0:
        raise CheckError(f"git hash-object failed for {clone / rel}: {res.stderr.strip()}")
    return res.stdout.strip()


def check_pins(clone: Path, pins: dict) -> list:
    """pin-mismatch: a pinned file is missing or differs from its pin."""
    findings = []
    for rel, blob in sorted(pins.items()):
        actual = _hash_object(clone, rel)
        if actual != blob:
            what = "is missing" if actual is None else f"has blob {actual[:12]}"
            findings.append(_finding(
                "pin-mismatch", "FAIL", f"{rel} {what}; core pinned {blob[:12]}",
                "restore the pinned content, or core reviews the change and "
                "re-pins it (git hash-object) on the owner's word"))
    return findings


def check_exec_content(clone: Path, guard_common, pins: dict, gc_hooks: set) -> list:
    """exec-content: execution content in the clone that core has not pinned
    for its agent; pinned files are checked by check_pins instead."""
    findings = []
    pinned = {"_": pins}
    for root, dirs, files in os.walk(clone):
        here = Path(root).relative_to(clone).as_posix()
        prefix = "" if here == "." else here + "/"
        for d in sorted(dirs):
            if d.lower() == ".claude" and prefix:
                findings.append(_exec_finding(prefix + d, "a nested .claude/ directory",
                                              pinnable=False))
        dirs[:] = sorted(d for d in dirs if d != ".git" and not (prefix and d.lower() == ".claude"))
        for name in sorted(files):
            rel = prefix + name
            kind = guard_common.execution_file_kind(rel)
            if kind is None or guard_common.pinned_blob(pinned, "_", rel) is not None:
                continue
            if kind in ALWAYS_REPORTED_KINDS or name.lower() == "skill.md":
                findings.append(_exec_finding(rel, f"a {kind} file"))
            elif kind in MARKER_KINDS and name.lower().endswith(".md"):
                text = (Path(root) / name).read_text(encoding="utf-8", errors="replace")
                markers = guard_common.execution_markers(text, kind)
                if markers:
                    findings.append(_exec_finding(rel, f"{kind} with " + ", ".join(markers)))
    for rel in SETTINGS_FILES:
        path = clone / rel
        if not path.is_file():
            continue
        try:
            settings = _read_json(path)
        except ValueError as exc:
            findings.append(_exec_finding(rel, f"unreadable ({exc})", pinnable=False))
            continue
        for event, entry in _hook_entries(settings if isinstance(settings, dict) else {}):
            name = _gc_hook_name(entry)
            if name is not None and name in gc_hooks:
                continue
            script = hook_script(entry["command"]) if isinstance(entry, dict) \
                and "command" in entry and isinstance(entry["command"], str) else None
            if rel == SETTINGS_FILES[1] and script is not None \
                    and not _is_local(script, clone):
                continue  # reported as foreign-hook-ref
            findings.append(_exec_finding(rel, f"{event} hook entry other than gc's own: "
                                               f"{json.dumps(entry, ensure_ascii=True)[:120]}",
                                          pinnable=False))
    return findings


def _same_text(a: Path, b: Path) -> bool:
    return a.read_bytes().replace(b"\r\n", b"\n") == b.read_bytes().replace(b"\r\n", b"\n")


def _finding(check: str, level: str, detail: str, fix: str) -> dict:
    return {"check": check, "level": level, "detail": detail, "fix": fix}


def check_clone(core_root: Path, clone: Path, copy_files: list,
                guard_common=None, pins: dict | None = None,
                gc_hooks: set | None = None) -> list:
    """Findings for one business clone (read-only).

    With `guard_common` given, also the execution-file checks (P-0140):
    `pins` is this agent's table from config execution_file_pins
    ({path: blob id}, P-0143), `gc_hooks` the hook files in core's hooks
    manifest.
    """
    if not clone.is_dir():
        return [_finding("clone-missing", "FAIL", f"expected clone at {clone}",
                         "fix config agents[].clone_dir, or clone the branch there")]
    upgrade = f"governance-core upgrade --project-root {clone}"
    settings_path = clone / ".claude" / "settings.local.json"
    try:
        settings = _read_json(settings_path)
        if not isinstance(settings, dict):
            raise ValueError("not a JSON object")
    except (OSError, ValueError) as exc:
        return [_finding("settings-missing", "FAIL", f"{settings_path}: {exc}", upgrade)]
    findings = []
    local = set()
    for event, entry in _hook_entries(settings):
        if not isinstance(entry, dict) or "command" not in entry \
                or not isinstance(entry["command"], str):
            continue
        command = entry["command"]
        script = hook_script(command)
        if script is None:
            continue
        if _is_local(script, clone):
            local.add(script.replace("\\", "/").rsplit("/", 1)[-1])
        else:
            findings.append(_finding(
                "foreign-hook-ref", "FAIL", f"{event}: {command}",
                f"{upgrade}; if the entry survives (a mixed group), remove it "
                "from settings.local.json"))
    manifest_path = clone / ".claude" / "hooks" / "hooks_manifest.json"
    if manifest_path.is_file():
        for name in sorted(_read_json(manifest_path)["hooks"]):
            if name not in local:
                findings.append(_finding("hook-unregistered", "FAIL",
                                         f"{name} is not registered clone-locally",
                                         upgrade))
    perms = settings["permissions"] if "permissions" in settings else {}
    allow = perms["allow"] if isinstance(perms, dict) and "allow" in perms else []
    for wide in sorted(set(allow) & set(WIDE_ALLOW)):
        findings.append(_finding("wide-allow", "WARN", f"permissions.allow has {wide}",
                                 "replace it with: " + ", ".join(WIDE_ALLOW[wide])))
    for rel in copy_files:
        src, dst = core_root / rel, clone / rel
        if src.is_file() and (not dst.is_file() or not _same_text(src, dst)):
            findings.append(_finding("copy-drift", "WARN",
                                     f"{rel} {'is missing' if not dst.is_file() else 'differs from core'}",
                                     f"/sync-repos (merge), then {upgrade}"))
    if guard_common is not None:
        findings += check_hooks(core_root, clone)
        findings += check_pins(clone, pins or {})
        findings += check_exec_content(clone, guard_common, pins or {},
                                       gc_hooks or set())
    return findings


def core_gc_hooks(core_root: Path) -> set:
    """Hook files in core's hooks manifest (empty when core has none)."""
    path = core_root / HOOKS_REL / "hooks_manifest.json"
    if not path.is_file():
        return set()
    data = _read_json(path)
    if not isinstance(data, dict) or "hooks" not in data or not isinstance(data["hooks"], dict):
        raise CheckError(f"unreadable hooks manifest {path}")
    return set(data["hooks"])


def run(core_root: Path, agent: str | None = None) -> dict:
    """{"topology", "config": [findings], "clones": {name: {"path", "findings"}}}."""
    cfg = load_config(core_root)
    if len(cfg["agents"]) < 2:
        return {"topology": "single", "config": [], "clones": {}}
    clones = business_clones(core_root, cfg)
    if agent is not None:
        if agent not in clones:
            raise CheckError(f"no business agent {agent!r} in config")
        clones = {agent: clones[agent]}
    copy_files = always_copy_files(core_root)
    guard_common = load_guard_common()
    pins = execution_file_pins(cfg, guard_common)
    gc_hooks = core_gc_hooks(core_root)
    return {"topology": "multi",
            "config": config_findings(cfg, core_root),
            "clones": {name: {"path": str(path),
                              "findings": check_clone(core_root, path, copy_files,
                                                      guard_common,
                                                      pins[name] if name in pins else {},
                                                      gc_hooks)}
                       for name, path in clones.items()}}


def main(argv: list | None = None) -> int:
    """CLI entry point."""
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--project-root", default=str(CORE_ROOT),
                        help="the core clone (default: this tool's project)")
    parser.add_argument("--agent", default=None, help="check one business agent")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    parser.add_argument("--execute", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.execute:
        _out(RETIRED_EXECUTE)
        return 2
    try:
        report = run(Path(args.project_root).resolve(), args.agent)
    except (CheckError, OSError, ValueError, KeyError) as exc:
        _out(f"[FAIL] check could not run: {exc}")
        return 2
    every = report["config"] + [f for c in report["clones"].values() for f in c["findings"]]
    fails = sum(1 for f in every if f["level"] == "FAIL")
    if args.json:
        _out(json.dumps(report, ensure_ascii=False, indent=2))
        return 1 if fails else 0
    if report["topology"] == "single":
        _out("[N/A] single-agent topology: no business clones to check")
        return 0
    for f in report["config"]:
        _out(f"[{f['level']}] {f['check']}: {f['detail']}")
        _out(f"       fix: {f['fix']}")
    for name, clone in report["clones"].items():
        _out(f"{name} ({clone['path']})")
        if not clone["findings"]:
            _out("  [OK] wired clone-locally, no drift")
        for f in clone["findings"]:
            _out(f"  [{f['level']}] {f['check']}: {f['detail']}")
            _out(f"         fix: {f['fix']}")
    warns = sum(1 for f in every if f["level"] == "WARN")
    _out(f"Summary: {len(report['clones'])} clone(s), {fails} FAIL, {warns} WARN")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
