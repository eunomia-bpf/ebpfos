# Private diagnostic stack mirrors, 2026-10-03

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The generic entry-root compiler rule now retries finite graphs whose dense
stack mirrors exceed the existing allowance. After the established dense
and opaque-leaf choices fail, an internal diagnostic target can qualify by
the union of accessed eight-byte words. Pointer uses must remain modeled;
returned aliases, pointer merges, integer casts, unknown calls and dynamic
GEPs do not qualify. The logical objects retain their original layout and
complete initialization from unknown map contents, including padding.

The target is then inlined with ordinary LLVM passes:
`always-inline,function(sroa,early-cse,instcombine,simplifycfg,dse,sroa,instcombine)`.
They remove unused padding and can remove unobserved writes into private
mirrors and their unused input loads. No source function is hand-written or
special-cased. The word estimate is only a compiler selection hint; the
stock verifier still checks the emitted frame and remaining instructions.
The 4096-byte map extent, 16-key allowance, 504-byte caller estimate and
verifier limits remain unchanged. No kernel or map-ownership change is made.

The matching set contains 993 BusyBox-executed functions from
`results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`, image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`, and
linked IR `/tmp/u-busybox-ipi-20261003/cmpxchg8-vmlinux.o.0.4.opt.bc`.
Both arms use entry-root base `2f39d319`, caller context `0c03b248`, machine
imports `c434c50b`, ABI `8f6cd71e` and target inlining `90eb351a`.
Other F/P/U, pruning, root-map, arena runtime and KOperation table inputs are
frozen from the existing `3a0298ea` stack. These are the measured frozen
inputs, rather than subsequent shared-checkout compiler changes. Clang/LLVM
is 18.1.3; the matching guest is Linux 7.1.8 with the stock verifier and
unchanged 1,000,000-instruction complexity limit.

The existing conservative raw-closure preflight policy remains unchanged:
724 unmapped-x86 exclusions were reused, and the remaining 269 functions
were extracted once, supplying identical unit IR to both arms. This run
does not test whether early LLVM optimization could clear any of those
preflight exclusions. All emitted objects were loaded afresh.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`, `results/s-busybox-sparse-layout-20261003/optimized/full/`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#sparse-stack-mirrors).
