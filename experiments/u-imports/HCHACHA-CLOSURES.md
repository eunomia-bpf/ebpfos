# Integer-buffer write closure — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The retained code audit found no further native-route implementation in
`tools/`, `runtime/` or `kernel/kernel/ebpfos/`. Prior removal/build/regression
evidence is in the [removal record](../../archive/history/2026-10-06-transitional-removal.md).
No native caller argument helper is introduced.

The generic C++ source-write analysis now records byte footprints for buffers
of any BTF integer element type, rather than requiring one-byte elements.
This supplies no pointer trust, enclosing allocation or write permission.
Stores/copies and their widths, addresses, alignment and ordering remain
unchanged; stock caller-context verification proves the actual accesses.
Void, pointer-element and record buffers receive no integer-buffer rule.

The previous tool stops on the original `hchacha_block_generic` at
`write is not an exact scalar BTF field` (`baseline.log`). After the rule,
the complete original closure compiles, links, passes the stock verifier and
runs, without unresolved external or indirect source calls.

| Source closure | Compiled | Admitted | Running |
| --- | ---: | ---: | ---: |
| `chacha_permute` | 1 | 1 | 1 |
| `hchacha_block_generic` → `chacha_permute` | 2 | 2 | 2 |
| Distinct source bodies in this pilot | 2 | 2 | 2 |

One compiled fixture calls both source functions as private subprograms. The
write report records 16 state-word stores, two 16-byte output copies at offsets
0 and 16, and the 64-byte local copy and scrub. The original memory-clobber
barrier remains. The fixture supplies aligned private state and integer/byte
output storage, with surrounding guards; no live native object is used.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-hchacha-closures-20261007.tar.gz (record)](../../archive/history/data/u-hchacha-closures-20261007.tar.gz.md), `results/u-hchacha-closures-20261007/repeat`.

[Full technical record and rounds](../../archive/history/2026-10-10-u-imports-rounds.md#hchacha-closures).
