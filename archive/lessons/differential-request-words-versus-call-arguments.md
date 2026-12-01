# Differential request words were mislabeled as call arguments

A correct native/BPF result comparison can report the wrong input domain when
an extractor names transport words as source arguments. Unused request words
and caller masks make those descriptions different.

## What happened

On 2026-10-10 [9fcdf0bcf](https://github.com/eunomia-bpf/ebpfos/commit/9fcdf0bcf566380c87a6ddb3b41254c2f14d0e52)
published the first named extract of `results/v-pruned-integer-result-20261010/`.
Its [historical table](https://github.com/eunomia-bpf/ebpfos/blob/9fcdf0bcf566380c87a6ddb3b41254c2f14d0e52/docs/history/data/v-pruned-integer-result-20261010.paired-outputs-1.csv)
labeled five printed words as `seed_hex` and arguments 0–3. The
[C writer](../../experiments/v-verifier/scalar_differential_runner.c) prints the
decimal case seed, all five request words and the result. The last request
word is unused by this four-argument Linux function.

[3b9a2faeb](https://github.com/eunomia-bpf/ebpfos/commit/3b9a2faebc0f1e54b5a2add6a1eaa89df3147728)
corrected the names to request words 0–4 and added both effective frame values
after the driver's mask. Case 0's raw word 3 is `0x81`, with effective frame 1;
word 4 is `0xffffffff`, not a fifth source argument. The
[corrected table](../history/data/v-pruned-integer-result-20261010.paired-outputs-1.csv)
and [archive assessment](../history/data/v-pruned-integer-result-20261010.tar.gz.md)
retain the repair without rerunning the guest.

The [producer report/CSVs](../../experiments/v-verifier/PRUNED-INTEGER-RESULT-20261010.md)
retain LLVM 18.1.3/BPF v3, 4,096 matching separate native/BPF KVM pairs and
45 results. Native uses canonical Linux #10; BPF execution uses test-run #108,
with separate canonical stock admission. Both callers mask frames 1 and 3
to 0–15 for defined native shifts. The independently admitted global accepts
unrestricted scalar inputs; raw is also retained as the completed tar archive.

## Root cause

Labels shifted across the transport record without following its writer and
generated caller. A printed word does not show the post-mask value or establish
that the callee uses it. The [saved assessment](../history/data/v-pruned-integer-result-20261010.md)
retains equal outputs and corrects input names; no source-value mismatch,
new admission or raw-request corruption is inferred.

## Options and trade-offs

These options are inferred from the repair. Calling every word an argument is
cheap but misstates coverage. Retaining transport names and deriving effective
inputs from the actual caller costs small extraction effort. Removing masks to
match raw labels would permit undefined native shifts and invalidate the oracle
domain. A case count alone hides this limit; exhaustive valid coverage costs
more and is not claimed. None changes product Linux, stock budgets or call
permission. [Design P4 and Measurement](../../docs/design.md) requires a faithful,
stated comparison domain; this experiment times no calls.

## Decision and rule location

The [corrected tables](../history/data/v-pruned-integer-result-20261010.md) own
the schema repair. The C++ [diagnostic driver](../../tools/componentizer/whole_kernel/scalar_test_driver.cpp)
applies identical explicit scalar masks in both arms; these are no product
lowering or restriction on independently checked bodies. [CONTRIBUTING.md](../../CONTRIBUTING.md)
owns honest evidence scope.

## Notice it early

Compare a row with the complete print format and caller argument construction.
Include a value changed by a mask and an unused transport word. Retain raw
words, effective arguments and results separately, and keep the original
erroneous schema in Git.

## Related lessons

[Multivariate sampling](multivariate-input-sampling.md),
[physical result BTF](physical-void-result-btf.md),
[outcome-column selection](result-outcome-column-selection.md).
