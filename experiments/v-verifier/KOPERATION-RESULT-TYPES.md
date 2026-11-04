# Native result type origins, 2026-10-06

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The C++ LLVM producer now retains the native FUNC ID on KOperation calls and
native VAR identity on typed helper results replacing source VAR reads.
The libbpf type pass recovers those pointer returns and propagates their
pointee through full-width conversions, constant offsets and native fields.
The stock verifier, its limits and kernel source are unchanged.

`b6c94689` adds the metadata interface, `c03714c4` adds its libbpf consumer,
`56fe285c` attaches it at the LLVM emission origins, and `db39f5fc` excludes
opaque pointees. KOperation aggregate results describe only r0/extractvalue
zero; echoed argument-register outputs have no native return description.
Native VAR descriptions seed only the actual typed pointer result, never a
numeric address helper. Scalar/void returns, narrow values, malformed or
missing IDs, non-FUNC nodes, unsupported tags and incomplete pointees remain
untyped. The descriptions confer no allocation bounds, pointer trust,
lifetime or ownership.

The measured source table selects the stock current-task helper rule rather
than the older current-task KOperation rule. At that LLVM emission origin,
the pointer return now retains the original VAR identity, without new
pointee names or field offsets in the compiler. Both origins are exercised
by the compiler fixtures; this does not establish that the cohort uses them.
The optional pointer-read experiment consumes these origins to type
exact child-pointer dereferences through standard `bpf_rdonly_cast`; it remains
outside the product pipeline and retains original null tests and raw values.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-koperation-types-20261006.tar.gz](../../results/v-koperation-types-20261006.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#koperation-result-types).
