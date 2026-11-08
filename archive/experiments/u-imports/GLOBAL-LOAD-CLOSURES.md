# Private load-accounting closure — 2026-10-07

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../../../experiments/wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

| Original canonical source body | Compiled | Stock admitted | Running | New credit |
| --- | ---: | ---: | ---: | ---: |
| `do_timer` | 1 | 1 | 1 | 1 |
| `calc_global_load` | 1 | 1 | 1 | 1 |

The original canonical Linux `2d3e88d9f` / LLVM18.1.3 closure keeps its
direct `do_timer` → `calc_global_load` edge. Actual loaded BTF records both
source bodies and the compiled fixture driver. No unresolved call, inline
assembly or undefined object symbol remains. `calc_global_load` appears in
the historical BusyBox trace (five events); `do_timer` is a configured image
function outside that trace. This adds two configured-source proofs and one
historically executed-source proof, not an all-eBPF BusyBox execution.

The C++ write analysis now describes writes to a defined source global using
its unique matching-image BTF `VAR`. Its LLVM storage must structurally match
the complete BTF layout. Every write must cover complete scalar leaves at a
statically established offset. Original addresses, widths, volatility,
atomics and ordering remain unchanged. The new metadata carries the actual
global's identity separately from argument fields; it grants no permission.
Missing or ambiguous BTF, external/thread-local/externally initialized
storage, incompatible layouts, dynamic extents and partial scalar writes
remain refused. Pointer publication and union writes remain unsupported.

This source closure writes five eight-byte leaves: `avenrun[0..2]`, volatile
`calc_load_update`, and `jiffies_64`. The C++ component linker retains the
actual initializers of those objects and `calc_load_tasks`. No source
definition or load-average algorithm is reconstructed by the fixture.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: [results/u-global-write-closures-20261007.tar.gz (record)](../../history/data/u-global-write-closures-20261007.tar.gz.md), `results/u-global-write-closures-20261007`.

[Full technical record and rounds](../../history/2026-10-10-u-imports-rounds.md#global-load-closures).
