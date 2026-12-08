---
name: case-fold-block-side-keep-allow-exact
description: "When a path guard must behave on case-insensitive volumes (macOS APFS, Windows) while os.path.normcase/realpath keep case on POSIX: fold every match that leads to a BLOCK, keep every match that leads to an ALLOW on the OS's own compare, watch broad substring patterns that folding widens, and calibrate by simulating macOS on any host"
type: learned
layer: candidate-common
tags: [guards, paths, case-insensitive, macos, security, calibration, portability]
created: 2026-12-08
updated: 2026-12-08
---

# case-fold-block-side-keep-allow-exact

When a path guard must behave on case-insensitive volumes (macOS APFS, Windows) while os.path.normcase/realpath keep case on POSIX: fold every match that leads to a BLOCK, keep every match that leads to an ALLOW on the OS's own compare, watch broad substring patterns that folding widens, and calibrate by simulating macOS on any host

## Preconditions

1. The guard runs on more than one OS, or will soon
2. Some decisions are deny-lists and others are allow-lists

## Workflow

1. Inventory every path compare in the guard and label it by outcome: does a match lead to a block (deny list, protected-tree detection, classification into a stricter bucket) or to an allow (boundary containment, an allow-list, the caller's own partition)
2. Fold (lowercase both sides) every block-side match on every OS; keep allow-side matches on os.path.normcase so a case variant can never widen access, even on a case-sensitive volume
3. When folding decides a target is inside a protected tree but the exact compare does not, classify it only into block buckets (never the allow bucket), e.g. a case-variant shared_state root is lib-only/foreign/other but never own
4. Check every substring pattern before folding it: a pattern like /Windows/ folded also catches any project folder named windows; keep such system-dir patterns exact (Windows already resolves existing dirs to on-disk case) and add a regression case
5. Decide 'the OS's own compare' from os.path.normcase behaviour, not os.name, so one simulation knob covers containment and pattern matching alike
6. Simulate macOS on any host: patch os.path.normcase=posixpath.normcase and os.path.realpath to a non-canonicalizing abspath, in-process for library code and via a python -c runpy wrapper for hook scripts
7. Calibrate against git show HEAD: the case-variant block cases must fail (rc 0 = let through) on HEAD and pass after; allow-side and regression cases pass on both
8. Note that PureWindowsPath.relative_to is case-insensitive on a Windows host, so exact-containment behaviour on POSIX cannot be simulated there; leave that code unchanged rather than claim coverage

## Outputs

- folded block-side compares plus unchanged allow-side compares
- regression case for broad substring patterns
- POSIX-simulation test harness and a HEAD calibration log

## Notes

- Lowercasing everything is wrong: on a case-sensitive Linux volume an allow-side fold admits a sibling directory
- Path.resolve canonicalizes case for existing components on Windows, which hides the bug on a Windows dev host; non-existent case-variant paths expose it
- Precedent: P-0144 Phase 1 (session-boundary-guard, _guard_common), 0.56.2
