# Coalesced field-write closure — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The previous C++ write analysis rejects the original min/max source at
`write is not an exact scalar BTF field`: LLVM coalesces structure assignments
into integer stores spanning two adjacent `u32` fields. The generic rule now
enumerates every complete integer/enum BTF leaf covered by such a store or
fixed record copy. It changes the source-write description, preserving the
instruction, address, alignment, volatility, ordering and branches. Padding,
partial leaves, pointers, unions, bitfields and multi-field atomics are refused.
Zero-length layout markers cover no bytes; the scalar regression exposed the
need to skip them. No permission, pointer trust or ownership is generated.

| Original source closure | Compiled | Stock admitted | Running |
| --- | ---: | ---: | ---: |
| `minmax_running_max` → `minmax_subwin_update` | 2 | 2 | 2 |
| `minmax_running_min` → `minmax_subwin_update` | 2 | 2 | 2 |
| Distinct source bodies, shared callee counted once | 3 | 3 | 3 |

The compiled driver calls both roots, each invoking the intact shared callee.
All three are configured-image functions; none is in the 1,012-function
BusyBox trace. The linked program has four definitions and four direct call
sites, no external source implementation or unresolved indirect call. Private
storage has the source's 24-byte `struct minmax` layout and surrounding guards.
The write report has 38 scalar field records covering six distinct sample
leaves and four local-memory records; these are not 38 distinct fields.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-minmax-closures-20261007.tar.gz](../../results/u-minmax-closures-20261007.tar.gz), `results/u-minmax-closures-20261007/repeat`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#minmax-closures).
