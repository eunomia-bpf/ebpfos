# A probe’s unsequenced counter update changed its branch target

A faulty instruction builder can make a loop probe report wrong traversal counts even when the verifier and runtime behave consistently with the emitted code. Using an incremented instruction index and reading that index in the same unsequenced C expression changed the intended backedge.

## What happened

On 2026-09-19 [9bb94a2b](https://github.com/eunomia-bpf/ebpfos/commit/9bb94a2b) corrected `code[n++] = I(..., L - (n + 1), ...)`: this toolchain evaluated the increment first, targeting `L - 1`, the visit-counter initializer. The baseline printed `visited=1`; saved-index construction and an asserted count produced the expected six visits in KVM. [5049ad1e](https://github.com/eunomia-bpf/ebpfos/commit/5049ad1e) repaired the same defect in the companion walk probe, which had failed its two-node count assertion. Corrected results included the natural 200,001-visit walk.

Raw historical paths are `results/maygoto-probe-backedge-fix-v2-kvm-20260919/`, `results/maygoto-walkprobe-fixed-kvm-20260919/` and failed `results/maygoto-walkprobe-repro1-kvm-20260919/`. These used the then-modified arena-storage kernel, not current stock admission. This workstream reran none of them.

The 2026-09-19 pointer/lifetime battery [56b28ddc](https://github.com/eunomia-bpf/ebpfos/commit/56b28ddc) retained v1–v3 as failed probe iterations: an unsequenced offset put loop initialization inside the loop, so two intended negatives were correctly admitted for the bytes actually sent. Only v4 supplied the declared ten-case result. The raw negative controls therefore cannot establish a verifier weakness; target calculation and emitted bytes must be checked before attributing a verdict.

The correction also narrowed the earlier explanation. The [bb4cb1c README](https://github.com/eunomia-bpf/ebpfos/blob/bb4cb1c12/tests/may-goto-loop-bound/README.md) had settled the `may_goto` target as `index + 1 + offset`, but left the walk count unasserted because arena address construction was not isolated. The [9bb94a2b source patch](https://github.com/eunomia-bpf/ebpfos/commit/9bb94a2b2ae74a401c1d0c278b066bacd941c65d) instead found that the ordinary JA backedge reset the counter and added assertions for both returned and stored counts. This distinguishes a repaired branch-observation bug from any claimed verifier/runtime convention disagreement. Finally, [3c46381a](https://github.com/eunomia-bpf/ebpfos/commit/3c46381a53e8849562ef2f8f848890b1859748e1) sequenced the same index dependency in the minimal counter probe: that variant happened to target the correct instruction on this toolchain, so it was a latent defect, not a measured wrong target. Its recorded KVM result remained terminating, with 158,332,561 iterations and 79 JIT bytes. Raw: `results/maygoto-loopprobe-ubfix-kvm-20260919/`; no run is repeated here.

## Root cause

The instruction index read was unsequenced against its increment. The emitted branch landed before the loop body and reset the observation counter.

## Options and trade-offs

Combining emit and offset arithmetic is terse but introduces undefined C evaluation order. Saving the instruction index before calculating the offset is a small harness fix with no runtime overhead beyond the intended branch. Asserting expected visits catches the observed bug rather than adding a generic gate. The historical may_goto route does not justify current verifier changes or truncating Linux loops; P4 still requires actual source traversal.

## Decision and rule location

The probe builder owns sequenced offset construction; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest bounded evidence and stock semantics. [Design P4](../../docs/design.md) owns preserved source behavior.

## Notice it early

Decode the actual backedge destination and assert complete traversal counts; inspect harness code before blaming pointer coherence or verifier behavior.

## Related lessons

[loop caps short io](loop-caps-short-io.md), [loop scalar range](loop-scalar-range.md), [workload oracle boundaries](workload-oracle-boundaries.md).
