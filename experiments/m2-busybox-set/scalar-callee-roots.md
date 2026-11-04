# Scalar diagnostic caller layouts, 2026-10-03

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The generic entry-root layout walk now accepts a finite nonempty scalar-only
layout, including access through defined callees. Previously, additional
caller inputs needed inferred pointer fields or a negative-offset prefix,
so a bounded scalar input could remain null when another output had already
been selected. These inputs now use a checked map lookup without a stack
mirror or child keys. Source function bodies, unknown scalar contents, the
4096-byte map extent, 16-key allowance and stock verifier are unchanged.
Explicit null tests retain the null input; unsupported offsets, recursion,
empty layouts and oversized extents do not qualify for this additional rule.
This is diagnostic input construction; inferred layouts do not establish
native object ownership, aliasing or external-call contracts.

The matching set contains 993 functions from
`results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`, with image
SHA-256 `1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`
and matching linked IR
`/tmp/u-busybox-ipi-20261003/cmpxchg8-vmlinux.o.0.4.opt.bc`. Both full arms
include root rules at `bee87a2b`, caller context `0c03b248`, counter-field
imports `c434c50b`, ABI `8f6cd71e` and target inlining `90eb351a`. F/P/U,
pruning, maps, arena runtime and the KOperation table are frozen from the
existing `3a0298ea` experiment stack. Clang/LLVM is 18.1.3 and the guest uses
Linux 7.1.8 with the stock verifier and existing upstream complexity limit.

The 724 unchanged unmapped x86 preflight stops were reused; the other 269
functions were extracted once and identical unit IR was supplied to both
arms. All emitted objects were loaded afresh on the matching image.

| Full matching arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Existing caller layout + target inlining | 230/993 | 76/993 |
| Scalar layout rule + target inlining | 230/993 | 77/993 |
| Paired change | +0 | +1 |

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`, `results/s-busybox-scalar-callees-20261003/full/`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#scalar-callee-roots).
