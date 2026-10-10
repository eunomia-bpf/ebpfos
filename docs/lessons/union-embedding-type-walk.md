# A struct-only type walk lost a valid enclosing object

A source enclosing-object view may pass through a union in the actual storage layout. Skipping unions loses that view; treating every overlapping union member as interchangeable would instead invent an unsupported type relationship.

## What happened

The [complete 2026-10-06 report](../history/toolchain-before-end-state/v-native-read-trials/BTF-UNION-CONTAINERS.md) records [ac23a062](https://github.com/eunomia-bpf/ebpfos/commit/ac23a062). `free_tail_page_prepare` had a complete source `folio` view at offset zero from its `page` argument; actual-image BTF embedded that page through a union. The struct-only walker missed it, and the verifier rejected a read beyond `page` at offset 80. Following struct and union record members with exact offsets, matching storage graph and nested size checks recovered five reads at offsets 80, 84, 88, 92 and 144. Pointer alternatives, arrays, bitfields and wrong offsets remained excluded; source qualifiers and tags still had to agree.

The changed object next rejected `bad_page` call permission. Paired four-vCPU KVM stayed 790 built/22 accepted, with zero fresh target admissions. Composition exercised 21 unchanged providers in 4,164 calls; the prior run's 20 reflected one previously admitted provider being uncalled, not a union-rule gain. Host checks included direct/nested embeddings, negative cases and 2,000 native differential pairs. Raw: `results/v-union-containers-6531-20261006.tar.gz`.

The 2026-10-10 [array-container recovery](array-container-origin.md) has its own record: following native element relationships recovered two callback producers without supplying flexible-tail capacity or allocation authority.

## Root cause

The consumer represented enclosing storage relationships as a struct-only graph. The real Linux layout used both record kinds.

## Options and trade-offs

Keeping unions unsupported is safe but incomplete. Accepting all alternatives by equal address would lose active source type, member bounds and tags. Walking the actual record graph with exact source-view matching costs compiler/BTF analysis and preserves original accesses; it supplies a description, not object lifetime, trust or write authority. Broader union, pointer, array and atomic cases need their own source facts. This fits today's typed-memory compilation and unchanged stock checks. The prototype changed a first diagnostic without improving admission or demonstrating performance.

## Decision and rule location

[Design memory and Verification](../design.md), the [union idiom](../idioms/unions-bitfields.md) and [AGENTS.md](../../AGENTS.md) require actual layout and authority. The historic opt-in consumer did not justify general union permission or restoration of native pointer bridges.

## Notice it early

Compare the full source view with binary BTF's embedding path, including unions and nested offsets. Test conflicting alternatives and tags. Track the next raw rejection separately from clearing the initial member-bounds error.

## Related lessons

The 2026-10-10 [SC anonymous-record check](../../experiments/sc-static-calls/native-anonymous-record.md)
found a related omission: `folio_mark_dirty` uses a GEP whose physical source
record is a native anonymous member inside its containing `folio` union.
Requiring equality with the whole object's physical layout lost three load
types and `address_space_operations.dirty_folio`. Following a unique complete
zero-offset native record recovers that field and the observed stored target
`noop_dirty_folio`; ambiguous layouts and changed first strides remain
unresolved. The nine paired source rows and existing compiler controls are in
`results/sc-native-anonymous-record-20261010.tar.gz`. This establishes source
dependencies only: memory flow and NULL remain, with zero expected immediate
admission gain and WK/KVM acceptance pending.

[Array-container recovery](array-container-origin.md), [member bounds versus allocation](array-member-bounds-versus-allocation.md), [typed memory model](typed-memory-model.md).
