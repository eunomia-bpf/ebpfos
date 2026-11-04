# Dividing a wrapped checksum lost the function's return bits

A sum modulo 2^64 cannot be divided by the batch length to recover an arbitrary 64-bit return. That oracle can reject equal native and compiled results or miss a difference in their high bits.

## What happened

On 2026-10-03 [f5e7e3a0](https://github.com/eunomia-bpf/ebpfos/commit/f5e7e3a0) changed S's timers to retain the complete last return separately, normalize native returns to their declared integer width, and compare the checksum modulo 2^64 with that retained value. The [six-provider record](https://github.com/eunomia-bpf/ebpfos/blob/f5e7e3a0/experiments/s-composed-perf/README.md#six-live-providers-on-rs-typed-argument-route) reports host regressions reproducing both erroneous oracle outcomes. Four-vCPU KVM measured the actual PELT return 189 in `results/s-composed-perf-20261003/wide-{six-handler-local,six-patched-local,four-patched-local}/`. A host diagnostic compiled a 64-bit identity-return fixture; it was explicitly not KVM evidence for a 64-bit Linux return or the rejected hrtimer provider.

## Root cause

The report identifies information lost when the accumulated sum wrapped. Inference: an arithmetic average was treated as an exact value witness without considering modular overflow and the declared native return width.

## Options and trade-offs

Dividing the checksum is cheap and invalid for wide values. Retaining a full return and checking the expected modular sum adds a small observation field and catches the demonstrated width bug. Comparing every individual result is stronger for variable per-call outputs but adds observation overhead; a repeated fixed-input checksum does not establish arbitrary source behavior. These orchestration changes neither change Linux code nor relax the stock verifier. The linked timer still needed stock admission of its complete caller/callee closure. Timing the correct tested return is necessary for measurement, but correcting an oracle establishes no speedup.

## Decision and rule location

The timer retained full-width results and declared-width normalization. [Design Measurement and P4](../../docs/design.md) requires comparison with the same Linux behavior; [AGENTS.md Execution evidence](../../AGENTS.md) keeps host and KVM claims distinct. This is an observation rule, not a runtime admission check.

## Notice it early

Use returns whose repeated sum crosses 2^64, including values differing only in high bits and narrow signed returns. Compare the retained return and modular checksum independently; do not infer a value by dividing a wrapped sum.

## A complete input interval hid the selected dispatch target, 2026-10-11

The [fixed-selector dispatch prototype](../../experiments/proto/archive/dispatch/boot-selected-dispatch/analysis.md)
retains `results/proto-boot-selected-dispatch-20261011-01/`: XOR with constants
1–8 gives the same aggregate result over inputs 0–4095 for every target.
Every native/JIT sum comparison passes, but it cannot detect choosing another
target. The `-02` retry uses repeated-byte constants, still one XOR per target,
and checks eight distinct target sums before reporting its 1,085 timed pairs.
Both executions remain separate; only the corrected run supplies reported
timings. A batch checksum can lose distinguishing behavior even without integer
overflow. This is a fixture observation, with no measured wrong-target compiler
execution and no verifier or product change.

## Baseline batch checksums, 2026-10-26

The [WK baseline copies/CSV](../../experiments/eval/baseline-replays-20261026/analysis.md) time 113,246,208 variable-input int_sqrt calls across two KVM guests and compare one XOR checksum per batch. STATUS previously said all calls agree, which overstated that observation; it now says batch checksums match. There is no retained return-by-return comparison, so equal checksums cannot establish equality of every result or distinguish every possible wrong-target execution. Both copies, their exact-source fixtures and the timing scopes stay visible; the correction adds no observer, runtime check or new kernel execution.
