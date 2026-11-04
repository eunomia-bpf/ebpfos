# Required pointer inputs on the matching BusyBox set

This is a retained report snapshot. Current whole-image admission is tracked by [WK](../wk-whole-kernel/STATUS.md); earlier pilot, fixture or native-route results do not establish end-state closure coverage.

## Recorded result

The matching 993-function set has **222 BPF compiled and 68 stock-verifier
admitted functions**. The same-IR comparison is **222/65 → 222/68:
+0 compiled / +3 admitted**, with identical compiled IDs and no lost
admissions. The new passes are `vma_interval_tree_augment_rotate`,
`__anon_vma_interval_tree_augment_rotate`, and
`free_vmap_area_rb_augment_cb_rotate`. These are synthetic-entry load
admissions, not compiled BusyBox substitution; `D_L` is unchanged.

| Paired arm | Compiled / 993 | Stock admitted / 993 |
| --- | ---: | ---: |
| Existing root selection | 222 | 65 |
| Required graph arguments | 222 | 68 |
| This mode | 0 | +3 |

Invalid memory access was the largest independently movable verifier class
in the preceding S set (48 first failures; 64 missing external BTF imports
are separate import work). In `all-bounded` mode, a scalar output can already
qualify for a checked map while a required pointer input fails the scalar
walk. The old fallback only runs when nothing else qualifies. Consequently,
the input remains null despite having a finite source-derived pointer graph.

Whole-kernel `--entry-graph-arguments` now enables the existing LLVM rule
through `P_ROOT_GRAPH_ARGUMENTS=1`, and implies pointer-field and graph
construction. It preserves all existing direct and fallback selections,
then binds additional required arguments with constructible graphs. A
required dereference lies on every returning path through the entry, or
through one direct callee on such a path. Nullable inputs remain outside
this additional rule. There are no function-name cases.

## Open problems and evidence

The recorded scope restrictions, failed attempts and unresolved dependencies remain in the full record. Admission changes require WK; execution claims retain their original KVM scope.

Recorded raw evidence: `results/u-busybox-cmpxchg8-20261003/trace/executed-functions.tsv`, `results/s-busybox-complete-roots-20261003/`, `results/s-busybox-graph-copy-20261003/`, `results/s-busybox-graph-arguments-20261003/`.

[Full technical record and rounds](../../archive/history/2026-10-10-m2-busybox-set-rounds.md#required-graph-arguments).
