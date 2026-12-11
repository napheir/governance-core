# -*- coding: utf-8 -*-
"""
Claude Code SessionStart hook: session-context.py

Outputs recent project state on session start to bridge context
between sessions. Reads STATE.md (recent entries) and checks for
pending proposals.

Non-blocking (always exit 0). Output injected into agent context.
"""
import concurrent.futures
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path  # noqa: F401  (already imported below in submodules)

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

# agent-core is the authoritative source for synced files.
# __file__ resolves inside agent-core (hook is centrally referenced by all clones).
CORE_ROOT = Path(__file__).resolve().parent.parent.parent


def _detect_repo_root():
    """Detect repo root from git."""
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, timeout=5,
        )
        return result.stdout.strip()
    except Exception:
        return None


def _detect_role(root):
    """Return (agent, branch, is_core, note) for the session's clone.

    Identity is config-derived (P-0129, shared _guard_common): the clone
    directory is matched against .governance/config.json agents[].clone_dir;
    the branch is reported and checked against the agent's configured branch
    but never decides identity. Read-only hook: an unresolvable identity is
    reported in `note` instead of blocking.
    """
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, timeout=5, cwd=root,
        )
        branch = result.stdout.strip() or "unknown"
    except Exception:
        branch = "unknown"

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    try:
        from _guard_common import TopologyError, load_topology, resolve_agent
    except ImportError as exc:
        return ("<unresolved>", branch, False,
                f"[WARN] identity unresolved: cannot import _guard_common ({exc})")
    try:
        agent = resolve_agent(root)
        topo = load_topology(root)
    except TopologyError as exc:
        return ("<unresolved>", branch, False,
                f"[WARN] identity unresolved: {exc} -- run governance-core doctor")
    note = ""
    for entry in topo["agents"]:
        if (entry["name"] == agent and "branch" in entry
                and branch not in ("unknown", "HEAD")
                and entry["branch"] != branch):
            note = (f"[WARN] clone of agent '{agent}' is on branch '{branch}', "
                    f"configured branch is '{entry['branch']}'")
    return agent, branch, agent == topo["core"], note


def _read_recent_state(root, max_entries=2):
    """Read recent STATE.md entries (up to max_entries)."""
    state_file = os.path.join(root, "STATE.md")
    if not os.path.isfile(state_file):
        return ""

    try:
        with open(state_file, encoding="utf-8") as f:
            content = f.read()
    except OSError:
        return ""

    # Extract entries: a dated "### YYYY-MM-DD" header -- the same entry
    # definition as tools/rotate_state.py (_ENTRY_RE). A bare "### " also
    # matched the "### YYYY-MM-DD -- <short title>" format example inside
    # the seeded STATE.md HTML comment (P-0129 F6).
    entries = re.split(r"(?=^### )", content, flags=re.MULTILINE)
    entries = [e.strip() for e in entries
               if re.match(r"### \d{4}-\d{2}-\d{2}", e.strip())]

    if not entries:
        return "  (no recent entries)"

    lines = []
    for entry in entries[:max_entries]:
        # Extract just the header line
        header = entry.split("\n")[0]
        lines.append(f"  {header}")

    return "\n".join(lines)


def _check_git_hygiene(root):
    """Summarize unpushed commits and uncommitted files.

    Called on SessionStart so every agent sees drift before starting
    new work — prevents committed-but-unpushed history from accumulating
    and flags stale working-tree changes that need attention.
    Returns a multi-line string (empty when tree is clean and
    fully pushed) suitable for injecting into the context banner.
    """
    try:
        ahead_res = subprocess.run(
            ["git", "rev-list", "--count", "@{u}..HEAD"],
            capture_output=True, text=True, timeout=5, cwd=root,
        )
        ahead = int(ahead_res.stdout.strip() or "0") if ahead_res.returncode == 0 else 0
    except (subprocess.TimeoutExpired, ValueError, OSError):
        ahead = 0

    try:
        status_res = subprocess.run(
            ["git", "status", "--short"],
            capture_output=True, text=True, timeout=5, cwd=root,
        )
        status_lines = [l for l in status_res.stdout.splitlines() if l.strip()]
    except (subprocess.TimeoutExpired, OSError):
        status_lines = []

    if ahead == 0 and not status_lines:
        return ""

    lines = ["Git hygiene:"]
    if ahead > 0:
        lines.append(f"  unpushed commits: {ahead} (consider: git push)")
    if status_lines:
        modified = sum(1 for l in status_lines if l[:2].strip().startswith(("M", "A", "D", "R")))
        untracked = sum(1 for l in status_lines if l.startswith("??"))
        parts = []
        if modified:
            parts.append(f"{modified} modified/staged")
        if untracked:
            parts.append(f"{untracked} untracked")
        lines.append(f"  uncommitted: {', '.join(parts)} (review with: git status)")
    lines.append("  Guide: .claude/skills/session-start-git-hygiene.md")
    return "\n".join(lines)


def _check_skill_drift(root):
    """Warn if this clone's generated CLAUDE.md is out of sync with sources.

    Delegates to tools/regen_constitution.py --check. This single check
    covers both constitution/*.md staleness and any synced skill that
    contributes to CLAUDE.md content. Prior hand-rolled text-compare was
    replaced because the generator is now the single source of truth for
    "is this clone's forced context up to date".

    Returns a multi-line warning string (empty when in-sync or no generator).
    """
    regen = CORE_ROOT / "tools" / "regen_constitution.py"
    if not regen.is_file():
        return ""  # generator not deployed yet
    try:
        result = subprocess.run(
            [sys.executable, str(regen), "--check", "--root", str(root)],
            capture_output=True, text=True, timeout=10,
        )
    except (subprocess.TimeoutExpired, OSError):
        return ""

    if result.returncode == 0:
        return ""

    lines = [
        "[CONSTITUTION DRIFT] CLAUDE.md is out of sync with constitution/ sources:",
        f"  {result.stderr.strip() or result.stdout.strip()}",
        f"  Fix: python {regen.as_posix()} --root {Path(root).as_posix()}",
        "  Risk: agent forced-context lags behind source-of-truth.",
    ]
    return "\n".join(lines)


# ---------- Cross-clone drift check (core-only) ----------

# Threshold: warn if any feature clone is BEHIND_THRESHOLD+ commits behind master,
# OR DAYS_THRESHOLD+ days since last sync (merge-base age).
_DRIFT_BEHIND_THRESHOLD = 10
_DRIFT_DAYS_THRESHOLD = 3.0
_DRIFT_CACHE_TTL = 600  # seconds; reuse cache if fresher
_DRIFT_OVERALL_TIMEOUT = 3.0  # hard cap for parallel git calls
_DRIFT_PER_CALL_TIMEOUT = 2  # per-subprocess timeout


def _drift_cache_path(root: str) -> Path:
    """Per-project drift cache, keyed by the core clone path like repo-health's.

    A single machine-wide file let a core session show another project's
    cached warning, and a project without clones kept returning it.
    """
    key = os.path.normcase(os.path.abspath(root))
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:12]
    return Path.home() / ".claude" / "cache" / f"drift_check_{digest}.json"


def _drift_clone_paths(root: str) -> list:
    """Return the feature clones to check: every non-core agent's clone.

    Same layout rule as sync_infra and check_agent_roles:
    <core clone's parent>/<clone_dir> from .governance/config.json. A
    single-agent config or an unreadable topology yields [] (read-only
    hook; _detect_role already reports an unresolved topology).
    """
    hook_dir = os.path.dirname(os.path.abspath(__file__))
    if hook_dir not in sys.path:
        sys.path.insert(0, hook_dir)
    try:
        from _guard_common import TopologyError, load_topology
    except ImportError:
        return []
    try:
        topo = load_topology(root)
    except TopologyError:
        return []
    parent = Path(root).parent
    return [parent / a["clone_dir"] for a in topo["agents"]
            if a["name"] != topo["core"]]


def _drift_one_clone(clone_root: Path) -> dict:
    """Return drift dict for a single clone (3 git calls max).

    Layout:
      {"name": "<clone_dir>", "behind": int, "days": float, "branch": str}
      {"name": "<clone_dir>", "error": "<msg>"}     -- on any subprocess failure
    """
    name = clone_root.name
    if not (clone_root / ".git").exists():
        return {"name": name, "error": "not a clone"}
    try:
        cnt = subprocess.run(
            ["git", "-C", str(clone_root), "rev-list", "--count", "HEAD..origin/master"],
            capture_output=True, text=True, timeout=_DRIFT_PER_CALL_TIMEOUT,
        )
    except (subprocess.TimeoutExpired, OSError):
        return {"name": name, "error": "rev-list timeout"}
    if cnt.returncode != 0:
        return {"name": name, "error": "no origin/master"}
    behind = int(cnt.stdout.strip() or "0")

    try:
        br = subprocess.run(
            ["git", "-C", str(clone_root), "rev-parse", "--abbrev-ref", "HEAD"],
            capture_output=True, text=True, timeout=_DRIFT_PER_CALL_TIMEOUT,
        )
        branch = br.stdout.strip() if br.returncode == 0 else "?"
    except (subprocess.TimeoutExpired, OSError):
        branch = "?"

    if behind == 0:
        return {"name": name, "behind": 0, "days": 0.0, "branch": branch}

    try:
        mb = subprocess.run(
            ["git", "-C", str(clone_root), "merge-base", "HEAD", "origin/master"],
            capture_output=True, text=True, timeout=_DRIFT_PER_CALL_TIMEOUT,
        )
        mb_sha = mb.stdout.strip()
        ts_res = subprocess.run(
            ["git", "-C", str(clone_root), "log", "-1", "--format=%ct", mb_sha],
            capture_output=True, text=True, timeout=_DRIFT_PER_CALL_TIMEOUT,
        )
        ts = int(ts_res.stdout.strip() or "0")
        days = (time.time() - ts) / 86400.0 if ts else 0.0
    except (subprocess.TimeoutExpired, OSError, ValueError):
        days = 0.0

    return {"name": name, "behind": behind, "days": round(days, 1), "branch": branch}


def _format_drift_warning(results: list) -> str:
    """Format hits exceeding either threshold as a multi-line WARN block."""
    hits = [
        r for r in results
        if "behind" in r and (
            r["behind"] >= _DRIFT_BEHIND_THRESHOLD
            or r["days"] >= _DRIFT_DAYS_THRESHOLD
        )
    ]
    if not hits:
        return ""
    lines = [
        "[DRIFT WARN] Feature clones behind master "
        f"(thresholds: {_DRIFT_BEHIND_THRESHOLD}+ commits or {_DRIFT_DAYS_THRESHOLD:.0f}+ days):"
    ]
    for r in sorted(hits, key=lambda x: -x["behind"]):
        lines.append(
            f"  {r['name']:<16} behind={r['behind']:>3} commits, "
            f"{r['days']:>4.1f} days since last merge ({r['branch']})"
        )
    lines.append("  Fix: /sync-repos (after pushing core's pending commits)")
    return "\n".join(lines)


def _check_cross_clone_drift(root: str, is_core: bool) -> str:
    """Cross-clone drift check (core-only, cached per project, parallel).

    The clones are the config's non-core agents (_drift_clone_paths); a
    project with none returns "" without reading the cache. Cost budget:
    cold ~150ms (parallel, 3 git calls per clone, capped at 3s); warm ~5ms
    (cache file read). Returns "" silently when no threshold crossed --
    session header stays clean.

    Cache: one file per project (_drift_cache_path), TTL 600s. On TTL hit
    OR overall-timeout, return cached output (best-effort).
    """
    if not is_core:
        return ""
    clone_paths = [p for p in _drift_clone_paths(root) if p.exists()]
    if not clone_paths:
        return ""

    cache_file = _drift_cache_path(root)
    now = time.time()
    cached_output = ""
    try:
        with open(cache_file, encoding="utf-8") as f:
            cached = json.load(f)
    except (OSError, ValueError):
        cached = None
    if (isinstance(cached, dict) and "ts" in cached and "output" in cached
            and isinstance(cached["ts"], (int, float))
            and isinstance(cached["output"], str)):
        if now - cached["ts"] < _DRIFT_CACHE_TTL:
            return cached["output"]
        cached_output = cached["output"]  # fallback if recompute fails

    results = []
    try:
        with concurrent.futures.ThreadPoolExecutor(
                max_workers=len(clone_paths)) as ex:
            futures = {ex.submit(_drift_one_clone, p): p for p in clone_paths}
            done, not_done = concurrent.futures.wait(
                futures, timeout=_DRIFT_OVERALL_TIMEOUT,
                return_when=concurrent.futures.ALL_COMPLETED,
            )
            for fut in done:
                try:
                    results.append(fut.result(timeout=0.1))
                except Exception:
                    pass
            for fut in not_done:
                fut.cancel()
    except Exception:
        return cached_output

    output = _format_drift_warning(results)

    try:
        cache_file.parent.mkdir(parents=True, exist_ok=True)
        with open(cache_file, "w", encoding="utf-8") as f:
            json.dump({"ts": now, "output": output, "results": results}, f)
    except OSError:
        pass

    return output


def _check_restart_required() -> str:
    """Surface a pending-restart marker (R9 from harness audit).

    The pre-0.52 sync_infra.py wrote ~/.claude/cache/restart_required.json
    after updating slash-command files in any clone; nothing writes it now
    (P-0137), but a leftover marker is still shown once and then deleted
    so it doesn't re-surface forever.
    """
    marker = Path.home() / ".claude" / "cache" / "restart_required.json"
    if not marker.is_file():
        return ""
    try:
        data = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return ""

    clones = data.get("clones", [])
    reason = data.get("reason", "infra change")
    ts = data.get("ts", 0)
    age_min = max(0, (time.time() - ts) / 60.0)

    lines = [
        "[RESTART REQUIRED] an infra sync reported pending changes "
        f"({age_min:.0f} min ago, reason: {reason}):"
    ]
    for c in clones:
        lines.append(f"  - {c}")
    lines.append(
        "  → Exit and re-open Claude Code in each affected clone "
        "for new slash-command definitions to load."
    )

    # Single-shot: delete marker so subsequent sessions don't re-display.
    try:
        marker.unlink()
    except OSError:
        pass

    return "\n".join(lines)


def _emit_skill_injection(root) -> str:
    """Emit the SessionStart skill menu (bounded names) or a counts-only summary.

    P-0103 part A (issue #100), theme-derived since P-0118: when the project has
    universal-injection skills (every ``learned`` skill + every guide with
    ``theme: universal``) and/or an authored
    ``knowledge/skills/_scenario_clusters.json``, emit a BOUNDED menu --
    universal ``name + desc`` (capped) + a compact ``cluster -> members`` map,
    bodies lazy -- so the agent can actually consult learned skills, and record
    path-A surfacing. This re-balances prefix_cost_optimization.md C3 (approved
    2026-05-07; the full ~1650-token Tier A+B dump) without re-introducing it:
    names + a compact map only.

    Fallback: when nothing surfaces (e.g. a hub with 0 learned + 0
    theme:universal skills) or anything goes wrong, emit the C3 counts-only
    summary computed via direct glob (constant-time, no import). SessionStart
    must never break.
    """
    skills_dir = Path(root) / ".claude" / "skills"
    if not skills_dir.is_dir():
        return ""
    # P-0103 A: bounded names menu when a scenario index is authored.
    try:
        from governance_core.discovery.registry import (
            SkillRegistry, emit_bounded_injection,
        )
        _reg = SkillRegistry(project_root=Path(root))
        _reg.scan()
        _menu = emit_bounded_injection(_reg)
        if _menu:
            return _menu
    except Exception:  # noqa: BLE001 - never break SessionStart; fall back
        pass
    try:
        guides = sum(1 for p in skills_dir.glob("*.md") if p.is_file())
        learned = 0
        learned_dir = skills_dir / "learned"
        if learned_dir.is_dir():
            learned = sum(1 for p in learned_dir.glob("*.md") if p.is_file())
    except OSError:
        return ""

    return (
        f"[Skills (L0)] {learned} learned + {guides} guides discovered. "
        "Body lazy via Skill tool.\n"
        "  Full manifest: python -m governance_core.discovery.registry --format table\n"
        "  Routing index: knowledge/INDEX.routing.json "
        "(auto-injected by prompt-context-router on keyword match)"
    )


def _proposal_status(fpath: str) -> str:
    """Parse the `status:` line from frontmatter; default 'pending' if missing.

    Per contracts/proposal_frontmatter_schema.md v1.0.0. Backward-compat:
    files lacking frontmatter are treated as 'pending' so the listing
    doesn't break during transition. Audit (tools/audit_proposals.py)
    reports the missing field separately.
    """
    try:
        with open(fpath, encoding="utf-8") as fh:
            head = fh.read(800)  # 800 chars covers any reasonable frontmatter
    except OSError:
        return "pending"
    m = re.search(r"^status:\s*(\S+)", head, re.MULTILINE)
    return m.group(1) if m else "pending"


def _shared_state_proposal_roots(root):
    """Return the existing in-flight proposal roots, de-duplicated.

    In-flight proposals live in `shared_state/proposals/`, which sits either
    inside the repo (single-repo layout, e.g. the governance-core hub) or
    beside it (`../shared_state/`, the multi-clone layout). Both are checked,
    in-repo first; only directories that exist are returned.
    """
    roots = []
    for base in (os.path.join(root, "shared_state", "proposals"),
                 os.path.join(root, "..", "shared_state", "proposals")):
        base = os.path.abspath(base)
        if base not in roots and os.path.isdir(base):
            roots.append(base)
    return roots


def _check_proposals(root, role):
    """Check pending/approved/in-progress proposals across 3 regions (P-0001 Phase 3).

    Scans in priority order:
      1. shared_state/proposals/<role>/  — self bucket (highest priority)
      2. shared_state/proposals/<other>/ — cross-agent buckets (folded
         summary; only count, not full list, to avoid banner bloat)
      3. proposals/*.md (legacy top-level, exclude `_*.md` artifacts and
         `p-NNNN-` already-migrated entries which live in shared_state)

    Filters by frontmatter status: visible = {pending, approved, in-progress}.
    draft, implemented, superseded, upstreamed, rejected are hidden (would
    pollute SessionStart banner; terminal states grow forever). This is an
    allowlist, so any new terminal status (e.g. `upstreamed`, P-0123) is hidden
    automatically without a code change here.
    """
    visible_statuses = {"pending", "approved", "in-progress"}

    # Region 1+2: shared_state/proposals/<agent>/ (in-flight, all agents),
    # in-repo or sibling layout (see _shared_state_proposal_roots).
    self_bucket = []
    other_buckets = {}  # agent_name -> count
    for shared_state_root in _shared_state_proposal_roots(root):
        for agent_name in sorted(os.listdir(shared_state_root)):
            agent_dir = os.path.join(shared_state_root, agent_name)
            if not os.path.isdir(agent_dir):
                continue
            for f in sorted(os.listdir(agent_dir)):
                if not f.endswith(".md") or f == "README.md":
                    continue
                fpath = os.path.join(agent_dir, f)
                if not os.path.isfile(fpath):
                    continue
                if _proposal_status(fpath) not in visible_statuses:
                    continue
                if agent_name == role:
                    if f not in self_bucket:
                        self_bucket.append(f)
                else:
                    other_buckets[agent_name] = other_buckets.get(agent_name, 0) + 1

    # Region 3: legacy proposals/*.md top level (excl. _archive, _*.md, p-NNNN-*)
    legacy_list = []
    legacy_dir = os.path.join(root, "proposals")
    if os.path.isdir(legacy_dir):
        for f in sorted(os.listdir(legacy_dir)):
            if not f.endswith(".md"):
                continue
            if f.startswith("_"):
                continue
            if f.startswith("p-") and len(f) > 7 and f[2:6].isdigit():
                # p-NNNN-* file at legacy root = transitional, already in audit;
                # don't double-list (will move to shared_state via Phase 4)
                pass
            fpath = os.path.join(legacy_dir, f)
            if not os.path.isfile(fpath):
                continue
            if _proposal_status(fpath) not in visible_statuses:
                continue
            # Mentions-this-agent heuristic (preserve v1 behavior)
            try:
                with open(fpath, encoding="utf-8") as fh:
                    head = fh.read(800)
                if role in head.lower() or "all" in head.lower():
                    legacy_list.append(f)
            except OSError:
                pass

    parts = []
    if self_bucket:
        parts.append(
            f"  Pending proposals ({role}, shared_state): "
            + ", ".join(self_bucket)
        )
    if other_buckets:
        summary = ", ".join(f"{a}={n}" for a, n in sorted(other_buckets.items()))
        parts.append(f"  Cross-agent pending: {summary}")
    if legacy_list:
        parts.append("  Legacy pending (proposals/): " + ", ".join(legacy_list))
    return "\n".join(parts)


_HO_ID_RE = re.compile(r"^id:\s*(P-\d{4,})", re.MULTILINE)
_HO_AGENT_RE = re.compile(r"^agent:\s*(\w+)", re.MULTILINE)
_HO_STATUS_RE = re.compile(r"^status:\s*([\w-]+)", re.MULTILINE)
_HO_TO_RE = re.compile(r"^handoff_to:\s*(\S+)", re.MULTILINE)
_HO_RELATED_RE = re.compile(r"^related:\s*\[(.*?)\]", re.MULTILINE)


def _check_open_handoffs(root, role):
    """Surface open cross-agent handoffs TO this agent.

    Sender-anchored open-handoff: a `handoff_to: <role>` proposal is a piece of
    research/recommendation handed to THIS agent to implement -- it stays a
    standing debt until this agent's implementing proposal back-links it via
    `related: [P-NNNN]`. Surfacing it at session start makes the debt actively
    visible instead of only living in an audit run.

    Lightweight regex scan (no import -- keeps the hook fast/robust) over
    in-flight + archive frontmatter blocks. The authoritative check is audit
    Check 19 in `audit_proposals.py`; this is the session nudge and mirrors
    its closure predicate (rejected / target-implemented / target back-link).
    In-flight is looked up in both layouts via `_shared_state_proposal_roots`.
    """
    roots = _shared_state_proposal_roots(root) + [
        os.path.abspath(os.path.join(root, "proposals", "_archive"))]
    props = {}  # id -> {agent, handoff_to, related:set, status}
    for base in roots:
        if not os.path.isdir(base):
            continue
        for dirpath, _dirs, files in os.walk(base):
            for f in files:
                if not f.endswith(".md") or f == "README.md":
                    continue
                try:
                    with open(os.path.join(dirpath, f), encoding="utf-8") as fh:
                        head = fh.read(4096)
                except (OSError, UnicodeDecodeError):
                    continue
                # Frontmatter only: a body line like "status: x" must not match.
                end = head.find("\n---", 3)
                if not head.startswith("---") or end < 0:
                    continue
                head = head[:end]
                mid = _HO_ID_RE.search(head)
                if not mid:
                    continue
                m_rel = _HO_RELATED_RE.search(head)
                related = set()
                if m_rel:
                    related = {x.strip().strip("'\"")
                               for x in m_rel.group(1).split(",") if x.strip()}
                m_ho = _HO_TO_RE.search(head)
                m_ag = _HO_AGENT_RE.search(head)
                m_st = _HO_STATUS_RE.search(head)
                props[mid.group(1)] = {
                    "agent": m_ag.group(1) if m_ag else None,
                    "handoff_to": (m_ho.group(1).strip().strip("'\"") if m_ho else None),
                    "related": related,
                    "status": m_st.group(1) if m_st else "draft",
                }
    rows = []
    for pid, info in props.items():
        if info["handoff_to"] != role:
            continue
        closed = info["status"] == "rejected" or (
            info["status"] in ("implemented", "superseded", "upstreamed")
            and info["agent"] == role)
        if not closed:
            closed = any(q["agent"] == role and pid in q["related"]
                         for q in props.values())
        if not closed:
            rows.append(f"{pid} (from {info['agent']})")
    if not rows:
        return ""
    return ("  Open handoffs to you (implement, then back-link with "
            "`proposal_lib.py link --id <yours> --related <P-NNNN>`): "
            + ", ".join(sorted(rows)))


def _check_sync_behind(root):
    """P-0146: one line when this shared_state copy lags the sync store.

    This hook runs in parallel with the SessionStart pull, so the proposal
    list above may come from the copy before it; the optional backend
    `behind()` says so (contracts/shared_state_sync.md §3). The import is
    guarded: any failure means no line, never a broken SessionStart.
    """
    try:
        from pathlib import Path
        from governance_core import shared_sync
        note = shared_sync.behind_note(Path(root))
    except Exception:
        return ""
    return f"  {note}" if note else ""


def main():
    """Output session context on startup."""
    try:
        json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except (json.JSONDecodeError, UnicodeDecodeError, EOFError):
        pass

    root = _detect_repo_root()
    if not root:
        sys.exit(0)

    role, branch, is_core, identity_note = _detect_role(root)
    state_summary = _read_recent_state(root)
    proposals = _check_proposals(root, role)
    open_handoffs = _check_open_handoffs(root, role)  # sender-anchored debt
    sync_behind = _check_sync_behind(root)
    git_hygiene = _check_git_hygiene(root)
    skill_drift = _check_skill_drift(root)
    cross_clone_drift = _check_cross_clone_drift(root, is_core)

    output = [f"[Session Context] agent={role}, branch={branch}"]
    if identity_note:
        output.append(identity_note)
    output += [
        "Recent state:",
        state_summary,
    ]
    if proposals:
        output.append(proposals)
    if sync_behind:
        output.append(sync_behind)
    if open_handoffs:
        output.append(open_handoffs)
    if git_hygiene:
        output.append(git_hygiene)
    if skill_drift:
        output.append(skill_drift)
    if cross_clone_drift:
        output.append(cross_clone_drift)

    restart_warning = _check_restart_required()
    if restart_warning:
        output.insert(1, restart_warning)  # right after banner

    skill_injection = _emit_skill_injection(root)
    if skill_injection:
        output.append(skill_injection)

    print("\n".join(output))
    sys.exit(0)


if __name__ == "__main__":
    main()
