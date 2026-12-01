# u-provider-full-dd9-20261005.tar.gz

Recorded 2026-10-10 from `results/u-provider-full-dd9-20261005.tar.gz`. Run date 2026-10-05 (name); workstream U; stored allocation 16,384,000 bytes.

The existing committed analysis describes the experiment and its inputs:

From [archive/experiments/u-imports/PROVIDER-BOUND-DD9.md](../../archive/experiments/u-imports/PROVIDER-BOUND-DD9.md):

> Raw full round: `results/u-provider-full-dd9-20261005.tar.gz` (SHA-256
> `6f5b5348921b9c8aa5aec3aea8500ad678ec3b94f88c29bfaebd36d3a37c2dd6`).
> Focused runs: `results/u-provider-two-dd9-20261005.tar.gz`,
> `results/u-provider-current-20261005.tar.gz`, and the reverted offset trial
> `results/u-offset-current-20261005.tar.gz`. Baseline:
> `results/r-unified-dd9ff-20261005.tar.gz`. All expanded U results and the U
> build were removed after archiving. The newer 1,062-function dd9ff M2 set has
> not yet completed this provider-bound run; the 1,009-root comparison is exact
> for its own frozen selection and image.

Recorded command/input/tool observations:

- `u-provider-full-dd9-20261005/10875-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-dd9-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/u-provider-current/full/unified/functions/10875/entry.bc -o /workspaces/repository/.build/u-provider-current/full/unified/functions/10875/entry-0.bc
- `u-provider-full-dd9-20261005/11178-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/u-provider-current/full/unified/functions/11178/11.bc -o /workspaces/repository/.build/u-provider-current/full/unified/objects/11178.o
- `u-provider-full-dd9-20261005/11467-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-dd9-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/u-provider-current/full/unified/functions/11467/entry.bc -o /workspaces/repository/.build/u-provider-current/full/unified/functions/11467/entry-0.bc

Observed results (source statements, including failed attempts):

- `u-provider-full-dd9-20261005/10534-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `u-provider-full-dd9-20261005/10591-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `u-provider-full-dd9-20261005/10660-codegen.log`: error: kernel-src/kernel/events/core.c:14775:16: in function inherit_event void (ptr, ptr, ptr, ptr, ptr): 0x623e51cd5090: i64 = GlobalAddress<ptr @perf_event_alloc> 0, kernel-src/kernel/events/core.c:14775:16 too many arguments
- `u-provider-full-dd9-20261005/whole-0.log`: indirect_candidates	input_pass_values	3619	74	type
- `u-provider-full-dd9-20261005.tar.gz:artifact-counts`: regular_files=33621
- `u-provider-full-dd9-20261005.tar.gz:artifact-counts`: member_bytes=42424463

The extract contains 81,352 observation/field/table rows from 1779 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 33,621 regular files and read 17,701 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [u-provider-full-dd9-20261005.tar.gz.001.csv](u-provider-full-dd9-20261005.tar.gz.001.csv), [u-provider-full-dd9-20261005.tar.gz.002.csv](u-provider-full-dd9-20261005.tar.gz.002.csv), [u-provider-full-dd9-20261005.tar.gz.003.csv](u-provider-full-dd9-20261005.tar.gz.003.csv), [u-provider-full-dd9-20261005.tar.gz.004.csv](u-provider-full-dd9-20261005.tar.gz.004.csv), [u-provider-full-dd9-20261005.tar.gz.005.csv](u-provider-full-dd9-20261005.tar.gz.005.csv), [u-provider-full-dd9-20261005.tar.gz.006.csv](u-provider-full-dd9-20261005.tar.gz.006.csv), [u-provider-full-dd9-20261005.tar.gz.007.csv](u-provider-full-dd9-20261005.tar.gz.007.csv), [u-provider-full-dd9-20261005.tar.gz.008.csv](u-provider-full-dd9-20261005.tar.gz.008.csv), [u-provider-full-dd9-20261005.tar.gz.009.csv](u-provider-full-dd9-20261005.tar.gz.009.csv), [u-provider-full-dd9-20261005.tar.gz.010.csv](u-provider-full-dd9-20261005.tar.gz.010.csv), [u-provider-full-dd9-20261005.tar.gz.011.csv](u-provider-full-dd9-20261005.tar.gz.011.csv), [u-provider-full-dd9-20261005.tar.gz.012.csv](u-provider-full-dd9-20261005.tar.gz.012.csv).
