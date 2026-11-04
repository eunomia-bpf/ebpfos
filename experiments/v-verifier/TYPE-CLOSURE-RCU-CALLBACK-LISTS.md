# RCU callback-list data closure, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The complete original `rcu_cblist_init`, `rcu_cblist_enqueue`,
`rcu_cblist_flush_enqueue` and `rcu_cblist_dequeue` group passes stock
admission and runs in four-vCPU KVM. **2,048 paired returns and forty-word
states have zero differences** against original Linux IR run separately in
a native Linux guest. The identical object also passes canonical-image
admission. This establishes private callback-list construction and mutation;
**the RCU read-side pilot remains incomplete**. No callback invocation,
publication, grace period or reclamation is exercised.

The configured Linux LLVM graph has four source bodies, no external or
indirect calls, no source storage and no inline assembly. The transfer
export includes the source's inlined initializer. The driver uses the
frozen BTF layouts: 24-byte `rcu_cblist` and 16-byte `callback_head`.
All four lists and four callback records live in one 176-byte allocation
for the entire operation sequence. Callback functions are NULL payloads
and never invoked.

The source initializer produces list heads, self-addressed tail fields and
lengths. The transfer export first produces every callback `next` field;
enqueue then produces links, tails and lengths. The driver never seeds
those pointer fields by casting or inventing their bytes. The two input
groups transfer a list while either emptying or replacing its source.
Occupancy, insertion order, overwritten destination contents and a later
source enqueue vary. Dequeues exercise empty, last-node and repeated-empty
paths. Each group has 1,024 input seeds; the low five bits select 32
operation sequences and all ten bits vary outer guards. These are 64
structural sequences, not 2,048 distinct structures.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/v-rcu-callback-lists-scalar-20261007`, `results/v-rcu-callback-lists-scalar-20261007/closure.o`, `results/v-rcu-callback-lists-canonical-20261007`, `results/v-rcu-callback-lists`.

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-rcu-callback-lists).
