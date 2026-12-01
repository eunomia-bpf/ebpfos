# u-coalesced-writes-20261008.tar.gz

Recorded 2026-10-10 from `results/u-coalesced-writes-20261008.tar.gz`. Run date 2026-10-08 (name); workstream U; stored allocation 4,096 bytes.

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is u coalesced writes 20261008. The commands, tables and diagnostics below define the recoverable scope.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `u-coalesced-writes-20261008/summary.json`: failures_retained[0]=missing lifter table before codegen
- `u-coalesced-writes-20261008/summary.json`: failures_retained[1]=BTF source-name lookup stopped admitted BPF before execution
- `u-coalesced-writes-20261008/summary.json`: representative_baseline.admitted=false
- `u-coalesced-writes-20261008/summary.json`: representative_stock_admitted=true
- `u-coalesced-writes-20261008/summary.json`: total_observed_source_views=9
- `u-coalesced-writes-20261008/summary.json`: failures_retained[2]=excluded atomic store still fails LLVM BPF instruction selection

The extract contains 60 observation/field/table rows from 1 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 1 regular files and read 1 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [u-coalesced-writes-20261008.tar.gz.001.csv](u-coalesced-writes-20261008.tar.gz.001.csv).
