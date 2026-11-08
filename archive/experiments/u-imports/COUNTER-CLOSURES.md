# Complete private file-counter closures — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

**New source functions: 2 compiled / 2 admitted / 2 running.**
`__file_ref_put` and its complete direct callee `__file_ref_put_badval`,
extracted from the canonical `2d3e88d9f` Linux LTO IR, run together in the
stock verifier's checked private-fixture caller context. No source callee
is omitted, replaced or registered as a native import.

| Measurement | Result |
| --- | --- |
| Distinct source functions | 2 |
| Linked definitions / direct calls | 3 / 3 (includes fixture entry) |
| JIT subprograms / bytes | 3 / 500 |
| Verifier instructions / unchanged budget | 182 / 1,000,000 |
| Paired KVM cases / differences | 1,024 / 0 |
| Guest CPUs / exit status | 4 / 0, both BPF and native guests |
| Host contract diagnostics | 24 pass |
| External source implementations | 0 |

The C++ write analysis now handles naturally aligned 32/64-bit scalar
atomic writes, preserving the actual IR operation, memory order and result.
It selects anonymous records from the exact prototype's BTF typedef,
including `file_ref_t.refcnt.counter`. Narrow/unaligned atomics and directly
pointer-derived atomic values remain unsupported. These source footprints
grant no write permission or reference ownership.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-reference-closures-20261007/final/`, `results/u-reference-closures-20261007/host-contracts.log`, `results/u-reference-closures-20261007/final`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#counter-closures).
