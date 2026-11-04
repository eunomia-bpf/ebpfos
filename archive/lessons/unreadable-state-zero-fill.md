# A failed state read was replaced with plausible zeros

A failed diagnostic read must remain unknown. Filling it with zeros makes a transport failure indistinguishable from a valid initial epoch with no activity.

## What happened

On 2026-09-22 [commit 185279a0](https://github.com/eunomia-bpf/ebpfos/commit/185279a0) found the monitor replacing a short read or geometry mismatch with 38 zero words. Its body reports that the four-vCPU run `results/selfhost-successor-busybox-echo-kvm-ee7-x5` successfully read all 38 words, with epoch/commits/rollbacks/exact rollback all zero, so fabricated zeros would have looked identical. Those values are attributed to the commit and its test; this audit did not recover the raw read from Git. The fix reported distinct read failures and used OBSERVED or NOT_EXERCISED for actual transaction counters.

The complete [monitor patch and 118-line fixture](https://github.com/eunomia-bpf/ebpfos/commit/185279a0e5c5ed79a8081607da1700ddba8e86cf) distinguish two failures: declared storage must equal `38 * 8` bytes before the HMP query, and the parsed response must contain exactly 38 words afterward. The test calls the real parser on ten-word and 38-word synthetic strings, checks source text for the two refusal messages and absence of zero-fill, and finds the workload oracle's transaction field in an AST dictionary. It also tries to read `runtime-entry-points.json` and `monitor.raw.ndjson` for the historical zero-counter assertion. The commit body reports a positive run and a negative run with zero-fill restored; no invocation was repeated here.

At that revision, the Git tree under this named results directory contains only the [whole diagnosis](https://github.com/eunomia-bpf/ebpfos/blob/185279a0e5c5ed79a8081607da1700ddba8e86cf/results/selfhost-successor-busybox-echo-kvm-ee7-x5/diagnosis.txt). It names a raw monitor hash, attributes a four-vCPU KVM launch stall to unbound static-call templates, and says no BusyBox oracle completed. It does not list the 38 transaction words. The test's input paths describe retained local evidence, not inputs recoverable from that committed tree. Consequently this archive supports the source defect and the authors' reported zero-counter observation, without a newly verified raw zero vector. The [static-call lesson](static-call-bindings.md) covers the separate execution failure.

## Root cause

The fallback erased the distinction between missing observation and valid zero state. The [patch](https://github.com/eunomia-bpf/ebpfos/commit/185279a0) establishes that equivalence in source; its reported zero-counter run supplies the attributed example. Inference from the fixture: parsing a short string and finding refusal text do not execute the main monitor failure branches, test a real truncated HMP response, or establish that every read failure is rejected.

## Options and trade-offs

Zero-fill keeps reports flowing but invents execution evidence. Explicit read failure costs a retry or another diagnostic and preserves honest attribution. A completed workload may coexist with an unobserved replacement; neither should imply the other. This affects reporting effort, not Linux semantics, stock admission or demonstrated runtime speed.

A targeted fake-monitor control could drive wrong geometry and a short response through the actual report path, distinguishing both from a complete all-zero response. That costs modest orchestration effort beyond source-text assertions and directly tests the observed ambiguity; it still supplies no stock verifier admission or KVM execution. This is an available diagnostic option inferred from the [fixture's scope](https://github.com/eunomia-bpf/ebpfos/blob/185279a0e5c5ed79a8081607da1700ddba8e86cf/tests/selfhost-successor-publication-monitor/test_transaction_state_fail_closed.py), not a new required gate. Today's [compiled-runtime measurement](../../docs/design.md) needs actual observations from its own execution, rather than the retired native publication monitor.

## Decision and rule location

[AGENTS.md Execution evidence](../../AGENTS.md) and [design Measurement](../../docs/design.md) own raw observation and bounded claims; the monitor fix was closed historically.

## Notice it early

Inject truncated and wrong-sized reads alongside a genuine all-zero state. Require distinguishable reports, and keep the original transport failure.
