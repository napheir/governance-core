"""Audit proposals across 3 regions against schema v1.1.0.

Scans (P-0001 Phase 3):
  - In-flight: shared_state/proposals/<agent>/p-NNNN-*.md (single physical
    copy, visible to all clones)
  - Archive: proposals/_archive/<YYYY>/p-NNNN-*.md (terminal proposals,
    git-tracked)
  - Legacy: proposals/*.md top level (pre-v1.1.0 proposals; grandfathered
    per schema §6 — only v1.0.0 checks apply)

Validates:
  Check 1: frontmatter exists (---\nstatus:...\n---) at file start
  Check 2: v1.0.0 required fields (status, created); +v1.1.0 (id, agent)
           for non-legacy files
  Check 3: status enum membership
  Check 4: state-conditional fields (implemented requires implemented_in
           + implemented_at; rejected requires rejection_reason; etc.)
  Check 5: implemented_in is git rev-parse-resolvable
  Check 6: superseded_by points to existing proposal that has matching
           supersedes back-reference (LOCAL supersession only)
  Check 7: dates are YYYY-MM-DD and chronological (created <= *_at)
  Check 8: three-way id consistency (filename p-NNNN- ↔ frontmatter id ↔
           body H1 `# Proposal P-NNNN:` within first 50 lines)
  Check 9: same P-NNNN MUST NOT exist in both in-flight and archive
           (mutex per Constitution Art.5.1 / schema §5.5)
  Check 10: every P-NNNN in in-flight/archive has an entry in
            shared_state/proposals/_id_ledger.json (P-0057 Phase 3 C1)
  Check 11: same P-NNNN MUST NOT exist in archive of multiple branches
            (cross-branch via `git ls-tree origin/*`) (P-0057 Phase 3 C2)
  Check 12: retired (P-0145). It compared the archive commit author's email
            prefix with the agent; every clone commits as a person, so it
            could not tell owners apart. Check 24 replaces it.
  Check 13: in-flight non-terminal proposals created on/after the cutover
            carry an adequate Current State section (shares the transition
            --to approved predicate) — WARN only (P-0108)
  Check 14: in-flight non-terminal COMPLEX proposals created on/after the
            P-0124 cutover carry an adequate Design & Contract section
            (shares the transition --to approved predicate) — WARN only (P-0124)
  Check 15: in-flight non-terminal proposals created on/after the P-0119
            cutover carry SIGNED Approval Criteria (each item has a check
            token; shares the transitional approve predicate) — WARN only (P-0119)
  Check 16: in-flight non-terminal EXECUTION-CLASS proposals created on/after
            the P-0119 cutover carry calibrated per-phase gates (gate: +
            calibration:; shares the approve BLOCK predicate) — WARN only (P-0119)
  Check 17: status=upstreamed carries an `upstreamed_to` matching the external-ref
            grammar (schema §5.6), format-validated via the SHARED
            proposal_lib.validate_upstreamed_ref predicate and NOT resolved
            (cross-repo replacement; issue #136 / P-0123)
  Check 18: every `related` element in global-id form (`P-NNNN`) resolves to
            a proposal in the corpus or the id ledger, is not the proposal's
            own id, and is well-formed; single-directional, no back-reference
            required (shares proposal_lib.classify_related_ref; P-0128 Phase A)
  Check 19: sender-anchored open-handoff -- a `handoff_to: X` stays a standing
            WARN until CLOSED (X implemented it directly, an X-owned proposal
            back-links via `related`, or it was rejected); a dropped
            cross-agent handoff surfaces as persistent non-silent debt -- WARN
            only (P-0128 Phase B)
  Check 20: in-flight non-terminal draft (created >= cutover) whose title targets
            another agent's exclusive scope but carries no `handoff_to` -- backstop
            for an unset handoff -- WARN only
  Check 22: in-flight non-terminal ORCHESTRATED proposals
            (`orchestration: workflow`) carry a complete Workflow Execution
            declaration (token warning first + labelled items + a Workflow
            consent criterion; shares the approve BLOCK predicate) -- WARN only
            (P-0134)
  Check 23: approvals on/after the P-0142 cutover: (a) every in-flight or
            archived `pending → approved` State Log line quotes the owner's
            id-bound signal (config proposal_approval_signals; shares the
            approve BLOCK predicate); (b) multi-agent only, a journal
            pending->approved less than SAME_TURN_APPROVAL_SEC after the same
            file's draft->pending -- WARN only (P-0142)
  Check 24: with config `people`, every `pending → approved` State Log line
            that names a person (` by <agent> (<person>)`) names a listed
            person whom people.may_approve allows for that proposal (shares
            the approve BLOCK predicate) -- WARN only (P-0145)

Schema: contracts/proposal_frontmatter_schema.md v1.7.0

Usage:
    python tools/audit_proposals.py            # validate, exit 1 on error
    python tools/audit_proposals.py --root PATH
    python tools/audit_proposals.py --warn-only  # never exit 1 (transition mode)

Exit codes:
    0 = all proposals pass
    1 = at least one failure
"""
import argparse
import datetime as _dt
import re
import subprocess
import sys
from pathlib import Path


VALID_STATUS = {
    "draft", "pending", "approved", "in-progress",
    "implemented", "superseded", "upstreamed", "rejected",
}

# Contract v1.6.0 (P-0130): `agent` is an agent name of this project's
# .governance/config.json -- no fixed enum. In-flight proposals must name a
# current config agent; archived / legacy ones need only a well-formed name
# (the agent may since have been retired; Check 21 warns).
AGENT_NAME_RE = re.compile(r"^[a-z][a-z0-9_-]*$")


def _config_agents(repo_root: Path) -> set:
    """Agent names from <repo_root>/.governance/config.json (fail loud, Art.4)."""
    from governance_core.config import load_proposals_config
    return set(load_proposals_config(repo_root)["agents"])

# State -> required additional fields
REQUIRED_BY_STATUS = {
    "draft": set(),
    "pending": set(),
    "approved": {"approved_at"},
    "in-progress": {"started_at"},
    "implemented": {"implemented_in", "implemented_at"},
    "superseded": {"superseded_by"},
    "upstreamed": {"upstreamed_to", "upstreamed_at"},
    "rejected": {"rejected_at", "rejection_reason"},
}

# Check 13 (P-0108): in-flight non-terminal proposals created on/after this
# cutover must carry an adequate Current State section. Pre-cutover proposals
# are grandfathered so the 135 pre-G1 proposals don't flood the audit.
CURRENT_STATE_CUTOVER = "2026-06-22"
_CURRENT_STATE_CHECKED_STATUSES = {"pending", "approved", "in-progress"}

# Check 14 (P-0124): the Design & Contract section only exists in the scaffold
# as of P-0124, so grandfather everything created before its landing date —
# older complex proposals never had the section and would flood the audit.
DESIGN_CONTRACT_CUTOVER = "2026-06-23"

# Check 15 (P-0119): the signed check-token grammar for Approval Criteria did
# not exist before this cutover — grandfather everything older.
APPROVAL_CRITERIA_CUTOVER = "2026-07-08"

# Check 16 (P-0119): the execution-class calibrated-gate grammar is new too.
GATE_CALIBRATION_CUTOVER = "2026-07-08"

# Check 23 (P-0142): the approval-signal gate shipped during 2026-11-30, and
# consumers made approvals that day before upgrading (deva-vani content's
# P-0072 to P-0077), so the first fully gated day is the next one. Earlier
# approvals are grandfathered.
APPROVAL_SIGNAL_CUTOVER = "2026-12-01"
# A journal pending->approved this soon after the same file's draft->pending
# was very likely written in the turn that submitted it.
SAME_TURN_APPROVAL_SEC = 120
_APPROVE_LOG_RE = re.compile(r"^- (\d{4}-\d{2}-\d{2}): pending (?:→|->) approved(.*)$")
_JOURNAL_TS_FMT = "%Y-%m-%dT%H:%M:%SZ"

_FRONTMATTER_OPEN = re.compile(r"\A---\s*\n")
_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_HASH_RE = re.compile(r"^[0-9a-f]{7,40}$")
_ID_RE = re.compile(r"^P-(\d{4,})$")
_FILENAME_ID_RE = re.compile(r"^p-(\d{4,})-")
_BODY_TITLE_RE = re.compile(r"^#\s+Proposal\s+(P-\d{4,}):", re.MULTILINE)


def _parse_frontmatter(text: str) -> tuple:
    """Return (frontmatter_dict, error_or_none)."""
    if not _FRONTMATTER_OPEN.match(text):
        return None, "no frontmatter (file must start with '---')"
    end = text.find("\n---\n", 4)
    if end < 0:
        return None, "frontmatter not closed (missing standalone '---' line)"
    body = text[4:end]
    fm = {}
    for line in body.splitlines():
        line = line.rstrip()
        if not line or line.startswith("#"):
            continue
        if ":" not in line:
            continue
        key, _, val = line.partition(":")
        key = key.strip()
        val = val.strip()
        if val.startswith('"') and val.endswith('"'):
            val = val[1:-1]
        if val.startswith("'") and val.endswith("'"):
            val = val[1:-1]
        if val.startswith("[") and val.endswith("]"):
            inner = val[1:-1].strip()
            items = [x.strip().strip("'\"") for x in inner.split(",") if x.strip()]
            fm[key] = items
        else:
            fm[key] = val
    return fm, None


def _git_hash_resolves(h: str, repo_root: Path) -> bool:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "--verify", h],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            timeout=5, cwd=str(repo_root),
        )
        return result.returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        return False


def _is_new_scheme(filename: str) -> bool:
    """True iff filename matches p-NNNN- prefix (v1.1.0 new ID scheme)."""
    return bool(_FILENAME_ID_RE.match(filename))


def _validate_one(rel_path: str, full_path: Path, repo_root: Path,
                  region: str, is_new_scheme: bool,
                  valid_agents: set | None = None) -> list:
    """Validate one proposal file. Returns list of error strings (empty = ok).

    Args:
        rel_path: path relative to repo_root (or shared_state parent) for messages
        full_path: absolute Path
        repo_root: agent-core repo root (for git rev-parse + superseded_by resolve)
        region: 'in-flight' | 'archive' | 'legacy' (for error context)
        is_new_scheme: True if filename has p-NNNN- prefix (v1.1.0 rules apply)
        valid_agents: config agent names; in-flight `agent` must be one of
            them. None skips the membership check (form check still applies).
    """
    errors = []
    try:
        text = full_path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [f"cannot read: {exc}"]

    fm, err = _parse_frontmatter(text)
    if err:
        return [err]

    # Check 2: required fields (v1.0.0 always; v1.1.0 only for new-scheme)
    base_required = ("status", "created")
    for f in base_required:
        if f not in fm:
            errors.append(f"missing required field: {f}")
    if is_new_scheme:
        for f in ("id", "agent"):
            if f not in fm:
                errors.append(f"missing v1.1.0 required field: {f}")
    if any("missing required field: status" in e for e in errors):
        return errors

    status = fm["status"]
    # Check 3: enum
    if status not in VALID_STATUS:
        errors.append(f"status '{status}' not in enum {sorted(VALID_STATUS)}")
        return errors

    # v1.6.0 (P-0130): agent is a config agent name (was a fixed upstream enum)
    if is_new_scheme and "agent" in fm:
        agent = str(fm["agent"])
        if not AGENT_NAME_RE.match(agent):
            errors.append(f"agent '{agent}' is not a valid agent name")
        elif (region == "in-flight" and valid_agents is not None
              and agent not in valid_agents):
            errors.append(
                f"agent '{agent}' not in config agents {sorted(valid_agents)}"
            )

    # Check 4: state-conditional fields
    needed = REQUIRED_BY_STATUS.get(status, set())
    missing = needed - set(fm.keys())
    if missing:
        errors.append(f"status={status} requires fields: {sorted(missing)}")

    # Check 5: hash resolves
    if status == "implemented" and "implemented_in" in fm:
        h = fm["implemented_in"]
        if not _HASH_RE.match(h):
            errors.append(f"implemented_in '{h}' not a hex hash")
        elif not _git_hash_resolves(h, repo_root):
            errors.append(f"implemented_in '{h}' does not git rev-parse")

    # Check 6: superseded_by bidirectional
    if status == "superseded" and "superseded_by" in fm:
        target_rel = fm["superseded_by"]
        target = repo_root / target_rel
        if not target.is_file():
            errors.append(
                f"superseded_by '{target_rel}' points to non-existent file"
            )
        else:
            try:
                t_text = target.read_text(encoding="utf-8")
            except OSError:
                errors.append(f"cannot read superseded_by target: {target_rel}")
            else:
                t_fm, _ = _parse_frontmatter(t_text)
                if t_fm:
                    supersedes = t_fm.get("supersedes", [])
                    if isinstance(supersedes, str):
                        supersedes = [supersedes]
                    if rel_path not in supersedes:
                        errors.append(
                            f"superseded_by '{target_rel}' lacks back-reference "
                            f"in its 'supersedes' list"
                        )

    # Check 7: date format + ordering
    date_fields = ("created", "approved_at", "started_at", "implemented_at",
                   "rejected_at", "upstreamed_at")
    dates = {}
    for f in date_fields:
        if f in fm:
            v = fm[f]
            if not _DATE_RE.match(v):
                errors.append(f"{f} '{v}' not ISO YYYY-MM-DD")
            else:
                try:
                    dates[f] = _dt.date.fromisoformat(v)
                except ValueError:
                    errors.append(f"{f} '{v}' invalid date")

    if "created" in dates:
        for f, d in dates.items():
            if f != "created" and d < dates["created"]:
                errors.append(f"{f} {d} earlier than created {dates['created']}")

    # Check 8: three-way id consistency (v1.1.0 only)
    if is_new_scheme:
        errors.extend(_check_three_way_id(full_path.name, fm, text))

    # Check 17 (P-0123, issue #136): upstreamed_to external-ref format.
    # Format-validate via the SHARED proposal_lib predicate (same verdict +
    # message the writer's fail-fast raises), then STOP — never stat a local
    # file, never seek a back-reference (the replacement lives in another repo
    # by construction; cross-repo resolution is a deliberate non-goal, schema
    # §5.6). Local `superseded` (Check 6) is untouched.
    if status == "upstreamed" and "upstreamed_to" in fm:
        try:
            sys.path.insert(0, str(Path(__file__).resolve().parent))
            from proposal_lib import validate_upstreamed_ref
        except Exception:
            errors.append(
                "Check 17: cannot import validate_upstreamed_ref predicate "
                "from proposal_lib (upstreamed_to left unvalidated)"
            )
        else:
            ok, reason = validate_upstreamed_ref(fm["upstreamed_to"])
            if not ok:
                errors.append(f"Check 17: {reason}")

    return errors


def _check_three_way_id(filename: str, fm: dict, text: str) -> list:
    """Check 8: filename `p-NNNN-` ↔ frontmatter id `P-NNNN` ↔ body H1.

    Body H1 must appear within first 50 lines (search heuristic).
    """
    errors = []
    file_m = _FILENAME_ID_RE.match(filename)
    file_nnnn = file_m.group(1) if file_m else None

    fm_id = fm.get("id", "")
    fm_m = _ID_RE.match(fm_id)
    fm_nnnn = fm_m.group(1) if fm_m else None

    # Body H1 within first 50 lines after frontmatter
    end = text.find("\n---\n", 4)
    body = text[end + 5:] if end >= 0 else ""
    body_head = "\n".join(body.splitlines()[:50])
    body_m = _BODY_TITLE_RE.search(body_head)
    body_id = body_m.group(1) if body_m else None
    body_nnnn = body_id.split("-")[1] if body_id else None

    if not file_nnnn:
        errors.append(f"Check 8: filename '{filename}' lacks p-NNNN- prefix")
    if not fm_nnnn:
        errors.append(f"Check 8: frontmatter id '{fm_id!r}' not P-NNNN format")
    if not body_nnnn:
        errors.append("Check 8: body H1 lacks `# Proposal P-NNNN:` within first 50 lines")

    nnnns = [n for n in (file_nnnn, fm_nnnn, body_nnnn) if n]
    if len(set(nnnns)) > 1:
        errors.append(
            f"Check 8: id mismatch — filename={file_nnnn} "
            f"frontmatter={fm_nnnn} body={body_nnnn}"
        )
    return errors


def _check_mutex_in_flight_archive(in_flight: list, archive: list) -> list:
    """Check 9: same NNNN MUST NOT appear in both in-flight and archive."""
    errors = []
    in_flight_ids = {}  # nnnn -> path
    for p in in_flight:
        m = _FILENAME_ID_RE.match(p.name)
        if m:
            in_flight_ids[m.group(1)] = p
    for p in archive:
        m = _FILENAME_ID_RE.match(p.name)
        if m and m.group(1) in in_flight_ids:
            errors.append(
                f"Check 9 MUTEX: P-{m.group(1)} exists in BOTH "
                f"in-flight {in_flight_ids[m.group(1)]} AND archive {p}"
            )
    return errors


def _check_ledger_completeness(in_flight: list, archive: list, repo_root: Path) -> list:
    """Check 10 (P-0057 Phase 3 C1): every NNNN in fs has ledger entry.

    Bootstraps gracefully — if ledger absent, returns advisory error
    pointing to `proposal_lib.py migrate-ledger`.
    """
    import json as _json
    from governance_core.config import load_proposals_config
    errors = []
    # P-0070 Fix A: resolve the ledger from .governance/config.json's
    # shared_state_root (the source proposal_lib.py uses) -- not a hardcoded
    # parent-relative path, which is wrong for a self-hosted layout.
    ledger_path = Path(load_proposals_config(repo_root)["id_ledger_path"])
    if not ledger_path.exists():
        errors.append(
            f"Check 10 LEDGER: {ledger_path} does not exist — "
            "run `python tools/proposal_lib.py migrate-ledger` to bootstrap"
        )
        return errors
    try:
        ledger = _json.loads(ledger_path.read_text(encoding="utf-8"))
        ledger_ids = {e["id"] for e in ledger.get("entries", []) if isinstance(e, dict)}
    except Exception as e:
        errors.append(f"Check 10 LEDGER: failed to parse {ledger_path}: {e}")
        return errors
    fs_ids = set()
    for p in list(in_flight) + list(archive):
        m = _FILENAME_ID_RE.match(p.name)
        if m:
            fs_ids.add(f"P-{int(m.group(1)):04d}")
    missing = fs_ids - ledger_ids
    for pid in sorted(missing):
        errors.append(
            f"Check 10 LEDGER: {pid} present on filesystem but absent from "
            f"_id_ledger.json — rerun migrate-ledger"
        )
    return errors


def _git_list_feature_branches() -> list[str]:
    """List origin/feature/<*> branches (feature branches only, exclude master)."""
    try:
        result = subprocess.run(
            ["git", "for-each-ref", "--format=%(refname:short)", "refs/remotes/origin/feature"],
            capture_output=True, text=True, timeout=10,
        )
        if result.returncode != 0:
            return []
        return [
            b.strip() for b in result.stdout.splitlines()
            if b.strip().startswith("origin/feature/")
        ]
    except Exception:
        return []


def _git_ls_archive(branch: str) -> list[str]:
    """List proposals/_archive/*/p-NNNN-*.md files on `branch`."""
    try:
        result = subprocess.run(
            ["git", "ls-tree", "-r", "--name-only", branch, "proposals/_archive/"],
            capture_output=True, text=True, timeout=15,
        )
        if result.returncode != 0:
            return []
        return [
            f for f in result.stdout.splitlines()
            if _FILENAME_ID_RE.match(Path(f).name or "")
        ]
    except Exception:
        return []


def _check_cross_branch_archive_collision(repo_root: Path) -> list:
    """Check 11 (P-0057 Phase 3 C2): archive on feature branch must also
    be on master (i.e., feature branch must not be the SoT for any archive).

    Detection rule (corrected from naive "exists on multiple branches"
    which trivially fires for feature branches that contain master
    history): for each feature branch, compute `archive_set(feature) -
    archive_set(master)`. Non-empty diff means the feature branch has
    proposals archived only on itself — exactly the P-0056 dogfood
    pattern that triggered P-0057.
    """
    errors = []
    feature_branches = _git_list_feature_branches()
    if not feature_branches:
        return errors  # offline / no remotes — skip

    def _ids_for(branch: str) -> set[str]:
        ids: set[str] = set()
        for path in _git_ls_archive(branch):
            m = _FILENAME_ID_RE.match(Path(path).name)
            if m:
                ids.add(f"P-{int(m.group(1)):04d}")
        return ids

    master_ids = _ids_for("origin/master")
    for branch in feature_branches:
        feat_ids = _ids_for(branch)
        only_on_feature = feat_ids - master_ids
        for pid in sorted(only_on_feature):
            errors.append(
                f"Check 11 X-BRANCH: {pid} archived on {branch} but NOT on "
                f"origin/master — Art.5.1 requires master as canonical archive "
                f"SoT (feature branch self-archive must merge into master)"
            )
    return errors


def _check_archived_agents(regions: dict, valid_agents: set) -> list:
    """Check 21 (P-0130): WARN-only -- archived / legacy proposals whose
    `agent` is not in the current config (e.g. a retired agent).

    History stays valid: only in-flight proposals must name a current agent.
    """
    warnings = []
    for region in ("archive", "legacy"):
        for path in regions[region]:
            try:
                fm, err = _parse_frontmatter(path.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError):
                continue
            if err or not isinstance(fm, dict) or "agent" not in fm:
                continue
            agent = str(fm["agent"])
            if AGENT_NAME_RE.match(agent) and agent not in valid_agents:
                warnings.append(
                    f"[agent] {path.name}: agent '{agent}' is not in the current "
                    f"config agents {sorted(valid_agents)} (retired agent?)"
                )
    return warnings


# Check 24 (P-0145): the person on an approve line, ` by <agent> (<person>)`.
_APPROVER_RE = re.compile(r" by [A-Za-z0-9_-]+ \(([a-z0-9][a-z0-9-]*)\)\s*$")


def _check_approver_roles(regions: dict, repo_root: Path) -> list:
    """Check 24 (P-0145): WARN-only -- approvals by a person outside their role.

    With config `people`, every in-flight or archived `pending → approved`
    State Log line that names a person must name a listed person whom
    `people.may_approve` allows for that proposal -- the predicate the
    approve gate blocks on. Lines without a person predate `people` and are
    not checked. No-op without `people`. Fails open (no WARN) when the
    predicate cannot be imported.
    """
    warnings = []
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from proposal_lib import _extract_scope_file_tokens, parse_proposal
        from governance_core import people
        from governance_core.config import load_config
    except Exception:
        return warnings  # predicate unavailable -> fail open (WARN-only check)
    try:
        roster = people.load_people(load_config(repo_root).raw)
    except (people.PeopleError, FileNotFoundError) as exc:
        return [f"Check 24 WARN: approvers cannot be checked -- {exc}"]
    if roster is None:
        return warnings
    for path in regions["in-flight"] + regions["archive"]:
        try:
            fm, body = parse_proposal(path)
        except Exception:
            continue
        for line in body.split("\n"):
            m = _APPROVE_LOG_RE.match(line.strip())
            if not m:
                continue
            who = _APPROVER_RE.search(line.strip())
            if not who:
                continue
            ok, reason = people.may_approve(roster, who.group(1), fm,
                                            _extract_scope_file_tokens(body))
            if not ok:
                warnings.append(
                    f"Check 24 WARN: {path.name} approved on {m.group(1)} by "
                    f"{who.group(1)}, who may not approve it -- {reason} (P-0145)")
    return warnings


def _check_current_state_adequacy(in_flight: list, repo_root: Path) -> list:
    """Check 13 (P-0108): WARN-only — in-flight non-terminal proposals created
    on/after CURRENT_STATE_CUTOVER must have an adequate Current State section.

    Shares the `current_state_adequacy` predicate with the `transition --to
    approved` BLOCK so WARN and BLOCK never disagree. Archive + legacy + draft
    + pre-cutover proposals are exempt (grandfathered) so the 135 pre-G1
    proposals don't flood the audit. Fails open (no WARN) if the predicate
    can't be imported -- this is an advisory check, never a hard gate here.
    """
    warnings = []
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from proposal_lib import current_state_adequacy, parse_proposal
    except Exception:
        return warnings  # predicate unavailable -> fail open (WARN-only check)
    for path in in_flight:
        try:
            fm, body = parse_proposal(path)
        except Exception:
            continue
        if fm.get("status") not in _CURRENT_STATE_CHECKED_STATUSES:
            continue
        created = fm.get("created", "")
        if not _DATE_RE.match(created) or created < CURRENT_STATE_CUTOVER:
            continue  # pre-cutover grandfathered
        ok, reason = current_state_adequacy(body)
        if not ok:
            warnings.append(
                f"Check 13 WARN: {path.name} ({fm.get('status')}) "
                f"Current State inadequate — {reason}"
            )
    return warnings


def _check_design_contract_adequacy(in_flight: list, repo_root: Path) -> list:
    """Check 14 (P-0124): WARN-only — in-flight non-terminal COMPLEX proposals
    created on/after DESIGN_CONTRACT_CUTOVER must have an adequate Design &
    Contract section.

    Shares BOTH predicates (`design_contract_adequacy` + `_is_complex_proposal`)
    with the `transition --to approved` BLOCK so WARN and BLOCK never disagree.
    Simple proposals, archive + legacy + draft + terminal + pre-cutover are
    exempt. Fails open (no WARN) if the predicate can't be imported -- advisory
    check, never a hard gate here.
    """
    warnings = []
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from proposal_lib import (
            design_contract_adequacy, _is_complex_proposal, parse_proposal,
        )
    except Exception:
        return warnings  # predicate unavailable -> fail open (WARN-only check)
    for path in in_flight:
        try:
            fm, body = parse_proposal(path)
        except Exception:
            continue
        if fm.get("status") not in _CURRENT_STATE_CHECKED_STATUSES:
            continue
        created = fm.get("created", "")
        if not _DATE_RE.match(created) or created < DESIGN_CONTRACT_CUTOVER:
            continue  # pre-cutover grandfathered
        if not _is_complex_proposal(body):
            continue  # simple proposals are exempt (gate doesn't fire either)
        ok, reason = design_contract_adequacy(body)
        if not ok:
            warnings.append(
                f"Check 14 WARN: {path.name} ({fm.get('status')}) "
                f"Design & Contract inadequate — {reason}"
            )
    return warnings


def _check_approval_criteria_adequacy(in_flight: list, repo_root: Path) -> list:
    """Check 15 (P-0119): WARN-only — in-flight non-terminal proposals created
    on/after APPROVAL_CRITERIA_CUTOVER whose Approval Criteria items lack a
    check token (cmd:/agent-rubric:/human-verify:).

    Shares the `approval_criteria_adequacy` predicate with the transitional
    `transition --to approved` WARN so the two never disagree. Archive + legacy
    + draft + terminal + pre-cutover are exempt (the check-token grammar did not
    exist before). Fails open (no WARN) if the predicate can't be imported.
    """
    warnings = []
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from proposal_lib import approval_criteria_adequacy, parse_proposal
    except Exception:
        return warnings  # predicate unavailable -> fail open (WARN-only check)
    for path in in_flight:
        try:
            fm, body = parse_proposal(path)
        except Exception:
            continue
        if fm.get("status") not in _CURRENT_STATE_CHECKED_STATUSES:
            continue
        created = fm.get("created", "")
        if not _DATE_RE.match(created) or created < APPROVAL_CRITERIA_CUTOVER:
            continue  # pre-cutover grandfathered
        ok, reason = approval_criteria_adequacy(body)
        if not ok:
            warnings.append(
                f"Check 15 WARN: {path.name} ({fm.get('status')}) "
                f"Approval Criteria unsigned — {reason}"
            )
    return warnings


def _check_gate_calibration_adequacy(in_flight: list, repo_root: Path) -> list:
    """Check 16 (P-0119): WARN-only — in-flight non-terminal EXECUTION-CLASS
    proposals created on/after GATE_CALIBRATION_CUTOVER whose phases lack a
    signed + calibrated gate.

    Shares the `gate_calibration_adequacy` predicate with the `transition --to
    approved` BLOCK so WARN and BLOCK never disagree. Non-execution proposals
    are exempt (the gate does not fire). Grandfathers pre-cutover proposals.
    Fails open (no WARN) if the predicate can't be imported.
    """
    warnings = []
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from proposal_lib import gate_calibration_adequacy, parse_proposal
    except Exception:
        return warnings  # predicate unavailable -> fail open (WARN-only check)
    for path in in_flight:
        try:
            fm, body = parse_proposal(path)
        except Exception:
            continue
        if fm.get("status") not in _CURRENT_STATE_CHECKED_STATUSES:
            continue
        created = fm.get("created", "")
        if not _DATE_RE.match(created) or created < GATE_CALIBRATION_CUTOVER:
            continue  # pre-cutover grandfathered
        if not fm.get("execution"):
            continue  # non-execution proposals exempt (gate doesn't fire)
        ok, reason = gate_calibration_adequacy(body)
        if not ok:
            warnings.append(
                f"Check 16 WARN: {path.name} ({fm.get('status')}) "
                f"gate calibration — {reason}"
            )
    return warnings


def _check_workflow_declaration(in_flight: list) -> list:
    """Check 22 (P-0134): WARN-only — in-flight non-terminal ORCHESTRATED
    proposals (`orchestration: workflow`) whose Workflow Execution declaration
    is incomplete.

    Shares the `workflow_declaration_adequacy` predicate with the `transition
    --to approved` BLOCK so WARN and BLOCK never disagree. No cutover: the field
    did not exist before P-0134, so every carrier is new. Fails open (no WARN)
    if the predicate can't be imported.
    """
    warnings = []
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from proposal_lib import (is_orchestrated, parse_proposal,
                                  workflow_declaration_adequacy)
    except Exception:
        return warnings  # predicate unavailable -> fail open (WARN-only check)
    for path in in_flight:
        try:
            fm, body = parse_proposal(path)
        except Exception:
            continue
        if "status" not in fm or fm["status"] not in _CURRENT_STATE_CHECKED_STATUSES:
            continue
        if not is_orchestrated(fm):
            continue
        ok, reason = workflow_declaration_adequacy(body)
        if not ok:
            warnings.append(
                f"Check 22 WARN: {path.name} ({fm['status']}) "
                f"workflow declaration — {reason}"
            )
    return warnings


def _ledger_ids(repo_root: Path) -> set:
    """Return the P-NNNN ids recorded in the id ledger (empty if unreadable).

    Check 18 treats the ledger as a second source of "this id exists": in a
    multi-clone project the origin proposal may live in another clone whose
    files this audit cannot see, while the shared ledger still records it.
    An absent / unparseable ledger is Check 10's concern, not this one's.
    """
    import json as _json
    from governance_core.config import load_proposals_config
    try:
        ledger_path = Path(load_proposals_config(repo_root)["id_ledger_path"])
        ledger = _json.loads(ledger_path.read_text(encoding="utf-8"))
        return {e["id"] for e in ledger["entries"]
                if isinstance(e, dict) and "id" in e}
    except Exception:  # noqa: BLE001 -- best-effort second source
        return set()


def _check_approval_signals(regions: dict, repo_root: Path) -> list:
    """Check 23 (P-0142): WARN-only -- approvals on/after APPROVAL_SIGNAL_CUTOVER.

    (a) Every in-flight or archived `pending → approved` State Log line must
        quote the owner's id-bound signal for that proposal, with the same
        `approval_signal_present` predicate as the approve BLOCK and the
        templates of config `proposal_approval_signals`.
    (b) Multi-agent only (the shared_state journal is a no-op with one
        agent): a journal `transition pending->approved` less than
        SAME_TURN_APPROVAL_SEC after the same file's `transition
        draft->pending` is a likely same-turn approval.
    Earlier approvals are grandfathered. Fails open (no WARN) if the
    predicate can't be imported -- an advisory check, never a hard gate.
    """
    warnings = []
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from proposal_lib import (approval_signal_present, approval_signals,
                                  parse_proposal)
        from governance_core.config import load_config
    except Exception:
        return warnings  # predicate unavailable -> fail open (WARN-only check)
    try:
        templates = approval_signals(load_config(repo_root).raw)
    except (ValueError, FileNotFoundError) as exc:
        templates = None
        warnings.append(f"Check 23 WARN: approvals cannot be checked -- {exc}")
    for path in (regions["in-flight"] + regions["archive"]) if templates else []:
        try:
            fm, body = parse_proposal(path)
        except Exception:
            continue
        pid = _fm_str(fm, "id")
        for line in body.split("\n"):
            m = _APPROVE_LOG_RE.match(line.strip())
            if not m or m.group(1) < APPROVAL_SIGNAL_CUTOVER:
                continue
            if not approval_signal_present(m.group(2), pid, templates):
                warnings.append(
                    f"Check 23 WARN: {path.name} approved on {m.group(1)} without "
                    f"the owner's signal for {pid} in the State Log note "
                    f"(config proposal_approval_signals) -- confirm the owner "
                    f"approved it (P-0142)")
    try:
        from governance_core import ownership
        records = ownership.journal_records(ownership.shared_root(repo_root),
                                            rotated=True)
    except Exception:
        records = []  # no journal or no topology -> nothing to time
    submitted: dict = {}
    for rec in records:
        if not all(k in rec for k in ("ts", "op", "path")):
            continue
        try:
            when = _dt.datetime.strptime(rec["ts"], _JOURNAL_TS_FMT)
        except (TypeError, ValueError):
            continue
        if rec["op"] == "transition draft->pending":
            submitted[rec["path"]] = when
        elif (rec["op"] == "transition pending->approved"
              and rec["path"] in submitted
              and rec["ts"][:10] >= APPROVAL_SIGNAL_CUTOVER):
            gap = (when - submitted[rec["path"]]).total_seconds()
            if gap < SAME_TURN_APPROVAL_SEC:
                warnings.append(
                    f"Check 23 WARN: {rec['path']} approved {int(gap)} s after "
                    f"submit -- likely in the same turn, though a quick genuine "
                    f"reply is possible; compare the approve note with the "
                    f"owner's own later message (P-0142)")
    return warnings


def _check_related_ids(regions: dict, repo_root: Path) -> list:
    """Check 18 (P-0128 Phase A): `related` proposal ids must resolve.

    A `related` element in global-id form (`P-NNNN`) must name a proposal
    that exists in the scanned corpus (in-flight | archive | legacy) or in
    the id ledger, and must not be the proposal's own id. An element that
    looks like an id attempt but is not well-formed (`P-12`, `p-0123`) is a
    typo and fails too. Any other element (relative path, knowledge entry)
    keeps its free-form meaning and is not validated. Single-directional:
    the target is NOT required to reference back (same non-goal as
    `upstreamed_to`, schema §5.6). Predicates shared with the writer
    (`proposal_lib link`), so audit and write-time verdicts cannot drift.
    """
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        from proposal_lib import classify_related_ref
    except Exception:
        return ["Check 18: cannot import classify_related_ref predicate "
                "from proposal_lib (related ids left unvalidated)"]

    files = [p for group in regions.values() for p in group]
    known = _ledger_ids(repo_root)
    for p in files:
        m = _FILENAME_ID_RE.match(p.name)
        if m:
            known.add(f"P-{int(m.group(1)):04d}")

    errors = []
    for p in files:
        try:
            fm, err = _parse_frontmatter(p.read_text(encoding="utf-8"))
        except OSError:
            continue
        if err or "related" not in fm or not isinstance(fm["related"], list):
            continue
        own = fm["id"] if "id" in fm else ""
        for ref in fm["related"]:
            kind = classify_related_ref(ref)
            if kind == "malformed-id":
                errors.append(
                    f"Check 18: {p.name}: related {ref!r} looks like a "
                    f"proposal id but is not `P-NNNN` (capital P, hyphen, at least four digits)")
            elif kind == "id" and ref == own:
                errors.append(
                    f"Check 18: {p.name}: related {ref} is the proposal's own id")
            elif kind == "id" and ref not in known:
                errors.append(
                    f"Check 18: {p.name}: related {ref} resolves to no "
                    f"proposal (not in in-flight / archive / legacy, not in "
                    f"the id ledger)")
    return errors


def _collect_files(repo_root: Path) -> dict:
    """Return {region: [path, ...]} for the 3 scan regions.

    - in-flight: <shared_state_root>/proposals/<agent>/p-*.md
                 (shared_state_root from .governance/config.json -- P-0070)
    - archive:   <repo_root>/proposals/_archive/<YYYY>/p-*.md
    - legacy:    <repo_root>/proposals/*.md (top level, excluding _archive,
                 templates, and `_*.md` discussion artifacts)
    """
    from governance_core.config import load_proposals_config
    out = {"in-flight": [], "archive": [], "legacy": []}

    # P-0070 Fix A: in-flight proposals live under the configured
    # shared_state_root, not a hardcoded parent-relative path.
    shared_state_root = Path(
        load_proposals_config(repo_root)["shared_state_proposals_dir"])
    if shared_state_root.is_dir():
        for sub in sorted(shared_state_root.iterdir()):
            if not sub.is_dir():
                continue
            for p in sorted(sub.glob("*.md")):
                if p.name == "README.md":
                    continue
                out["in-flight"].append(p)

    archive_root = repo_root / "proposals" / "_archive"
    if archive_root.is_dir():
        for p in sorted(archive_root.rglob("*.md")):
            out["archive"].append(p)

    legacy_root = repo_root / "proposals"
    if legacy_root.is_dir():
        for p in sorted(legacy_root.glob("*.md")):
            if not p.is_file():
                continue
            if p.name.startswith("_"):  # _review_*.md / _handoff_*.md / etc
                continue
            out["legacy"].append(p)
        # templates exclusion at deeper level
        for p in sorted((legacy_root).rglob("*.md")):
            parts = p.relative_to(legacy_root).parts
            if parts and parts[0] == "templates":
                continue
            # _archive already collected separately

    return out


# ---------------------------------------------------------------------------
# Checks 19-20: sender-anchored cross-agent handoff linkage.
# ---------------------------------------------------------------------------
_TERMINAL_DONE = {"implemented", "superseded", "upstreamed"}
# Check 20: `handoff_to` lands with schema v1.5.0 (P-0128 Phase B); grandfather
# everything created before that so historical drafts don't flood the audit.
HANDOFF_CUTOVER = "2026-10-15"
_BODY_H1 = re.compile(r"^#\s+Proposal\s+P-\d{4,}:\s*(.+)$", re.MULTILINE)


def _fm_str(fm: dict, key: str) -> str:
    """Return frontmatter scalar `key` as a string, or "" when absent."""
    if key not in fm:
        return ""
    val = fm[key]
    return val if isinstance(val, str) else ""


def _build_proposal_index(regions: dict) -> dict:
    """Index the whole corpus for the handoff checks (Checks 19-20).

    Returns {pid: {agent, status, related, handoff_to, region, created}},
    one cross-region pass shared by both checks (each needs whole-corpus
    visibility: a back-link may live in another region than the handoff).
    Absent scalar fields are "" (an absent status reads as draft);
    `related` is always a list.
    """
    idx: dict = {}
    for region, files in regions.items():
        for full in files:
            try:
                fm, _ = _parse_frontmatter(full.read_text(encoding="utf-8"))
            except OSError:
                continue
            if not fm:
                continue
            pid = _fm_str(fm, "id")
            if not pid:
                continue
            related = fm["related"] if "related" in fm else []
            if isinstance(related, str):
                related = [related] if related else []
            idx[pid] = {
                "agent": _fm_str(fm, "agent"),
                "status": _fm_str(fm, "status") or "draft",
                "related": list(related),
                "handoff_to": _fm_str(fm, "handoff_to"),
                "region": region,
                "created": _fm_str(fm, "created"),
            }
    return idx


def _handoff_closed(pid: str, info: dict, index: dict) -> bool:
    """Is the `handoff_to: X` on proposal `pid` CLOSED? (closure predicate)

    (a) `pid` is terminal-done AND owned by the target X (X implemented its
        own proposal); OR
    (b) some proposal owned by X carries `pid` in its `related` (X
        implemented in a separate proposal that back-links); OR
    (c) `pid` was rejected -- the recommendation was declined, so nothing is
        owed (hub addition to the consumer's reference predicate).
    """
    x = info["handoff_to"]
    if info["status"] == "rejected":
        return True
    if info["status"] in _TERMINAL_DONE and info["agent"] == x:
        return True
    for qinfo in index.values():
        if qinfo["agent"] == x and pid in qinfo["related"]:
            return True
    return False


def _check_open_handoffs(index: dict) -> list:
    """Check 19: a `handoff_to: X` stays a standing WARN until CLOSED.

    The sender-anchored core mechanism: a dropped cross-agent research->impl
    handoff surfaces as a persistent, non-silent audit debt (not reliant on a
    human remembering to link). See `_handoff_closed` for the closure predicate.
    Advisory (WARN) -- an unclosed handoff is a linkage gap, not a file-integrity
    failure. Known residual: a request the target fulfils in place with no
    separate proposal (sender-owned, target != sender) shows a benign WARN
    until the target back-links or the sender clears `handoff_to`
    (`proposal_lib.py link --clear-handoff`).
    """
    warnings: list = []
    for pid, info in sorted(index.items()):
        x = info["handoff_to"]
        if not x:
            continue
        if not _handoff_closed(pid, info, index):
            warnings.append(
                f"Check 19: {pid} handoff_to={x} is OPEN -- no {x}-owned "
                f"proposal back-links {pid} via related, and {pid} was not "
                f"implemented by {x} directly (close with `proposal_lib.py link "
                f"--id <{x} proposal> --related {pid}`)")
    return warnings


def _check_missing_handoff_to(index: dict, in_flight: list, repo_root: Path) -> list:
    """Check 20: in-flight draft targets another agent's scope but no handoff_to.

    Backstop for a sender who didn't set `handoff_to`. Conservative to avoid
    noise: in-flight, non-terminal, created on/after HANDOFF_CUTOVER, and the
    scope-owner inference (`proposal_suggest.handoff_targets` over the title,
    against `<repo_root>/agent_rules/`) yields a non-self target. WARN only;
    silent on a single-agent project (no per-agent allow files).
    """
    warnings: list = []
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import proposal_suggest as _ps
        amap = _ps.load_allow_map(repo_root / "agent_rules")
    except Exception:  # suggest helper absent: fail open (WARN-only check)
        return warnings
    if not amap:
        return warnings
    for full in in_flight:
        try:
            text = full.read_text(encoding="utf-8")
        except OSError:
            continue
        fm, _ = _parse_frontmatter(text)
        if not fm:
            continue
        pid = _fm_str(fm, "id")
        if pid not in index:
            continue
        info = index[pid]
        if info["status"] in _TERMINAL_DONE or info["status"] == "rejected":
            continue
        if not _DATE_RE.match(info["created"]) or info["created"] < HANDOFF_CUTOVER:
            continue
        if info["handoff_to"]:
            continue
        m = _BODY_H1.search(text)
        title = m.group(1).strip() if m else ""
        targets = _ps.handoff_targets(title, info["agent"], amap)
        if targets:
            warnings.append(
                f"Check 20: {pid} (agent={info['agent']}) title targets another "
                f"agent's scope ({', '.join(targets)}) but has no handoff_to -- "
                f"if this is a cross-agent handoff, run `proposal_lib.py link "
                f"--id {pid} --handoff-to <agent>`")
    return warnings


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--warn-only", action="store_true",
                        help="report errors but exit 0 (transition mode)")
    args = parser.parse_args()

    repo_root = args.root.resolve()
    if not (repo_root / "proposals").is_dir():
        sys.stderr.write(f"[ERROR] {repo_root}/proposals not found\n")
        return 1

    regions = _collect_files(repo_root)
    total = sum(len(v) for v in regions.values())
    if total == 0:
        sys.stdout.write("[INFO] no proposals found in any region\n")
        return 0

    sys.stdout.write(
        f"[SCAN] in-flight={len(regions['in-flight'])} "
        f"archive={len(regions['archive'])} "
        f"legacy={len(regions['legacy'])}\n\n"
    )

    fail_count = 0
    valid_agents = _config_agents(repo_root)

    # Per-file checks
    for region, files in regions.items():
        for full in files:
            try:
                rel = full.relative_to(repo_root).as_posix()
            except ValueError:
                # in-flight files live outside repo_root
                rel = str(full)
            is_new = _is_new_scheme(full.name) or region == "in-flight"
            errors = _validate_one(rel, full, repo_root, region, is_new,
                                   valid_agents)
            if errors:
                fail_count += 1
                sys.stdout.write(f"FAIL [{region}]: {rel}\n")
                for e in errors:
                    sys.stdout.write(f"  - {e}\n")

    # Cross-region Check 9
    mutex_errors = _check_mutex_in_flight_archive(
        regions["in-flight"], regions["archive"]
    )
    for e in mutex_errors:
        fail_count += 1
        sys.stdout.write(f"FAIL [mutex]: {e}\n")

    # Check 10: ledger completeness (P-0057 Phase 3 C1)
    ledger_errors = _check_ledger_completeness(
        regions["in-flight"], regions["archive"], repo_root
    )
    for e in ledger_errors:
        fail_count += 1
        sys.stdout.write(f"FAIL [ledger]: {e}\n")

    # Check 11: cross-branch archive collision (P-0057 Phase 3 C2)
    x_branch_errors = _check_cross_branch_archive_collision(repo_root)
    for e in x_branch_errors:
        fail_count += 1
        sys.stdout.write(f"FAIL [x-branch]: {e}\n")

    # Check 18: related-by-id resolution (P-0128 Phase A)
    for e in _check_related_ids(regions, repo_root):
        fail_count += 1
        sys.stdout.write(f"FAIL [related]: {e}\n")

    # Check 13: Current State adequacy (WARN only, P-0108) — shares the
    # transition --to approved predicate; grandfathers pre-cutover proposals.
    warnings = _check_current_state_adequacy(regions["in-flight"], repo_root)
    # Check 14: Design & Contract adequacy (WARN only, P-0124) — shares the
    # transition --to approved predicate; complex + post-cutover only.
    warnings += _check_design_contract_adequacy(regions["in-flight"], repo_root)
    # Check 15: Approval Criteria signed (WARN only, P-0119) — shares the
    # transitional approve predicate; post-cutover only.
    warnings += _check_approval_criteria_adequacy(regions["in-flight"], repo_root)
    # Check 16: execution-class gate calibration (WARN only, P-0119) — shares
    # the approve BLOCK predicate; execution-class + post-cutover only.
    warnings += _check_gate_calibration_adequacy(regions["in-flight"], repo_root)
    # Check 22: orchestrated proposals' Workflow Execution declaration (WARN
    # only, P-0134) — shares the approve BLOCK predicate.
    warnings += _check_workflow_declaration(regions["in-flight"])
    # Check 23: approvals quote the owner's id-bound signal; same-turn
    # approvals from the journal (WARN only, P-0142).
    warnings += _check_approval_signals(regions, repo_root)
    # Check 24: the approver's role covers the proposal (WARN only, P-0145).
    warnings += _check_approver_roles(regions, repo_root)
    # Check 19/20: sender-anchored open-handoff standing debt (WARN) +
    # missing-handoff_to backstop (WARN).
    _prop_index = _build_proposal_index(regions)
    warnings += _check_open_handoffs(_prop_index)
    warnings += _check_missing_handoff_to(_prop_index, regions["in-flight"], repo_root)
    # Check 21: archived agent not in current config (WARN, P-0130).
    warnings += _check_archived_agents(regions, valid_agents)
    for w in warnings:
        sys.stdout.write(f"WARN: {w}\n")

    sys.stdout.write(
        f"\n[{fail_count}/{total} failures, {len(warnings)} warnings] "
        f"audited {total} proposals across 3 regions\n"
    )

    if fail_count > 0 and not args.warn_only:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
