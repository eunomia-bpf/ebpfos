# The collector looked for direct boot observations at nested depth

A result collector can fail after valid guest execution when its directory-depth contract is misread.

## What happened

On 2026-07-29 [fff520e0](https://github.com/eunomia-bpf/ebpfos/commit/fff520e0) records five KVM boots and 20 passing readdir cells. The collector expected five nested observation files, while the actual files were direct `boots/block-*/observations.jsonl`. Raw: `results/experiments/fxmark-readdir-preflight/20260729T080444Z-fxmark-readdir-preflight-v2/`; the result remained unfinished.

## Root cause

The optional collector parameter counted deeper descendants, not the already required direct boot files.

## Options and trade-offs

Omitting that argument retained direct-file and exact row checks at trivial effort. Adding artificial nested copies wastes space and hides the contract error. Linux, stock verification and workload performance are unchanged. P4 evidence remains diagnostic; correcting collection does not retroactively complete the old run.

## Decision and rule location

The historical collector invocation was fixed. Current execution scope lives in [CONTRIBUTING.md](../../CONTRIBUTING.md).

## Notice it early

Check a minimal real result tree against the collector contract, separately from workload execution.

## Related lessons

[workload oracle boundaries](workload-oracle-boundaries.md), [test snapshot runtime fixtures](test-snapshot-runtime-fixtures.md).
