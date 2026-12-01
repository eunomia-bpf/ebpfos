# m2-unified-validated-slot-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-unified-validated-slot-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 2,174,976 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The integrated R slot-form and repaired P native diagnostic comparisons at
> `fc320532` find **0/82** removed paths present. Raw snapshots:
> `results/m2-unified-validated-slot-20261005/{python-start,r-slot/report/python,p-native-fixed/report/python}/`.
> Neither comparison restores, copies or invokes a deleted generator. The
> new slot/import-authority recipe prepares complete committed C++ files and
> launches their compilers; Python writes only orchestration recipes and logs.
> No source/IR regular-expression production was found in that preparation.
> The matching native bridge and canonical KVM BusyBox run remain pending.

Recorded command/input/tool observations:

- `m2-unified-validated-slot-20261005/current-slot/3570-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/m2-unified/work/functions/3570/entry.bc -o /workspaces/repository/.build/m2-unified/work/functions/3570/entry-0.bc
- `m2-unified-validated-slot-20261005/current-slot/11626-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/m2-unified/work/functions/11626/entry.bc -o /workspaces/repository/.build/m2-unified/work/functions/11626/entry-0.bc
- `m2-unified-validated-slot-20261005/current-slot/14958-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/m2-unified/compiler/route_slot.so -passes=ebpfos-route-slot-program,verify /workspaces/repository/.build/m2-unified/work/functions/14958/entry.bc -o /workspaces/repository/.build/m2-unified/work/functions/14958/entry-0.bc

Observed results (source statements, including failed attempts):

- `m2-unified-validated-slot-20261005/r-slot/outcomes.tsv`: counts.first_failure_stage.entry=938
- `m2-unified-validated-slot-20261005/r-slot/outcomes.tsv`: counts.first_failure_stage.=60
- `m2-unified-validated-slot-20261005/comparison.log`: All full-table assertions passed.
- `m2-unified-validated-slot-20261005/r-slot/RECIPE.md`: `ebpfos-route-validate-slot,verify`. All 60 emitted objects passed this final
- `m2-unified-validated-slot-20261005/r-slot/RECIPE.md`: label is not a compiler gain or an execution result.
- `m2-unified-validated-slot-20261005/p-native-fixed/build.tsv`: counts.reason.error: kernel-src/mm/mmap.c:1230:8: in function vm_brk_flags void (i64, i64, i1, ptr): 0x5e1d2fc9ab10: i64 = GlobalAddress<ptr @do_vmi_munmap> 0, kernel-src/mm/mmap.c:1230:8 too many arguments=1
- `m2-unified-validated-slot-20261005/p-native-fixed/build.tsv`: counts.reason.error: <unknown>:0:0: in function ebpfos_function_entry ptr (ptr, ptr, ptr, i64, i64, ptr): stack arguments are not supported=1
- `m2-unified-validated-slot-20261005/python-start/restored.tsv`: rows=0

The extract contains 27,308 observation/field/table rows from 224 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,327 regular files and read 783 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-unified-validated-slot-20261005.tar.gz.001.csv](m2-unified-validated-slot-20261005.tar.gz.001.csv), [m2-unified-validated-slot-20261005.tar.gz.002.csv](m2-unified-validated-slot-20261005.tar.gz.002.csv), [m2-unified-validated-slot-20261005.tar.gz.003.csv](m2-unified-validated-slot-20261005.tar.gz.003.csv), [m2-unified-validated-slot-20261005.tar.gz.004.csv](m2-unified-validated-slot-20261005.tar.gz.004.csv).
