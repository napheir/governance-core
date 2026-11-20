---
name: verify-guard-bypass-report-by-probe
description: "When a consumer reports that something runs or writes outside the gc guards: confirm it from the platform docs, enumerate every location of that class, probe the real guards through a test fixture, fix with one shared predicate, then calibrate the tests against the old guards"
type: learned
layer: business
tags: [security, guards, probe, calibration]
created: 2026-11-19
updated: 2026-11-19
---

# verify-guard-bypass-report-by-probe

When a consumer reports that something runs or writes outside the gc guards: confirm it from the platform docs, enumerate every location of that class, probe the real guards through a test fixture, fix with one shared predicate, then calibrate the tests against the old guards

## Preconditions

1. The report names a concrete bypass
2. A guard test fixture exists to reuse

## Workflow

1. Fetch the Claude Code docs for the reported mechanism (sub-agents, hooks, skills) and list EVERY location and field of the same class, including user-level ~/.claude and nested .claude dirs, not just the one reported. Then list the live directories (ls ~/.claude, read-only): the docs miss harness state such as plugins/, shell-snapshots/ (sourced before each Bash command), session-env/ and daemon/
2. Read the guard code at the point of change (edit-write-guard exemptions, scope-guard layers, boundary-guard critical paths) and note what each covers for Edit/Write versus shell
3. Write a probe in artifacts/ that reuses an existing guard test fixture (e.g. tools/test_shared_state_partitions project/_hook/_bash) and prints ALLOWED or BLOCKED for each Write and shell form as a business role
4. Read the consumer's live files read-only (Glob/Grep, never cd) to see whether the gap was used; record a clean baseline
5. Draft a proposal in shared_state (hub repo is public): one predicate in _guard_common shared by both guards and check_scope, detection by core from its own clone, and a hub supply-chain check
6. Implement; patch files with scripts written by the Write tool (not heredocs), spelling any print call as a runtime string
7. Calibrate: copy git show <release> versions of the hooks and check_scope plus the NEW tests into a temp tree and run pytest there; the new block tests must fail on the old code
8. Rerun the original probe: every business row must read BLOCKED; keep commits local until the release

## Outputs

- artifacts/<pNNNN>/probe_*.py
- artifacts/<pNNNN>/calibrate.py
- shared_state/proposals/core/p-NNNN-*.md

## Notes

- A reported gap is often a symptom: P-0140 started as role-file frontmatter and turned out to be all of .claude except hooks/settings, plus shell writes to the guards themselves
- A crashed guard exits non-zero but not 2, which Claude Code treats as non-blocking, so a corrupted guard is an open guard
- Hub repo is public: neutral STATE/commit wording and no push until the release
