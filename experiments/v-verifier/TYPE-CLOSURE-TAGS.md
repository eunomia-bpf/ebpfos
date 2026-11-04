# Tagged mapping reader experiment, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

`folio_anon_vma` and `folio_mapping` now have complete typed closure proofs:
**2 admitted / 2 running, 64 paired cases, zero differences**, in separate
four-vCPU KVM guests. Both original source bodies are retained and executed,
with no native import or unresolved callee. The exact object also passes
stock admission on the canonical image with all six BTF function records.
These are configured-image leaves **outside the BusyBox trace**; traced
coverage increases by zero. Shared tagged publication is not proved.

`kernel/mm/util.c` preserves the actual source algorithms. The anonymous
reader checks `(mapping & 3) == 1`, subtracts one and returns the selected
pointer. The file-mapping reader tests the source slab discriminator, then
returns the mapping only when its two low bits are zero. Swap is disabled in
this source configuration; no swap callee is silently omitted.

Exact source BTF describes a 256-byte folio, 88-byte anonymous mapping and
152-byte file mapping. The eBPF driver constructs the whole folio and writes
its actual mapping field. Initially the targets were private stack objects;
the final fixture uses typed persistent objects in ordinary BPF data-map
storage. The native driver uses real static objects separately. These are
test-owned objects, not imports from a running Linux subsystem. Both source
closures are readers, so there is no owner-construction export to call.

Each reader receives all four tag values, a live target or a zero base, and
four high-byte page-type profiles, including both slab outcomes. Results
compare NULL or fixture target identity; unexpected non-NULL identity is a
separate result. No unrelated physical addresses or shortened digests are
compared. Reserved flag combinations and zero-base encodings are format
diagnostics, not claims about a live producer's published folios. The test
does not establish allocation, publication, reclamation or concurrent MM
lifetime. Source branches and field layouts remain unchanged.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-tagged-source-join-20261007.tar.gz (record)](../../archive/history/data/v-tagged-source-join-20261007.tar.gz.md), `results/v-tagged-units-repeat`, `results/v-tagged-private-units-repeat`, `results/v-tagged-readers-repeat`.

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-tags).
