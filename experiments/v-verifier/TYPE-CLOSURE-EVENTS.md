# Event bitfield reader closures, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

`rb_event_length` and `ring_buffer_event_length` compile with their complete
two-body Linux source closure, pass stock admission and run in separate
four-vCPU KVM tests: **2 admitted / 2 running, 16,384 paired cases, zero
differences**. The native oracle runs the original x86 source bodies in a
separate guest with identical fixtures. Both functions belong to the pinned
configured image, but neither belongs to its 1,012-function BusyBox trace.
**This step adds zero BusyBox-traced functions.**

The source `ring_buffer_event` header contains unsigned `type_len:5` and
`time_delta:27` fields in one 32-bit storage unit, followed by a flexible
array. The source readers keep whole-word loads, masks, the full-word
null-padding comparison, length-word reads and every branch. The outer
reader skips an extension header with the source's bounded zero-or-eight
byte offset, then directly calls the original `rb_event_length` body.
Neither reader imports storage, assembly or an external callee.

The compiled fixture constructs a private 272-byte backing allocation from
the exact source BTF header. It supplies the actual extent and lifetime;
the header's four-byte BTF size does not describe the whole allocation.
There is no constructor export in this two-reader closure, so the fixture
initializes the source fields explicitly. Entry, fixture and both Linux
readers remain four named BPF subprograms. This is a complete caller-context
test, not independent admission of either reader as a public export.

The initial object failed stock admission because LLVM and ELF marked
`ring_buffer_event_length` private while its source debug metadata still
emitted a global BTF function. The verifier consequently checked it with
only the independently described nullable four-byte argument:

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/v-event-bitfield-repeat`, [results/v-event-bitfield-closures-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-event-bitfield-closures-2d3e88d-20261007.tar.gz.md), [results/v-event-bitfield-global-btf-control-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-event-bitfield-global-btf-control-2d3e88d-20261007.tar.gz.md), [results/v-event-bitfield-canonical-admission-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-event-bitfield-canonical-admission-2d3e88d-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-events).
