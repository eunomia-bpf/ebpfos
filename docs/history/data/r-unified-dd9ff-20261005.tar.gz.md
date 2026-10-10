# r-unified-dd9ff-20261005.tar.gz

Recorded 2026-10-10 from `results/r-unified-dd9ff-20261005.tar.gz`. Run date 2026-10-05 (name); lane R; stored allocation 17,604,608 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/NATIVE-COHORT.md](../../../docs/history/runtime-before-end-state/NATIVE-COHORT.md):

> Raw **`results/r-unified-dd9ff-20261005.tar.gz`** contains all build/stock/
> end-to-end tables, both raw and decoded guests, commands/image hashes, frozen
> source/effective recipes, native build logs, per-provider counters, compressed
> compiler diagnostics, preparation retries, comparison/cleanup records and
> host test results. Deleted-generator snapshot: **0/82 present**.

Recorded command/input/tool observations:

- `r-unified-dd9ff-20261005/10875-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-dd9-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/r-dd9-route/unified/functions/10875/entry.bc -o /workspaces/repository/.build/r-dd9-route/unified/functions/10875/entry-0.bc
- `r-unified-dd9ff-20261005/11178-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/r-dd9-route/unified/functions/11178/11.bc -o /workspaces/repository/.build/r-dd9-route/unified/objects/11178.o
- `r-unified-dd9ff-20261005/11467-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-dd9-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/r-dd9-route/unified/functions/11467/entry.bc -o /workspaces/repository/.build/r-dd9-route/unified/functions/11467/entry-0.bc

Observed results (source statements, including failed attempts):

- `r-unified-dd9ff-20261005/10534-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `r-unified-dd9ff-20261005/10591-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `r-unified-dd9ff-20261005/10660-codegen.log`: error: kernel-src/kernel/events/core.c:14775:16: in function inherit_event void (ptr, ptr, ptr, ptr, ptr): 0x5a1b87d81e30: i64 = GlobalAddress<ptr @perf_event_alloc> 0, kernel-src/kernel/events/core.c:14775:16 too many arguments
- `r-unified-dd9ff-20261005/whole-0.log`: indirect_candidates	tty_ldisc_failto	2939	2	struct.tty_ldisc_ops:2
- `r-unified-dd9ff-20261005/whole-0.log`: indirect_candidates	input_pass_values	3618	74	type
- `r-unified-dd9ff-20261005/whole-0.log`: indirect_candidates	input_pass_values	3619	74	type

The extract contains 89,108 observation/field/table rows from 1802 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 33,712 regular files and read 17,780 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- r-unified-dd9ff-20261005/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- r-unified-dd9ff-20261005/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [r-unified-dd9ff-20261005.tar.gz.001.csv](r-unified-dd9ff-20261005.tar.gz.001.csv), [r-unified-dd9ff-20261005.tar.gz.002.csv](r-unified-dd9ff-20261005.tar.gz.002.csv), [r-unified-dd9ff-20261005.tar.gz.003.csv](r-unified-dd9ff-20261005.tar.gz.003.csv), [r-unified-dd9ff-20261005.tar.gz.004.csv](r-unified-dd9ff-20261005.tar.gz.004.csv), [r-unified-dd9ff-20261005.tar.gz.005.csv](r-unified-dd9ff-20261005.tar.gz.005.csv), [r-unified-dd9ff-20261005.tar.gz.006.csv](r-unified-dd9ff-20261005.tar.gz.006.csv), [r-unified-dd9ff-20261005.tar.gz.007.csv](r-unified-dd9ff-20261005.tar.gz.007.csv), [r-unified-dd9ff-20261005.tar.gz.008.csv](r-unified-dd9ff-20261005.tar.gz.008.csv), [r-unified-dd9ff-20261005.tar.gz.009.csv](r-unified-dd9ff-20261005.tar.gz.009.csv), [r-unified-dd9ff-20261005.tar.gz.010.csv](r-unified-dd9ff-20261005.tar.gz.010.csv), [r-unified-dd9ff-20261005.tar.gz.011.csv](r-unified-dd9ff-20261005.tar.gz.011.csv), [r-unified-dd9ff-20261005.tar.gz.012.csv](r-unified-dd9ff-20261005.tar.gz.012.csv), [r-unified-dd9ff-20261005.tar.gz.013.csv](r-unified-dd9ff-20261005.tar.gz.013.csv).
