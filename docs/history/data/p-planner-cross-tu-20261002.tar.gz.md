# p-planner-cross-tu-20261002.tar.gz

Reviewed 2026-10-10. Raw: `results/p-planner-cross-tu-20261002.tar.gz`. Storage, availability and freed allocation are in the [index](INDEX.md).

This host planner rerun reused the October 1 in-Kbuild IR/inventory and earlier E2 trace weights for eventfd, pipe, brd and dummy. It added unique cross-unit external entry definitions to weighted source/field cuts, then compared their ops-slot prototypes with the same-build vmlinux BTF. The [committed boundary analysis](../2026-10-10-p-planner-rounds.md#boundary-summary) explains its closure/cut construction and input paths. The combined closures still have external imports; no component or guest executed in this rerun.

The [supplemental CSV](p-planner-cross-tu-20261002.tar.gz.diagnostics.csv) names the raw prototype-comparison fields and preserves the negative comparison and boundary summaries. The [historical C writer](https://github.com/eunomia-bpf/ebpfos/blob/2d433ce80/tools/componentizer/plan/btf_entry_compare.c) prints status, ops member, function, expected/function prototype IDs and differing type-ID positions without a header. Every raw positive comparison agrees with its generated named table, including its duplicate-type-ID shape matches. The deliberately wrong llseek/splice pairing reports structural mismatch, with return, arity and argument differences retained. These are host type-comparison outcomes, not stock-verifier verdicts. Original positional and header-audit extracts remain below; the named cells resolve the current hold.

The eventfd/pipe comparisons report equal argument and result type IDs, while the dummy comparisons report recursively matching shapes despite different first-argument IDs. Neither kind of match supplies pointer provenance, effect/lifetime obligations or callable admission. Cut crossing reductions are counts of exact IR sites and calls in proposed boundaries, not measured runtime calls or a speedup. The historical native-import and service proposals are retired; today's compiled component design and current whole-image tables determine progress. This read reran no compiler, planner or guest and copied no IR, BTF, image or executable.

Reader inspection version: 9.

Table format revision: 2.

Key-data format revision: 2.

CSV extracts: [p-planner-cross-tu-20261002.tar.gz.001.csv](p-planner-cross-tu-20261002.tar.gz.001.csv), [p-planner-cross-tu-20261002.tar.gz.header-audit.csv](p-planner-cross-tu-20261002.tar.gz.header-audit.csv), [p-planner-cross-tu-20261002.tar.gz.diagnostics.csv](p-planner-cross-tu-20261002.tar.gz.diagnostics.csv).
