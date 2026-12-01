# m2-r-array-control-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-r-array-control-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 3,088,384 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> freeze-unified-round.py handles the observed race in which R retired its live
> result directory during M2's copy. It reads completed report archives and
> copies only final binary objects,streaming each object archive once. No deleted
> generator or source/IR parser. Actual791-object KVM reload validates this path.
> Raw results/m2-r-array-control-20261005.tar.gz and
> results/m2-i-array-control-20261005.tar.gz retain the independent reports,
> original stock/composed logs,commands and paired outcomes. Completed temporary
> guests/objects removed;old M2 Kbuild/source retired(~2.4GB),R encoder libraries
> retained. Current990 unified native build succeeded and component compilation
> continues under .build/m2-unified-636e;actual compiler freeze isd3d7c33a.

Recorded command/input/tool observations:

- `m2-r-array-control-20261005/commands.txt`: python3 experiments/m2-busybox-set/freeze-unified-round.py --producer results/r-unified-array-20261005 --out results/m2-r-array-control-20261005/producer --objects .build/m2-unified-636e/r-control/objects
- `m2-r-array-control-20261005/commands.txt`: sh experiments/m2-busybox-set/reload-pinned.sh /workspaces/canonical/20261005-636e0e8a3/image.bzImage results/m2-r-array-control-20261005/producer/build.tsv .build/m2-unified-636e/r-control/objects /workspaces/canonical/20261005-636e0e8a3/libbpf-current-cc0b.a .build/m2-unified-636e/r-control/guest results/m2-r-array-control-20261005/current/load
- `m2-r-array-control-20261005/producer/composed/guest-wire.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Mon Oct  5 18:56:21 UTC 2026

Observed results (source statements, including failed attempts):

- `m2-r-array-control-20261005/before-I/end-to-end.tsv`: counts.first_failure_stage.load=770
- `m2-r-array-control-20261005/before-I/end-to-end.tsv`: counts.first_failure_stage.codegen=180
- `m2-r-array-control-20261005/before-I/end-to-end.tsv`: rows=1062
- `m2-r-array-control-20261005/projection-report.log`: Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-r-array-control-20261005/projection/report/import-hubs.tsv`.
- `m2-r-array-control-20261005/projection-report.log`: Full classes and per-function outcomes: `results/m2-r-array-control-20261005/projection/report/summary.json`, `results/m2-r-array-control-20261005/projection/report/end-to-end.tsv`.
- `m2-r-array-control-20261005/verification.json`: admitted=21

The extract contains 32,254 observation/field/table rows from 39 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 64 regular files and read 59 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-r-array-control-20261005.tar.gz.001.csv](m2-r-array-control-20261005.tar.gz.001.csv), [m2-r-array-control-20261005.tar.gz.002.csv](m2-r-array-control-20261005.tar.gz.002.csv), [m2-r-array-control-20261005.tar.gz.003.csv](m2-r-array-control-20261005.tar.gz.003.csv), [m2-r-array-control-20261005.tar.gz.004.csv](m2-r-array-control-20261005.tar.gz.004.csv).
