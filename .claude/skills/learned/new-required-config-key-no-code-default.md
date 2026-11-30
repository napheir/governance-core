---
name: new-required-config-key-no-code-default
description: "When a new governance setting must be chosen by the owner (a language-dependent phrase, a policy value): make it a required config key with no code default, read it lazily at its one use site, seed it only for fresh installs, never let upgrade write it, and warn from doctor while it is missing"
type: learned
layer: candidate-common
tags: [config, art4, installer, upgrade, doctor, no-default, calibration]
created: 2026-11-30
updated: 2026-11-30
---

# new-required-config-key-no-code-default

When a new governance setting must be chosen by the owner (a language-dependent phrase, a policy value): make it a required config key with no code default, read it lazily at its one use site, seed it only for fresh installs, never let upgrade write it, and warn from doctor while it is missing

## Preconditions

1. The setting is consumed by one gc tool path (a gate, a check), not by every command
2. The right value differs by project or language, so gc cannot pick it

## Workflow

1. Decide the value is the owner's choice (wording, language, policy): then it is a required key with no code default (Art.4); never .get(k, default) and never a silent fallback
2. Read the key lazily at its single use site through a small seam function (e.g. _approval_signals()), NOT in a shared loader such as load_proposals_config: every other command must keep working on configs that predate the key
3. Validate the shape on read and raise ValueError naming the key and showing the exact JSON line to add, so the refusal is actionable in one step
4. Seed a visible value in installer DEFAULT_CONFIG for fresh installs only; upgrade (preserve_config) does not add it, so the owner picks the value for existing projects
5. Add a doctor WARN (exit code unchanged) when the key is missing or malformed
6. Document the key in its governing contract (git grep the new version number before bumping), the skill that uses it, and the operations manual
7. Set the hub's own value; .governance/config.json is behind the proposal-classify gate, so run the classify step it names first
8. Tests: stub the seam in existing tests that hit the use site; cover missing/malformed raise; drive a real install then a preserve_config upgrade (stub only codec.verify_auth_code) to prove the seed and the no-write, and assert the doctor WARN with caplog
9. Calibrate against HEAD: copy git show HEAD: of the tool next to the new test, and swap governance_core.installer in sys.modules from a conftest that execs the HEAD installer source; expect only guard tests to pass

## Outputs

- the use-site seam and validator in the consuming tool
- DEFAULT_CONFIG seed and doctor WARN in installer.py
- contract section and version entry
- tests plus a calibration log under artifacts/

## Notes

- Putting the key in a shared loader turns one missing key into a crash of every proposal or audit command after upgrade
- If upgrade really must write the key, follow installer-writes-into-consumer-owned-file instead (own one key, preserve the rest, never overwrite an owner value)
- The seam doubles as the test stub point, matching the existing _lock_path/_write_snapshot seams
- Precedent: P-0142 proposal_approval_signals (0.55.0)
