# Original ALPS masked-write closure — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Three compiled / three stock-admitted / three running**, with **1,024 paired
cases and zero differences** in separate four-vCPU native/BPF KVM guests.
The exact object also passes a fresh load on the saved canonical stock image.

`alps_decode_pinnacle` and `alps_decode_rushmore` call the original compiled
`alps_decode_buttons_v3`. All three source bodies have actually loaded FUNC
BTF records. The two root decoders are new configured-image proofs; the
button decoder repeats V's earlier proof and adds no unique image credit.

The old saved C++ write analysis refuses this same source with `write is not
an exact scalar BTF field` (exit134). No before-change BPF object exists for
this pilot, so there is no before-change verifier rejection or run to count.
The new generic C++ rule declares complete BTF bitfields in ordinary masked
updates, alongside existing scalar declarations. Its **22 source write
records** comprise twelve ordinary member stores and ten bitfield records.
All bitfield storage accesses remain one-byte stores at record offset36;
their individual bit offsets288–295 and widths1 are recorded separately.

The old storage value must be from this same pointer within the block, with
no intervening possible write. LLVM known bits establish that inserted bits
cannot change the kept region; the changed mask must equal a union of whole
named BTF integer bitfields. AND clearing and constant OR setting have the
same condition. Partial fields, unmatched padding, unions, unrelated old
storage, volatile/atomic operations and possible clobbers stay refused.
The metadata grants no byte-wide field authority, bounds, ownership or lock.
Physical accesses are still checked by the upstream verifier against the
compiled caller's actual writable allocation. Concurrent packed-field
writers need their own source synchronization protocol.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-masked-write-closures-20261007.tar.gz](../../results/u-masked-write-closures-20261007.tar.gz), `results/u-masked-write-closures-20261007`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#masked-write-closures).
