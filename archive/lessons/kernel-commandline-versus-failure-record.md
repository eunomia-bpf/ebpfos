# Kernel command-line text was counted as a panic

Searching boot logs for a failure word can match configuration text rather than a failure event. That produces a false rejection even when the guest workload ran successfully.

## What happened

The June 13 [artifact repair](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-06-13-phase1-validation-and-artifact-gates-implementation.md) found panic=30 and oops=panic from the kernel command line counted as dmesg failures. The detector was changed to actual timestamp-prefixed failure forms; the modified-kernel run `results/phase1/20260613T161016Z-0effa4f9/` passed. The July 13 [routing validation](https://github.com/eunomia-bpf/ebpfos/blob/d8a39e53/docs/tmp/2026-07-13-phase1-make-routing-cleanup.md) separately found broad failed matches only in expected virtme/cfg80211 regulatory-database messages. Those observations were retained as unrelated boot text, not project failures.

## Root cause

The initial matcher used word occurrence rather than the structure and meaning of kernel failure records. The report directly identifies the command-line false positives.

## Options and trade-offs

Recognizing actual failure records and retaining the full raw log repairs the observed false positive at modest parsing effort. Ignoring all panic/warning words would hide real faults. Treating every incidental error string as fatal overrejects valid execution and can distract from the real first failure. These reporting choices change neither Linux behavior nor stock verifier acceptance. Performance interpretation still requires correct workload outcomes, not merely a filtered log.

## Decision and rule location

The historical matcher was repaired. [AGENTS.md Execution evidence](../../AGENTS.md) owns real failures and checks that catch observed bugs; [design Measurement](../../docs/design.md) owns bounded execution evidence.

## Notice it early

Inspect each matched line with its boot stage and record format. Keep configuration arguments, expected diagnostics and actual splats distinguishable without deleting raw negative evidence.
