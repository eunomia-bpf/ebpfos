# Dividing by different batch lengths retained a common baseline

An absolute adjusted cost per record and a relative dispatch benefit answer different questions. Subtracting measurements divided by different batch lengths leaves part of the common baseline, even when that baseline cancels inside each matched hint/guard comparison. [Measured distinction](../../experiments/proto/archive/dispatch/bpf-dispatch-batch-size/analysis.md).

## What happened

On 2026-10-10 [bbe58314](https://github.com/eunomia-bpf/ebpfos/commit/bbe58314dc9162de2810e02a861968226a8b7d5c) compares 64/128/256 records in the same six admitted toy programs, ordinary Clang 18.1.3/BPF v3 and unchanged Linux 7.1.8 #10 verifier/JIT, one-vCPU/4-GiB KVM. Four 256-record warmups precede every timed entry; each trial repeats its same 64-record block for larger lengths, preserving joint target/count/seed frequencies and program addresses. All 7,272 timed BPF batches and 1,212 separately run untimed native batches match the bounded arithmetic/field oracle. [Protocol, identities and nineteen adjacent extracts](../../experiments/proto/archive/dispatch/bpf-dispatch-batch-size/analysis.md); raw `results/proto-bpf-dispatch-batch-size-20261010/`.

Forty-four of 48 absolute adjusted per-record length comparisons have negative middle halves. Yet all sixteen paired changes in per-record hint cost and all eight target-mismatch changes cross zero through their middle halves. Zero/hot0/inline/hint's 256-minus-64 absolute median is −20.965 cycles/record; the paired relative hint-cost change is +1.023 [−8.520, +12.207]. These are descriptive quartiles, not equality or confidence proofs. [Length and relative tables](../../experiments/proto/archive/dispatch/bpf-dispatch-batch-size/analysis.md).

## Root cause

For raw cycles C and shared baseline B, `(C_N−B)/N − (C_64−B)/64` retains `B*(1/64−1/N)`. The baseline cancels in `(hint_N−guard_N)/N` before comparing lengths, and in `(C_N−C_64)/(N−64)`. Inference: attributing an absolute per-record drop to an improved hint would substitute one measured quantity for another. The experiment does not claim to isolate a physical branch or entry cost. [Exact arithmetic and extracts](../../experiments/proto/archive/dispatch/bpf-dispatch-batch-size/analysis.md).

## Options and trade-offs

Absolute adjusted per-record costs are useful for their whole timed window but retain different baseline weights across lengths. Matched within-trial hint/guard differences remove the shared baseline for that relative question, at small analysis effort. Incremental raw batch differences answer another question and retain scheduling/window noise. Subtracting separately summarized medians loses trial pairing. Hardware cycles and TSC stay separate; all 168 negative adjusted-cycle and 24 negative adjusted-TSC samples/outliers remain. No filtering, native-cycle estimate, universal dispatch policy or Linux speed claim follows. Preserving all targets/source effects fits [Design P4/P6/Measurement](../../docs/design.md), with no verifier change. [Protocol and limits](../../experiments/proto/archive/dispatch/bpf-dispatch-batch-size/analysis.md).

## Decision and rule location

The [prototype extractor/tables](../../experiments/proto/archive/dispatch/bpf-dispatch-batch-size/analysis.md) own the explicitly paired quantities; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns truthful measurements. This is a measurement lesson, not a new runtime rule or WK gain. The [runtime-bound proof-work lesson](px2-runtime-bound-reversed-dispatch-proof-work.md) separately owns the verifier result from the same control.

## Notice it early

Write the comparison and units before subtracting summaries. Check where the common baseline cancels, preserve the trial join and complete record frequencies, and distinguish code-site changes from same-address length changes. These are inferred review steps from the retained protocol; no frequency/predictor mechanism was isolated. [Samples/baseline/batch and paired CSVs](../../experiments/proto/archive/dispatch/bpf-dispatch-batch-size/analysis.md).

## Related lessons

[Absolute versus relative warmup](px2-dispatch-warmup-absolute-versus-relative.md), [performance attribution](performance-attribution.md), [paired loops](px2-loop-pairing.md), [runtime-bound proof work](px2-runtime-bound-reversed-dispatch-proof-work.md).
