# m2-unified-round-next-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-unified-round-next-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 94,208 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The next initial snapshot at `ac0362f6` again found 0/82 paths present, but
> both completed compiler-arm reports captured another **82/82** restoration
> at `6310802d`. Raw snapshots:
> `results/m2-unified-round-next-20261005/{python,r-fentry/report/python,i-entry-preserved/report/python}/`.
> This changing filesystem state is retained as snapshots; no currently active
> product invocation is inferred. The unified driver continues to invoke C++
> passes and the native compiler through standard-library orchestration.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-unified-round-next-20261005/i-entry-preserved/outcomes.tsv`: counts.first_failure_stage.codegen=988
- `m2-unified-round-next-20261005/i-entry-preserved/outcomes.tsv`: counts.first_failure_stage.entry=42
- `m2-unified-round-next-20261005/i-entry-preserved/config.json`: steps[0].passes=u-section-conventions,u-machine-imports,p-x86-lower,p-x86-aggregate-imports,verify
- `m2-unified-round-next-20261005/i-entry-preserved/config.json`: steps[1].passes=ebpfos-indirect-dispatch,verify
- `m2-unified-round-next-20261005/i-entry-preserved/config.json`: steps[2].passes=ebpfos-pack-defined-return,ebpfos-pack-defined-abi,ebpfos-lower-wide-mul-compare,ebpfos-lower-wide-mul-shift,ebpfos-lower-const-tables,internalize,globaldce,ebpfos-route-validate-entry,verify
- `m2-unified-round-next-20261005/r-fentry/build.tsv`: counts.reason.error: kernel-src/mm/mmap.c:1230:8: in function vm_brk_flags void (i64, i64, i1, ptr): 0x5ad221bf1a90: i64 = GlobalAddress<ptr @do_vmi_munmap> 0, kernel-src/mm/mmap.c:1230:8 too many arguments=1
- `m2-unified-round-next-20261005/r-fentry/build.tsv`: counts.reason.error: kernel-src/mm/util.c:581:9: in function vm_mmap_pgoff void (ptr): 0x5fa7206dab90: i64 = GlobalAddress<ptr @do_mmap> 0, kernel-src/mm/util.c:581:9 too many arguments=1
- `m2-unified-round-next-20261005/python/restored.tsv`: rows=0

The extract contains 4,418 observation/field/table rows from 20 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 26 regular files and read 26 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-unified-round-next-20261005.tar.gz.001.csv](m2-unified-round-next-20261005.tar.gz.001.csv).
