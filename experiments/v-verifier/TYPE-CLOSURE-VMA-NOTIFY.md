# VMA flag-union and callable-pointer closure, 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**Three new configured-image source functions admitted/running:**
`vma_wants_writenotify`, `vma_needs_dirty_tracking` and their original shared
`vma_fs_can_writeback`. Two separate four-vCPU execution guests compare
**4,096 returns and forty-word post-states, zero differences**. Exact-object
canonical stock admission retains all six program bodies. M2's pinned-source,
BTF/body/execution join succeeds. One new source function is BusyBox-traced.

The execution and canonical-admission archives contain the identical object,
SHA256 `af9c771d178f8de6db33b63ee937cd2b0bc9b1fb9e4564cc45cffe1fc42804ee`.

This is a private caller-context flag/callback-presence proof. The file has
NULL mapping; actual inode writeback, callback invocation through Linux's ops
table, concurrent MM lifetime and standalone public contracts remain open.
No native import, substitution, fallback, source-body rewrite, verifier change
or rollout is introduced.

Source Linux: `2d3e88d9fb7725029ffa85e56a6374b204d77a57`, LLVM 18.1.3.
Original IR SHA256:
`d391012a6ba403eb27fae7e187634b678f07a3567e3f0176e1e3df291d356fea`.
Raw source BTF SHA256:
`2148e80a7b616c354403f1642b1d9ed0cb7375e8c6755ccb689601545fdd0798`.
The shared replaced ELF is recorded but not used for fixture generation or
re-pinned. The unchanged saved System.map matches its canonical hash
`72c22af30a79bde3fdbe5adcba2e140ce53da1773ca22e341faeba104db98670`
and contains all three image function names. Only `vma_wants_writenotify`
is in the 1,012-function BusyBox trace, with 38 recorded events.

The source graph is exactly the two roots calling `vma_fs_can_writeback`;
there are no source declarations or unresolved indirect calls. The four
inline-assembly sites are private non-LOCK `btsq` updates constructing local
flag masks. They have no hidden assembly callees. The original algorithm
branches, union storage loads, pointer loads, callback predicates,
protection calculation and source call edges remain intact.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/v-vma-notify-typed-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-vma-notify-typed-2d3e88d-20261007.tar.gz.md), [results/v-vma-notify-canonical-admission-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-vma-notify-canonical-admission-2d3e88d-20261007.tar.gz.md), [results/v-vma-type-controls-2d3e88d-20261007.tar.gz (record)](../../archive/history/data/v-vma-type-controls-2d3e88d-20261007.tar.gz.md).

[Full technical record and rounds](../../archive/history/2026-10-10-v-verifier-rounds.md#type-closure-vma-notify).
