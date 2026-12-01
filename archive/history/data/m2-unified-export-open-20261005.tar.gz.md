# m2-unified-export-open-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-unified-export-open-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 26,263,552 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The typed-export host-open pair (`5ad7828e`) finds **0/82** deleted paths
> present; raw `results/m2-unified-export-open-20261005/{python-start,report/python}/`.
> M2 consumes the completed R/I compiler tables and repeats the retained C
> libbpf opener on I's exact emitted objects. Python joins diagnostic logs and
> TSV tables; the C audit source is copied whole from its committed version,
> then compiled normally. The reporter's new `open` stage and complete-audit
> delta supply no admission or execution credit. No source/IR regex producer,
> ELF rewriting or removed generator is restored, copied or invoked. The
> inspected runtime preparation change only adds a C++ pass invocation;
> product Python reappearance was not found in these updates.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-unified-export-open-20261005/before/opens.tsv`: counts.failure.typed_export_section=681
- `m2-unified-export-open-20261005/before/opens.tsv`: counts.failure.native_global_relocation=68
- `m2-unified-export-open-20261005/before/host-open-summary.json`: open_errors.-4005=749
- `m2-unified-export-open-20261005/before/host-open-summary.json`: open_errors.-2=35
- `m2-unified-export-open-20261005/before/opens.tsv`: rows=784
- `m2-unified-export-open-20261005/report/round.md`: | lower | opt: /workspaces/repository/.build/r-f696-route/unified/units/units/11112.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1); opt: /workspaces/repository/.build/r-f696-route/unified/units/units/11120.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3') (1) | 2 |
- `m2-unified-export-open-20261005/report/round.md`: Full classes and per-function outcomes: `results/m2-unified-export-open-20261005/report/summary.json`, `results/m2-unified-export-open-20261005/report/end-to-end.tsv`.
- `m2-unified-export-open-20261005/python-start/restored.tsv`: rows=0

The extract contains 40,182 observation/field/table rows from 44 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 55 regular files and read 55 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-unified-export-open-20261005.tar.gz.001.csv](m2-unified-export-open-20261005.tar.gz.001.csv), [m2-unified-export-open-20261005.tar.gz.002.csv](m2-unified-export-open-20261005.tar.gz.002.csv), [m2-unified-export-open-20261005.tar.gz.003.csv](m2-unified-export-open-20261005.tar.gz.003.csv), [m2-unified-export-open-20261005.tar.gz.004.csv](m2-unified-export-open-20261005.tar.gz.004.csv), [m2-unified-export-open-20261005.tar.gz.005.csv](m2-unified-export-open-20261005.tar.gz.005.csv).
