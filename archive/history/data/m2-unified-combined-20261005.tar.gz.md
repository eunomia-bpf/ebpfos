# m2-unified-combined-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-unified-combined-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 20,480 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The next initial snapshot at `f1c39c38` finds 0/82 paths present; the
> combined partial report at `20556063` then captures 82/82 again. Raw
> `results/m2-unified-combined-20261005/{python-start,combined-partial/report/python}/`.
> The frozen producer orchestration invokes C++ plugins and compiler tools;
> its writes remain selections, tables, metadata and logs. The later draft
> `entry_abi` addition invokes a C++ validator and does not produce code in
> Python. No restored generator invocation is established by either snapshot.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-unified-combined-20261005/combined-partial/report/end-to-end.tsv`: counts.first_failure_stage.=995
- `m2-unified-combined-20261005/combined-partial/report/end-to-end.tsv`: counts.first_failure_stage.codegen=27
- `m2-unified-combined-20261005/combined-partial/config.json`: steps[0].passes=ebpfos-indirect-dispatch,verify
- `m2-unified-combined-20261005/combined-partial/config.json`: steps[1].passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,ebpfos-lower-wide-mul-compare,ebpfos-lower-wide-mul-shift,ebpfos-lower-const-tables,internalize,globaldce,ebpfos-route-validate-entry,verify
- `m2-unified-combined-20261005/combined-partial/config.json`: whole_steps[0].passes=ebpfos-indirect-candidates,verify
- `m2-unified-combined-20261005/combined-partial/build.tsv`: outcomes[99].reason=
- `m2-unified-combined-20261005/combined-partial/build.tsv`: outcomes[100].reason=
- `m2-unified-combined-20261005/python-start/restored.tsv`: rows=0

The extract contains 2,074 observation/field/table rows from 9 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 14 regular files and read 13 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-unified-combined-20261005.tar.gz.001.csv](m2-unified-combined-20261005.tar.gz.001.csv).
