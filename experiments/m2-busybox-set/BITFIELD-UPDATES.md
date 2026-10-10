# Private bitfield updates: independent measurement

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

M2 reviewed V `f8f01130` and repeated exact-object stock admission on the
canonical four-vCPU KVM guest. This adds **one** configured-image function:
`alps_decode_buttons_v3`. The headline becomes **60/21,462 (0.2796%)**;
31 distinct admitted selections have 58,432 recorded paired cases, zero
differences. These are checked private caller contexts, not arbitrary kernel
entries or a complete subsystem. Neither selected function was BusyBox-traced.

| Selection | Source closure | Fresh canonical admitted bodies | Recorded paired cases | Headline gain |
| --- | --- | --- | ---: | ---: |
| ALPS input/output byte aliases | `alps_decode_buttons_v3` only | driver, fixture, named source body | 4,352 | 1 |
| Private kset construction | `kset_init` only | driver, fixture with source ordinarily inlined | 1,024 | 0 |
| Earlier composed control | both source roots in one fixture | stock load rejected before execution | native 5,120 / BPF 0 | 0 |

M2 rebuilt the archived C++ LLVM/libbpf extractor against the pinned original
linked IR and frozen raw BTF. Selected source bitcode, declarations and source
graphs match the producer bytes for both roots. No source body, signature,
load/store, pointer store or loop was rewritten. The overwritten canonical
ELF is not used to regenerate layouts or repinned.

The unchanged source/body/output join qualifies ALPS. It rejects the kset
root with `measured source root absent from verified program`, even with the
positive inline census supplied. This is an accounting limitation, not a
stock-verifier rejection of the inlined algorithm. The diagnostic ledger
records the constructor without bypassing that join.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/m2-bitfield-update-round-20261007.tar.gz](../../results/m2-bitfield-update-round-20261007.tar.gz).

[Full technical record and rounds](../../docs/history/2026-10-10-m2-busybox-set-rounds.md#bitfield-updates).
