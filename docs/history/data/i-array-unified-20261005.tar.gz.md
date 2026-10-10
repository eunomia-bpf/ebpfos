# i-array-unified-20261005.tar.gz

Recorded 2026-10-10 from `results/i-array-unified-20261005.tar.gz`. Run date 2026-10-05 (name); lane I; stored allocation 205,557,760 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/frozen-tool-shared-library-drift.md](../../../docs/lessons/frozen-tool-shared-library-drift.md):

> The 2026-10-05 I Step 40 record identifies R's `.build/r-dd9-route/compiler/pahole` resolving `libdwarves` from `.build/m2-canonical-de109/pahole-build/`, whose source predates incomplete-array completion. It directs subsequent links to the current encoder build and preservation of its shared-library dependencies. The same report retains the completed 1,062-root round at 791 compiled, 19 admitted/bound and 16 clean running; the variable fix cleared three paired resolution barriers but added no admitted or clean-running function. Raw compiler/image inputs and logs: `results/i-array-unified-20261005.tar.gz` and `results/i-array-unified-sources-20261005.tar.gz`. Native-global metadata documentation records pahole v1.31 plus the project metadata patch, rather than calling it unmodified upstream output.

Recorded command/input/tool observations:

- `i-array-unified-20261005/10875-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/i-array-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/i-array-route/unified/functions/10875/entry.bc -o /workspaces/repository/.build/i-array-route/unified/functions/10875/entry-0.bc
- `i-array-unified-20261005/11178-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/i-array-route/unified/functions/11178/11.bc -o /workspaces/repository/.build/i-array-route/unified/objects/11178.o
- `i-array-unified-20261005/11467-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/i-array-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/i-array-route/unified/functions/11467/entry.bc -o /workspaces/repository/.build/i-array-route/unified/functions/11467/entry-0.bc

Observed results (source statements, including failed attempts):

- `i-array-unified-20261005/10534-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `i-array-unified-20261005/10591-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `i-array-unified-20261005/10660-codegen.log`: error: kernel-src/kernel/events/core.c:14775:16: in function inherit_event void (ptr, ptr, ptr, ptr, ptr): 0x603ca3746ee0: i64 = GlobalAddress<ptr @perf_event_alloc> 0, kernel-src/kernel/events/core.c:14775:16 too many arguments
- `i-array-unified-20261005/whole-0.log`: indirect_candidates	tty_ldisc_failto	2939	2	struct.tty_ldisc_ops:2
- `i-array-unified-20261005/whole-0.log`: indirect_candidates	input_pass_values	3618	74	type
- `i-array-unified-20261005/whole-0.log`: indirect_candidates	input_pass_values	3619	74	type

The extract contains 146,695 observation/field/table rows from 1903 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 36,185 regular files and read 18,649 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

Extraction limitations; raw is retained for further review:

- i-array-unified-20261005/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-array-unified-20261005/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-array-unified-20261005/runtime-inputs/koperation-data/btf-bindings.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-array-unified-20261005/runtime-inputs/koperation-data/opcode-manifest.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-array-unified-20261005/runtime-inputs/koperation-ids.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-array-unified-20261005/runtime-inputs/native-addresses.tsv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [i-array-unified-20261005.tar.gz.001.csv](i-array-unified-20261005.tar.gz.001.csv), [i-array-unified-20261005.tar.gz.002.csv](i-array-unified-20261005.tar.gz.002.csv), [i-array-unified-20261005.tar.gz.003.csv](i-array-unified-20261005.tar.gz.003.csv), [i-array-unified-20261005.tar.gz.004.csv](i-array-unified-20261005.tar.gz.004.csv), [i-array-unified-20261005.tar.gz.005.csv](i-array-unified-20261005.tar.gz.005.csv), [i-array-unified-20261005.tar.gz.006.csv](i-array-unified-20261005.tar.gz.006.csv), [i-array-unified-20261005.tar.gz.007.csv](i-array-unified-20261005.tar.gz.007.csv), [i-array-unified-20261005.tar.gz.008.csv](i-array-unified-20261005.tar.gz.008.csv), [i-array-unified-20261005.tar.gz.009.csv](i-array-unified-20261005.tar.gz.009.csv), [i-array-unified-20261005.tar.gz.010.csv](i-array-unified-20261005.tar.gz.010.csv), [i-array-unified-20261005.tar.gz.011.csv](i-array-unified-20261005.tar.gz.011.csv), [i-array-unified-20261005.tar.gz.012.csv](i-array-unified-20261005.tar.gz.012.csv), [i-array-unified-20261005.tar.gz.013.csv](i-array-unified-20261005.tar.gz.013.csv), [i-array-unified-20261005.tar.gz.014.csv](i-array-unified-20261005.tar.gz.014.csv), [i-array-unified-20261005.tar.gz.015.csv](i-array-unified-20261005.tar.gz.015.csv), [i-array-unified-20261005.tar.gz.016.csv](i-array-unified-20261005.tar.gz.016.csv), [i-array-unified-20261005.tar.gz.017.csv](i-array-unified-20261005.tar.gz.017.csv), [i-array-unified-20261005.tar.gz.018.csv](i-array-unified-20261005.tar.gz.018.csv), [i-array-unified-20261005.tar.gz.019.csv](i-array-unified-20261005.tar.gz.019.csv), [i-array-unified-20261005.tar.gz.020.csv](i-array-unified-20261005.tar.gz.020.csv), [i-array-unified-20261005.tar.gz.021.csv](i-array-unified-20261005.tar.gz.021.csv).
