# m2-array-pin-round-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-array-pin-round-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 22,188,032 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> Reporter labels an instruction at log end without inventing its rejection
> cause;53 tests pass. Old completed751-object replay changes145 labels and
> preserves all stages, admissions, calls and clean running. Reporting delta0/0/0.
> Latest composed movement versus old994 cohort:+10 compiled /-1 admitted /
> 0 clean running, with cohort/compiler/native image changed together.
> Raw results/m2-array-pin-round-20261005.tar.gz contains native image identities,
> commands, frozen inputs, stock/composed wire logs and independent reports.
> No large IR/image in results. Removed Python paths0/82; none restored or used.

Recorded command/input/tool observations:

- `m2-array-pin-round-20261005/replay-commands.txt`: sh experiments/m2-busybox-set/reload-pinned.sh /workspaces/canonical/20261005-dd9ff-i-arrays/image.bzImage results/m2-array-pin-round-20261005/producer-latest/build.tsv .build/m2-canonical-de109/current-objects /workspaces/canonical/20261005-dd9ff-i-arrays/libbpf-current-cc0b.a .build/m2-canonical-de109/load-current results/m2-array-pin-round-20261005/latest/load
- `m2-array-pin-round-20261005/replay-commands.txt`: python3 experiments/m2-busybox-set/record-unified-round.py --build results/m2-array-pin-round-20261005/producer-latest/build.tsv --stock-loads results/m2-array-pin-round-20261005/producer-latest/stock-loads.tsv --stock-log results/m2-array-pin-round-20261005/producer-latest/guest-wire.log --guest-log results/m2-array-pin-round-20261005/producer-latest/composed/guest.log --canonical-manifest results/m2-array-pin-round-20261005/producer-latest/canonical.json --cut-functions results/m2-array-pin-round-20261005/producer-latest/cut-functions.tsv --
- `m2-array-pin-round-20261005/replay-commands.txt`: python3 experiments/m2-busybox-set/record-unified-round.py --build results/m2-array-pin-round-20261005/producer-latest/build.tsv --checkpoint --stock-log results/m2-array-pin-round-20261005/latest/load/guest-wire.log --cut-functions results/m2-array-pin-round-20261005/producer-latest/cut-functions.tsv --cut-bindings results/m2-array-pin-round-20261005/producer-latest/cut-bindings.tsv --revision eb54398001665773fc184d7db5cc36780cd11a65 --canonical-manifest results/m2-array-pin-round-20261005/producer-latest/canonical.json --out results/m2-array

Observed results (source statements, including failed attempts):

- `m2-array-pin-round-20261005/projection/report/end-to-end.tsv`: counts.first_failure_stage.load=726
- `m2-array-pin-round-20261005/projection/report/end-to-end.tsv`: counts.first_failure_stage.codegen=157
- `m2-array-pin-round-20261005/initial-audit/python/restored.tsv`: rows=0
- `m2-array-pin-round-20261005/projection/report/end-to-end.tsv`: rows=1062
- `m2-array-pin-round-20261005/latest-report-1.log`: | lower | opt: /workspaces/repository/.build/r-dd9-route/unified/units/units/11177.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-dd9-route/unified/units/units/11185.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-dd9-route/unified/units/units/3563.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 3 |
- `m2-array-pin-round-20261005/latest-report-1.log`: Import hubs count distinct failed roots; targets can overlap and lie in transitive closures; full table `results/m2-array-pin-round-20261005/latest-projection/report/import-hubs.tsv`.
- `m2-array-pin-round-20261005/latest-report-1.log`: Full classes and per-function outcomes: `results/m2-array-pin-round-20261005/latest-projection/report/summary.json`, `results/m2-array-pin-round-20261005/latest-projection/report/end-to-end.tsv`.

The extract contains 147,358 observation/field/table rows from 117 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 164 regular files and read 157 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-array-pin-round-20261005.tar.gz.001.csv](m2-array-pin-round-20261005.tar.gz.001.csv), [m2-array-pin-round-20261005.tar.gz.002.csv](m2-array-pin-round-20261005.tar.gz.002.csv), [m2-array-pin-round-20261005.tar.gz.003.csv](m2-array-pin-round-20261005.tar.gz.003.csv), [m2-array-pin-round-20261005.tar.gz.004.csv](m2-array-pin-round-20261005.tar.gz.004.csv), [m2-array-pin-round-20261005.tar.gz.005.csv](m2-array-pin-round-20261005.tar.gz.005.csv), [m2-array-pin-round-20261005.tar.gz.006.csv](m2-array-pin-round-20261005.tar.gz.006.csv), [m2-array-pin-round-20261005.tar.gz.007.csv](m2-array-pin-round-20261005.tar.gz.007.csv), [m2-array-pin-round-20261005.tar.gz.008.csv](m2-array-pin-round-20261005.tar.gz.008.csv), [m2-array-pin-round-20261005.tar.gz.009.csv](m2-array-pin-round-20261005.tar.gz.009.csv), [m2-array-pin-round-20261005.tar.gz.010.csv](m2-array-pin-round-20261005.tar.gz.010.csv), [m2-array-pin-round-20261005.tar.gz.011.csv](m2-array-pin-round-20261005.tar.gz.011.csv), [m2-array-pin-round-20261005.tar.gz.012.csv](m2-array-pin-round-20261005.tar.gz.012.csv), [m2-array-pin-round-20261005.tar.gz.013.csv](m2-array-pin-round-20261005.tar.gz.013.csv), [m2-array-pin-round-20261005.tar.gz.014.csv](m2-array-pin-round-20261005.tar.gz.014.csv), [m2-array-pin-round-20261005.tar.gz.015.csv](m2-array-pin-round-20261005.tar.gz.015.csv), [m2-array-pin-round-20261005.tar.gz.016.csv](m2-array-pin-round-20261005.tar.gz.016.csv), [m2-array-pin-round-20261005.tar.gz.017.csv](m2-array-pin-round-20261005.tar.gz.017.csv).
