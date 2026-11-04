# BTF field recovery trial, 2026-10-05

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The generic constant-field recovery candidate adds **zero admissions** and is
not integrated into the compiler. Type propagation remains unresolved. A
fresh full KVM reload of M2's current frozen selection reproduces **892
compiled / 222 admitted**, with **(a)/(b)/(c) = 101/57/512** and zero changed
per-root verdicts. The [670-row decision table](cut-decision-table-pinned892-222-20261005.tsv)
records the current first failures. The source audit separates those 222
admissions into **115 source-bearing entries and 107 probes**; source presence
after diagnostic argument specialization does not prove the complete native
argument contract. No V source-bearing or composed gain was measured.

The largest initial cluster is 79 scalar dereferences. The trial also covers
all other current (a) roots, for 101 selected functions. It uses the exact
pinned `20261004-f696333e3` linked IR, image and BTF; frozen libbpf `cc0b1e61`;
cached F/P/U, section, import and inlining plugins from `655944a7`; and the
ABI/static-stack fixes from `40e7c774`. The driver and compiler sources are
captured with the raw results. Both variants use the same native cuts,
provider inputs, callback discovery, typed fentry entry and compiler passes.

The experimental LLVM pass follows source debug pointer types and BTF
member types through pointer loads and width-preserving casts. It recovers
constant byte GEPs at BTF field boundaries as struct GEPs, retaining their
addresses, inbounds property and source locations. Names and sizes resolve
against the matching BTF; ambiguous names and field starts are skipped.
When opaque-pointer optimization has removed the original LLVM struct, the
candidate can reconstruct its byte layout from BTF. This is source field
recovery, not a declaration of pointer trust, lifetime or writable ownership.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-type-flow-20261005.tar.gz](../../results/v-type-flow-20261005.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-field-recovery).
