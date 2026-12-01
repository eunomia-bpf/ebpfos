# r-unified-array-20261005.tar.gz

Recorded 2026-10-10 from `results/r-unified-array-20261005.tar.gz`. Run date 2026-10-05 (name); workstream R; stored allocation 17,104,896 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/2026-10-10-p-planner-rounds.md](../../../docs/history/2026-10-10-p-planner-rounds.md):

> R published a newer completed round during this paired measurement:
> **791 compiled / 21 admitted / 18 clean running over 1,062 roots**
> (`9b5306aa`, `runtime/NATIVE-COHORT.md`,
> `results/r-unified-array-20261005.tar.gz`). Its source/native metadata,
> authority and recipe differ. This patch is not measured on that newer pin;
> it becomes the next baseline rather than an attributed gain here.

Recorded command/input/tool observations:

- `r-unified-array-20261005/10875-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-array-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/r-array-route/unified/functions/10875/entry.bc -o /workspaces/repository/.build/r-array-route/unified/functions/10875/entry-0.bc
- `r-unified-array-20261005/11178-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-array-route/unified/functions/11178/11.bc -o /workspaces/repository/.build/r-array-route/unified/objects/11178.o
- `r-unified-array-20261005/11467-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-array-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/r-array-route/unified/functions/11467/entry.bc -o /workspaces/repository/.build/r-array-route/unified/functions/11467/entry-0.bc

Observed results (source statements, including failed attempts):

- `r-unified-array-20261005/10534-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `r-unified-array-20261005/10591-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `r-unified-array-20261005/10660-codegen.log`: error: kernel-src/kernel/events/core.c:14775:16: in function inherit_event void (ptr, ptr, ptr, ptr, ptr): 0x5b35dc43b9d0: i64 = GlobalAddress<ptr @perf_event_alloc> 0, kernel-src/kernel/events/core.c:14775:16 too many arguments
- `r-unified-array-20261005/whole-0.log`: indirect_candidates	input_pass_values	3619	74	type
- `r-unified-array-20261005.tar.gz:artifact-counts`: regular_files=35338
- `r-unified-array-20261005.tar.gz:artifact-counts`: member_bytes=46511432

The extract contains 114,732 observation/field/table rows from 1885 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 35,338 regular files and read 18,609 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-unified-array-20261005.tar.gz.001.csv](r-unified-array-20261005.tar.gz.001.csv), [r-unified-array-20261005.tar.gz.002.csv](r-unified-array-20261005.tar.gz.002.csv), [r-unified-array-20261005.tar.gz.003.csv](r-unified-array-20261005.tar.gz.003.csv), [r-unified-array-20261005.tar.gz.004.csv](r-unified-array-20261005.tar.gz.004.csv), [r-unified-array-20261005.tar.gz.005.csv](r-unified-array-20261005.tar.gz.005.csv), [r-unified-array-20261005.tar.gz.006.csv](r-unified-array-20261005.tar.gz.006.csv), [r-unified-array-20261005.tar.gz.007.csv](r-unified-array-20261005.tar.gz.007.csv), [r-unified-array-20261005.tar.gz.008.csv](r-unified-array-20261005.tar.gz.008.csv), [r-unified-array-20261005.tar.gz.009.csv](r-unified-array-20261005.tar.gz.009.csv), [r-unified-array-20261005.tar.gz.010.csv](r-unified-array-20261005.tar.gz.010.csv), [r-unified-array-20261005.tar.gz.011.csv](r-unified-array-20261005.tar.gz.011.csv), [r-unified-array-20261005.tar.gz.012.csv](r-unified-array-20261005.tar.gz.012.csv), [r-unified-array-20261005.tar.gz.013.csv](r-unified-array-20261005.tar.gz.013.csv), [r-unified-array-20261005.tar.gz.014.csv](r-unified-array-20261005.tar.gz.014.csv), [r-unified-array-20261005.tar.gz.015.csv](r-unified-array-20261005.tar.gz.015.csv).
