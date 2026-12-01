# m2-root-layout-20261003.tar.gz

Recorded 2026-10-10 from `results/m2-root-layout-20261003.tar.gz`. Run date 2026-10-03 (name); workstream M2; stored allocation 58,023,936 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-m2-busybox-set-rounds.md](../../../docs/history/2026-10-10-m2-busybox-set-rounds.md):

> The latest M2 selected set, `results/m2-root-layout-20261003/merged/`, was
> **254 compiled / 97 admitted** on the same image and linked IR. Both fd
> functions were compiled and rejected there. Adding only newly admitted
> candidate rows to that selected set yields **254 compiled / 99 admitted
> (+0/+2)**. The complete selected table, reused object links, prior table and
> counts are in `results/s-busybox-constant-gep-20261003/selected/`. This combines
> individually verified objects from multiple generic compiler configurations;
> the combined 254-object set has not been batch reloaded or run composed.
> The paired 235-object pipeline is an isolated control for the rule, not a
> replacement for M2's broader pipeline. Relative to S's prior 237/88 pair,
> both arms share three codegen losses (`___task_rq_lock`, `_raw_read_lock`,
> `get_fs_type`) and one gain (`uprobe_munmap`), outside the paired effect. All 88 earlier admissions remain in this final pair.

Recorded command/input/tool observations:

- `m2-root-layout-20261003/retry/guests/0/guest.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct  3 09:31:17 UTC 2026
- `m2-root-layout-20261003/retry/work/3551/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-root-layout-20261003/retry/work/3551/optimized.bc -o /workspaces/repository/results/m2-root-layout-20261003/retry/objects/3551.o
- `m2-root-layout-20261003/retry/work/6345/codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/results/m2-root-layout-20261003/retry/work/6345/optimized.bc -o /workspaces/repository/results/m2-root-layout-20261003/retry/objects/6345.o

Observed results (source statements, including failed attempts):

- `m2-root-layout-20261003/merged/coverage.tsv`: counts.first_failure.unmapped_x86_operation=714
- `m2-root-layout-20261003/merged/coverage.tsv`: counts.first_failure.unresolved_external_btf=74
- `m2-root-layout-20261003/merged/coverage.tsv`: rows=993
- `m2-root-layout-20261003.tar.gz:artifact-counts`: member_bytes=167166330
- `m2-root-layout-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_247_type_1=392
- `m2-root-layout-20261003.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=9

The extract contains 35,304 observation/field/table rows from 13 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 1,594 regular files and read 1,168 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [m2-root-layout-20261003.tar.gz.001.csv](m2-root-layout-20261003.tar.gz.001.csv), [m2-root-layout-20261003.tar.gz.002.csv](m2-root-layout-20261003.tar.gz.002.csv), [m2-root-layout-20261003.tar.gz.003.csv](m2-root-layout-20261003.tar.gz.003.csv), [m2-root-layout-20261003.tar.gz.004.csv](m2-root-layout-20261003.tar.gz.004.csv).
