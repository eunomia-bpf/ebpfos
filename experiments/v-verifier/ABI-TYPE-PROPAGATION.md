# ABI source-type propagation and metadata repair, 2026-10-05

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The complete pinned cut census remains **1,031 functions / 892 compiled /
222 admitted**, with **(a)/(b)/(c) 101/57/512**. The fresh nine-batch,
four-vCPU KVM reload changes zero selected-object verdicts. V adds **zero
source-bearing admissions and zero composed functions**. The 222 admissions
include 115 source-bearing diagnostic entries and 107 probes; they do not
establish execution with full native arguments. Arena isolation is not
verification of kernel-object accesses.

`02cf78d1` changes the C++ defined-call ABI pass. Whole-value parameter debug
locations identify surviving arguments after dead-argument elimination; an
unambiguous, unmodified source signature is the fallback. Generated argument
frames carry those source types at the actual LLVM frame offsets, including
pointer members. Aggregate-result packing places its result pointer after
the actual surviving arguments. Missing, conflicting, fragmented or
width-coerced descriptions remain unspecified. The pass supplies metadata,
not pointer authority, and leaves source operations intact.

All 101 class (a) roots were rebuilt in controlled typed-entry trials.
Each of three successive frame-metadata variants compiles **100 / admits 0**,
with **21 (a), 37 (b), 42 (c), one codegen failure** and zero terminal changes.
The largest cluster, 79 scalar-dereference roots, becomes **78 compiled /
0 admitted; 14 (a), 32 (b), 32 (c), one codegen failure**. The codegen residue
is `proc_self_get_link`'s unsupported memset/backend path.

The final variant restores the six-field, 40-byte frame of
`shmem_get_folio_gfp` after argument pruning and aggregate-result lowering.
Only `shmem_fault`'s object BTF differs from the control; all 100 executable
sections are identical. Source field types cannot alone establish the live
kernel provenance or ownership required at the remaining scalar, container,
per-CPU and output-pointer boundaries. No scalar-to-trusted-pointer cast or
runtime fallback was added.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-form-origin-20261005.tar.gz](../../results/v-form-origin-20261005.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#abi-type-propagation).
