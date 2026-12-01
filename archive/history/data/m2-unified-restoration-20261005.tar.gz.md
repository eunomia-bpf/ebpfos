# m2-unified-restoration-20261005.tar.gz

Recorded 2026-10-10 from `results/m2-unified-restoration-20261005.tar.gz`. Run date 2026-10-05 (name); workstream M2; stored allocation 32,768 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The follow-up report at `ce362c67` finds 0/82 removed Python paths present;
> raw `results/m2-unified-restoration-20261005/python/`. The full unified
> compiler table now has 524 link failures, 464 codegen failures, 42 entry
> failures and one object pending guest load. No admission or execution count
> is inferred from that object.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `m2-unified-restoration-20261005/report/end-to-end.tsv`: counts.first_failure_stage.link=524
- `m2-unified-restoration-20261005/report/end-to-end.tsv`: counts.first_failure_stage.codegen=464
- `m2-unified-restoration-20261005/python/restored.tsv`: rows=0
- `m2-unified-restoration-20261005/report/end-to-end.tsv`: rows=1031
- `m2-unified-restoration-20261005/build.tsv`: counts.reason.LLVM ERROR: unimplemented opcode: 22=1
- `m2-unified-restoration-20261005/build.tsv`: counts.reason.error: kernel-src/mm/mmap.c:1230:8: in function vm_brk_flags void (i64, i64, i1, ptr): 0x56c1237a1e60: i64 = GlobalAddress<ptr @do_vmi_munmap> 0, kernel-src/mm/mmap.c:1230:8 too many arguments=1
- `m2-unified-restoration-20261005/build.tsv`: counts.reason.error: kernel-src/mm/util.c:581:9: in function vm_mmap_pgoff void (ptr): 0x559843f3ab10: i64 = GlobalAddress<ptr @do_mmap> 0, kernel-src/mm/util.c:581:9 too many arguments=1

The extract contains 376 observation/field/table rows from 5 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 6 regular files and read 6 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [m2-unified-restoration-20261005.tar.gz.001.csv](m2-unified-restoration-20261005.tar.gz.001.csv).
