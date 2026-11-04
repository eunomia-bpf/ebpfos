# Minimal BusyBox: partition diagnostic

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

Pin `20261006-2d3e88d9f`; 20,965 original LLVM bodies. **Analysis grouping, not a verified component package.** No native binding or code generation.

The C++ structure pass recovers each function’s original debug compilation unit, the callback tables and their declared members, stores/atomic stores/assembly outputs and IR instruction size. Each configured source compilation unit seeds a group. Only objects present in the matching LTO configuration participate. The C++ partitioner merges two groups when their measured mutual edge exceeds half of **both** groups’ incident calls, including internal calls. This is a locality heuristic. It does not merge merely to eliminate field-sharing counts, which are function/type obligations.

This is a source-object and measured-call partition baseline. Ops-table membership is recorded across groups, including generic/shared helpers. Exact Kbuild object-to-Kconfig expression attribution and syscall/export annotations remain open. The BTF field census below adds known co-write edges; the current grouping heuristic still uses calls alone. Configured-unit presence establishes feature selection, not which Kconfig declaration owns every body. These omissions prevent calling this the final functional-unit partition.

| Mode | Groups | Traced mapped calls | Cross-group calls | Cross-group share | Multi-group IR write paths | Multi-group known global objects |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| source objects | 972 | 107377 | 67903 | 63.24% | 2243 | 270 |
| mutual-hot-edge refinement | 972 | 107377 | 67903 | 63.24% | 2243 | 270 |

Unmapped trace calls: 7; parse failures: 0. Merges: 0. This is the share of ftrace-visible calls on the recorded BusyBox workload, not all calls: inlined bodies, notrace code and unrecorded callers are outside it. It is not an end-state performance result.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded evidence: [local-layout run analysis and CSV](../../archive/history/data/m2-local-layouts-20261007.tar.gz.md), [results/m2-code-copy-census-20261007.tar.gz](../../results/m2-code-copy-census-20261007.tar.gz), [results/m2-switching-design-20261006.tar.gz](../../results/m2-switching-design-20261006.tar.gz).

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#partition).
