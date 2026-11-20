---
name: survey-consumer-before-detection-check
description: "When adding a read-only detection check that core runs over consumer clones (sync_infra, audits): survey a real consumer read-only first to find runtime-state false positives and forgeable markers, then build, calibrate against the old release, and dry-run on the consumer for the baseline"
type: learned
layer: business
tags: [detection, sync-infra, calibration, consumer]
created: 2026-11-20
updated: 2026-11-20
---

# survey-consumer-before-detection-check

When adding a read-only detection check that core runs over consumer clones (sync_infra, audits): survey a real consumer read-only first to find runtime-state false positives and forgeable markers, then build, calibrate against the old release, and dry-run on the consumer for the baseline

## Preconditions

1. A proposal approves the detection check
2. A real consumer with the multi-clone layout is readable

## Workflow

1. Write a read-only survey script in artifacts/ that applies the planned rules to a real consumer's clones (Glob/Read-level access only, never cd) and logs findings, not file contents
2. Classify every hit: real issue, runtime state that differs per clone (e.g. .direction_check_ts, __pycache__), or expected owner-approved content; turn each false-positive class into an explicit skip rule documented in the contract
3. For any rule that trusts a marker or tag in a file the checked agent can write (e.g. _managed: governance-core), check the exact form the installer writes instead
4. Implement the check beside the existing ones; load shared predicates (e.g. _guard_common) by path so guards, gates and detection use one implementation
5. Add tests per finding class (fail case, allow-list case, ignored runtime-state case) and run them through the CLI as subprocess
6. Calibrate: copy git show <release> versions of the tool plus the NEW tests into artifacts/<p>/calib, run pytest, record which tests fail there; remove the tree
7. Run the installed tool read-only against the real consumer (--project-root <consumer core>) and record the baseline findings in the proposal

## Outputs

- artifacts/<pNNNN>/survey_*.py
- artifacts/<pNNNN>/calibrate*.py
- proposal as-built notes with the baseline

## Notes

- A long check function may already use the parameter name you add (sync_infra check_clone had a local allow); a test that allows and then expects exit 0 catches it
- Hub repo is public: the survey log stays in artifacts/ and names no consumer content
- P-0140 Phase 2 found two design changes this way: extra .py in hooks is FAIL (stdlib shadowing), settings hooks compared to the installer form
