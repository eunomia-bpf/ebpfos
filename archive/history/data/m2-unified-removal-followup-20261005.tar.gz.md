# m2-unified-removal-followup-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-unified-removal-followup-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 57,344 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> After the maintainer removed the restored files again, the snapshot at
> `ef1885b8` finds **0/82** cleanup paths present. Raw:
> `results/m2-unified-removal-followup-20261005/python/`. M2 comparisons consume
> recorded result tables; no deleted generator is restored, copied or called.
> The new `runtime/prepare_unified.py` draft copies complete committed C++ files,
> invokes their compiler builds and writes a JSON orchestration recipe. It does
> not interpret or rewrite source/IR and is not a restored code generator.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-unified-removal-followup-20261005/r-preserved/outcomes.tsv`: counts.first_failure_stage.=778
- `m2-unified-removal-followup-20261005/r-preserved/outcomes.tsv`: counts.first_failure_stage.codegen=209
- `m2-unified-removal-followup-20261005/r-preserved/RECIPE.md`: Comparisons read the recorded 1,031-row result tables only.
- `m2-unified-removal-followup-20261005/r-preserved/outcomes.tsv`: rows=1031
- `m2-unified-removal-followup-20261005/r-preserved/build.tsv`: counts.reason.error: kernel-src/mm/mmap.c:1230:8: in function vm_brk_flags void (i64, i64, i1, ptr): 0x59db62495a40: i64 = GlobalAddress<ptr @do_vmi_munmap> 0, kernel-src/mm/mmap.c:1230:8 too many arguments=1
- `m2-unified-removal-followup-20261005/r-preserved/build.tsv`: counts.reason.error: <unknown>:0:0: in function ebpfos_function_entry ptr (ptr, ptr, ptr, i64, i64, ptr): stack arguments are not supported=1
- `m2-unified-removal-followup-20261005/python/restored.tsv`: rows=0

The extract contains 4,266 observation/field/table rows from 12 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 17 regular files and read 17 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-unified-removal-followup-20261005.tar.gz.001.csv](m2-unified-removal-followup-20261005.tar.gz.001.csv).
