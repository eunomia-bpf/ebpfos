# A struct-only type walk lost a valid enclosing object

A source enclosing-object view may pass through a union in the actual storage layout. Skipping unions loses that view; treating every overlapping union member as interchangeable would instead invent an unsupported type relationship.

## What happened

The [complete 2026-10-06 report](../history/toolchain-before-end-state/v-native-read-trials/BTF-UNION-CONTAINERS.md) records [ac23a062](https://github.com/eunomia-bpf/ebpfos/commit/ac23a062). `free_tail_page_prepare` had a complete source `folio` view at offset zero from its `page` argument; actual-image BTF embedded that page through a union. The struct-only walker missed it, and the verifier rejected a read beyond `page` at offset 80. Following struct and union record members with exact offsets, matching storage graph and nested size checks recovered five reads at offsets 80, 84, 88, 92 and 144. Pointer alternatives, arrays, bitfields and wrong offsets remained excluded; source qualifiers and tags still had to agree.

The changed object next rejected `bad_page` call permission. Paired four-vCPU KVM stayed 790 built/22 accepted, with zero fresh target admissions. Composition exercised 21 unchanged providers in 4,164 calls; the prior run's 20 reflected one previously admitted provider being uncalled, not a union-rule gain. Host checks included direct/nested embeddings, negative cases and 2,000 native differential pairs. Raw: `results/v-union-containers-6531-20261006.tar.gz`.

On 2026-10-10 SC found this type walk also skipping record-array members.
The tracepoint registration writer recovers a `tp_probes` header from its
first flexible-array element, then stores `rcu_free_old_probes` in its RCU
callback. Following the native element relationship recovers two
`callback_head.func` producers with compatible BTF prototypes; eight other
stores remain unchanged. Fixed elements must fit their declared count;
flexible tails supply the first-element relationship only, without capacity
or allocation authority. Negative compiler controls cover wrong identities,
offsets and unsupported zero-length arrays. APIC and clock remain open;
no immediate admission gain or KVM differential is claimed.
Raw: `results/sc-hub-source-20261010.tar.gz` (`delta.json`, paired store rows,
`controls-stderr.log`, `summary.json`, frozen sources).

## Root cause

The consumer represented enclosing storage relationships as a struct-only graph. The real Linux layout used both record kinds.

## Options and trade-offs

Keeping unions unsupported is safe but incomplete. Accepting all alternatives by equal address would lose active source type, member bounds and tags. Walking the actual record graph with exact source-view matching costs compiler/BTF analysis and preserves original accesses; it supplies a description, not object lifetime, trust or write authority. Broader union, pointer, array and atomic cases need their own source facts. This fits today's typed-memory compilation and unchanged stock checks. The prototype changed a first diagnostic without improving admission or demonstrating performance.

## Decision and rule location

[Design memory and Verification](../design.md), the [union idiom](../idioms/unions-bitfields.md) and [AGENTS.md](../../AGENTS.md) require actual layout and authority. The historic opt-in consumer did not justify general union permission or restoration of native pointer bridges.

## Notice it early

Compare the full source view with binary BTF's embedding path, including unions and nested offsets. Test conflicting alternatives and tags. Track the next raw rejection separately from clearing the initial member-bounds error.
