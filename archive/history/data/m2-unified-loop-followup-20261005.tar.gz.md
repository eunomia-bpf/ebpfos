# m2-unified-loop-followup-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-unified-loop-followup-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 45,056 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The completed I combined round and its initial follow-up snapshot at
> `a7184ead` both find **0/82** restored paths. Raw:
> `results/m2-unified-loop-followup-20261005/{python-start,i-combined/report/python}/`.
> The measurement compares frozen canonical result tables only. No deleted
> generator is restored or invoked for this replication.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-unified-loop-followup-20261005/i-combined/outcomes.tsv`: counts.first_failure_stage.=778
- `m2-unified-loop-followup-20261005/i-combined/outcomes.tsv`: counts.first_failure_stage.codegen=209
- `m2-unified-loop-followup-20261005/i-combined/config.json`: steps[0].passes=ebpfos-indirect-dispatch,verify
- `m2-unified-loop-followup-20261005/i-combined/config.json`: steps[1].passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,ebpfos-lower-wide-mul-compare,ebpfos-lower-wide-mul-shift,ebpfos-lower-const-tables,internalize,globaldce,ebpfos-route-validate-entry,verify
- `m2-unified-loop-followup-20261005/i-combined/config.json`: whole_steps[0].passes=ebpfos-indirect-candidates,verify
- `m2-unified-loop-followup-20261005/i-combined/build.tsv`: counts.reason.error: kernel-src/mm/mmap.c:1230:8: in function vm_brk_flags void (i64, i64, i1, ptr): 0x58b2c4d7a640: i64 = GlobalAddress<ptr @do_vmi_munmap> 0, kernel-src/mm/mmap.c:1230:8 too many arguments=1
- `m2-unified-loop-followup-20261005/i-combined/build.tsv`: counts.reason.error: <unknown>:0:0: in function ebpfos_function_entry ptr (ptr, ptr, ptr, i64, i64, ptr): stack arguments are not supported=1
- `m2-unified-loop-followup-20261005/python-start/restored.tsv`: rows=0

The extract contains 562 observation/field/table rows from 11 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 14 regular files and read 14 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-unified-loop-followup-20261005.tar.gz.001.csv](m2-unified-loop-followup-20261005.tar.gz.001.csv).
