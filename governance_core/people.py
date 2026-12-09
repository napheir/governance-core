"""Who is acting in a project with several people (P-0145).

contracts/shared_state_ownership.md §3 "People". A project lists its people in
config `people`:

    "people": [
      {"name": "dv-1", "agents": ["core", "content"], "governance": true},
      {"name": "dv-2", "agents": ["platform"], "governance": false}
    ]

A person is identified by their authorization code: the maintainer signs the
person's label into the code as `holder` (contracts/authorization_schema.md
§1.1), so the label cannot be changed on the machine that holds the code.
Without `people` every check here is a no-op: the project has one person, as
before.
"""
from __future__ import annotations

import functools
import hashlib
from pathlib import Path

from governance_core.auth import codec, store

PEOPLE_KEY = "people"
UNKNOWN_PERSON = "unknown"
# A proposal whose Scope names a path under one of these needs the governance
# role, whoever owns its agent.
GOVERNED_PREFIXES = ("contracts/", "agent_rules/", "constitution/")


class PeopleError(ValueError):
    """The people config is malformed, or this clone's person is unknown."""


def load_people(cfg: dict) -> list[dict] | None:
    """Return the validated `people` list of config `cfg`, or None without it.

    Each entry is {"name": <holder label>, "agents": [<agent>, ...],
    "governance": <bool>}. Names are unique and match codec.HOLDER_RE; every
    agent is a configured agent owned by at most one person; at least one
    person holds the governance role. Raises PeopleError otherwise.
    """
    if PEOPLE_KEY not in cfg:
        return None
    people = cfg[PEOPLE_KEY]
    if not isinstance(people, list) or not people:
        raise PeopleError(f"config {PEOPLE_KEY} must be a non-empty list")
    configured = {a["name"] for a in cfg["agents"]}
    names: set = set()
    owner_of: dict = {}
    for entry in people:
        if (not isinstance(entry, dict)
                or set(entry) != {"name", "agents", "governance"}):
            raise PeopleError(f"config {PEOPLE_KEY} entry {entry!r} must have "
                              f"exactly name, agents and governance")
        name = entry["name"]
        if not isinstance(name, str) or not codec.HOLDER_RE.match(name):
            raise PeopleError(f"person name {name!r} must match "
                              f"{codec.HOLDER_RE.pattern}")
        if name in names:
            raise PeopleError(f"person {name!r} is listed twice")
        names.add(name)
        if not isinstance(entry["governance"], bool):
            raise PeopleError(f"person {name!r}: governance must be true or false")
        if not isinstance(entry["agents"], list):
            raise PeopleError(f"person {name!r}: agents must be a list")
        for agent in entry["agents"]:
            if agent not in configured:
                raise PeopleError(f"person {name!r}: {agent!r} is not a "
                                  f"configured agent")
            if agent in owner_of:
                raise PeopleError(f"agent {agent!r} is owned by both "
                                  f"{owner_of[agent]!r} and {name!r}")
            owner_of[agent] = name
    if not any(entry["governance"] for entry in people):
        raise PeopleError(f"config {PEOPLE_KEY} needs at least one person with "
                          f"governance: true")
    return people


def person_entry(people: list[dict], name: str) -> dict | None:
    """The `people` entry called `name`, or None."""
    for entry in people:
        if entry["name"] == name:
            return entry
    return None


@functools.lru_cache(maxsize=8)
def _verified_holder(code_sha: str, code: str) -> str | None:
    """`holder` of a verified code (cached per code within one process)."""
    try:
        payload = codec.verify_auth_code(code, codec.load_bundled_public_key())
    except codec.AuthCodeError as exc:
        raise PeopleError(f"this clone's authorization code does not verify: "
                          f"{exc}") from None
    return payload["holder"] if "holder" in payload else None


def code_holder(project_root: Path, verify: bool = True) -> str | None:
    """The `holder` in this clone's authorization code, or None.

    `verify` checks the signature first (about a second with the bundled
    pure-Python Ed25519); without it the payload is only decoded, which is
    enough for attribution because auth-guard verifies the code on every
    tool call. Raises PeopleError when there is no code, it does not verify
    or decode, or its holder is malformed. The code itself is never logged
    or returned.
    """
    try:
        code = store.read_code(Path(project_root))
    except store.AuthStoreError as exc:
        raise PeopleError(str(exc)) from None
    if code is None:
        raise PeopleError(f"no authorization code at {store.AUTH_CODE_REL}")
    if verify:
        return _verified_holder(hashlib.sha256(code.encode("utf-8")).hexdigest(), code)
    try:
        payload = codec.decode_payload(code)
    except codec.AuthCodeError as exc:
        raise PeopleError(f"this clone's authorization code: {exc}") from None
    holder = payload["holder"] if "holder" in payload else None
    if holder is not None and (not isinstance(holder, str)
                               or not codec.HOLDER_RE.match(holder)):
        raise PeopleError("this clone's authorization code has a malformed holder")
    return holder


def resolve_person(project_root: Path, people: list[dict] | None,
                   verify: bool = True) -> str | None:
    """This clone's person, or None when the project lists no people.

    Raises PeopleError when the code carries no holder or the holder is not
    in `people`. `verify` as in code_holder: the approve gate verifies.
    """
    if people is None:
        return None
    holder = code_holder(project_root, verify)
    if holder is None:
        raise PeopleError(
            "this clone's authorization code names no person (holder); the "
            "project lists people, so ask the maintainer to re-issue the code "
            "with --holder <label> (P-0145)")
    if person_entry(people, holder) is None:
        raise PeopleError(
            f"this clone's code names {holder!r}, which config {PEOPLE_KEY} "
            f"does not list")
    return holder


def current_person(project_root: Path, cfg: dict) -> str | None:
    """Person for records: None without `people`, UNKNOWN_PERSON when unresolved.

    Never raises for an unresolved person, so a write is still recorded; the
    approve gate uses resolve_person and refuses instead. Decodes the code
    without re-verifying it (see code_holder), so hooks stay fast.
    """
    people = load_people(cfg)
    if people is None:
        return None
    try:
        return resolve_person(project_root, people, verify=False)
    except PeopleError:
        return UNKNOWN_PERSON


def needs_governance(fm: dict, scope_tokens: list[str], people: list[dict],
                     person: str) -> str:
    """Why approving this proposal needs the governance role, or "".

    - its Scope names a path under contracts/, agent_rules/ or constitution/;
    - its `agent` is not one of `person`'s agents;
    - its `handoff_to` names an agent that is not one of `person`'s.
    """
    for token in scope_tokens:
        norm = token.replace("\\", "/").lstrip("./")
        for prefix in GOVERNED_PREFIXES:
            if norm.startswith(prefix) or f"/{prefix}" in norm:
                return f"its Scope touches {prefix}"
    entry = person_entry(people, person)
    mine = set(entry["agents"]) if entry is not None else set()
    agent = fm["agent"] if "agent" in fm else ""
    if agent not in mine:
        return f"its agent {agent!r} is not one of {person}'s agents"
    handoff = fm["handoff_to"] if "handoff_to" in fm else ""
    if handoff and handoff not in mine:
        return f"it is handed off to {handoff!r}, not one of {person}'s agents"
    return ""


def may_approve(people: list[dict], person: str, fm: dict,
                scope_tokens: list[str]) -> tuple[bool, str]:
    """(allowed, reason) for `person` approving the proposal `fm`.

    A governance person may approve any proposal; anyone else only when
    needs_governance() finds no reason. One predicate for the approve gate
    and audit Check 24.
    """
    entry = person_entry(people, person)
    if entry is None:
        return False, f"{person!r} is not in config {PEOPLE_KEY}"
    if entry["governance"]:
        return True, ""
    reason = needs_governance(fm, scope_tokens, people, person)
    if reason:
        return False, f"{reason}, so only a person with governance may approve it"
    return True, ""


def describe(people: list[dict], person: str) -> str:
    """One line for doctor: the person, their agents and role."""
    entry = person_entry(people, person)
    if entry is None:
        return person
    agents = ", ".join(entry["agents"]) or "none"
    role = "governance" if entry["governance"] else "own agents only"
    return f"{person} (agents: {agents}; approves: {role})"
