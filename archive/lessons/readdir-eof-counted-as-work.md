# FxMark counted end-of-directory calls as completed entries

A successful directory-read call can return no entry at EOF. Counting that call as useful work turns an enumeration benchmark into a fast EOF loop.

## What happened

The [July 28 readdir plan](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-experiment-plan.md) and [implementation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-implementation.md) found pinned MRDL/MRDM continuing to count calls after readdir_r returned result == NULL. The correction closes and reopens at EOF and increments work only for returned entries. A focused host source check rejected the old EOF loop; the [preflight review](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-28-rq2-fxmark-readdir-preflight-result-review.md) reports the corrected full-tree oracle passing in real KVM under `results/experiments/fxmark-readdir-preflight/20260729T081348Z-fxmark-readdir-preflight-v3/`. These are corrected FxMark results, not unmodified upstream benchmark numbers.

## Root cause

The benchmark used call completion rather than the API’s returned-entry relation as its work unit. The inspection directly diagnoses the missing EOF handling.

## Options and trade-offs

Reopening at EOF retains repeated enumeration with a defined useful-work count, adding the intended directory-open cycle. Counting EOF as work is cheap and changes the measured operation. A one-scan benchmark avoids reopening but asks a different size-sensitive question. Keep source corrections explicit and validate complete unique names; stock verifier acceptance does not fix a wrong native oracle, and these bounded results establish no current product performance.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) owns honest patched-source identities and actual observations; [design Measurement](../../docs/design.md) owns comparable source work. These historical native/FUSE/namei tests supply no closure-complete Linux compiler result.

## Notice it early

Run more iterations than the directory has names. Compare work count with actual returned entries and reject repeated null results counted as progress.
