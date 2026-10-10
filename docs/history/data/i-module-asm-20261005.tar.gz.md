# i-module-asm-20261005.tar.gz

Recorded 2026-10-10 from `results/i-module-asm-20261005.tar.gz`. Run date 2026-10-05 (name); lane I; stored allocation 19,701,760 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> The canonical whole-IR diagnostic exposes `__static_call_return` (two bytes).
> This is a host extraction result, not stock admission or composed execution.
> A paired full 990-root build/load/substitute round follows using M2's exact
> matching native image and otherwise frozen compiler recipe. Raw diagnostics:
> `results/i-module-asm-20261005/`. The completed prior own round remains
> 791 compiled /19 admitted /19 bound /16 clean running on its 1,062-root
> cohort; this host-only step changes measured counts by zero.

Recorded command/input/tool observations:

- `i-module-asm-20261005/12282-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/i-module-asm/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/i-module-asm/unified/functions/12282/entry.bc -o /workspaces/repository/.build/i-module-asm/unified/functions/12282/entry-0.bc
- `i-module-asm-20261005/13349-codegen.log`: 0.	Program arguments: llc -mtriple=bpf -mcpu=v3 -filetype=obj /workspaces/repository/.build/i-module-asm/unified/functions/13349/11.bc -o /workspaces/repository/.build/i-module-asm/unified/objects/13349.o
- `i-module-asm-20261005/12281-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/i-module-asm/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/i-module-asm/unified/functions/12281/entry.bc -o /workspaces/repository/.build/i-module-asm/unified/functions/12281/entry-0.bc

Observed results (source statements, including failed attempts):

- `i-module-asm-20261005/12282-entry-0.log`: LLVM ERROR: publish_entry_nonstruct_pointer_result
- `i-module-asm-20261005/1378-5.log`: indirect_target	fpu__restore_sig	__do_trace_x86_fpu_xstate_check_failed	native_import
- `i-module-asm-20261005/12282-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/i-module-asm/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/i-module-asm/unified/functions/12282/entry.bc -o /workspaces/repository/.build/i-module-asm/unified/functions/12282/entry-0.bc
- `i-module-asm-20261005.tar.gz:artifact-counts`: regular_files=33142
- `i-module-asm-20261005.tar.gz:artifact-counts`: member_bytes=54232163
- `i-module-asm-20261005.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=17

The extract contains 203,323 observation/field/table rows from 1794 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 33,142 regular files and read 17,468 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- i-module-asm-20261005/base-candidate-sites.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-module-asm-20261005/candidate_host-candidate-sites.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-module-asm-20261005.tar.gz.001.csv](i-module-asm-20261005.tar.gz.001.csv), [i-module-asm-20261005.tar.gz.002.csv](i-module-asm-20261005.tar.gz.002.csv), [i-module-asm-20261005.tar.gz.003.csv](i-module-asm-20261005.tar.gz.003.csv), [i-module-asm-20261005.tar.gz.004.csv](i-module-asm-20261005.tar.gz.004.csv), [i-module-asm-20261005.tar.gz.005.csv](i-module-asm-20261005.tar.gz.005.csv), [i-module-asm-20261005.tar.gz.006.csv](i-module-asm-20261005.tar.gz.006.csv), [i-module-asm-20261005.tar.gz.007.csv](i-module-asm-20261005.tar.gz.007.csv), [i-module-asm-20261005.tar.gz.008.csv](i-module-asm-20261005.tar.gz.008.csv), [i-module-asm-20261005.tar.gz.009.csv](i-module-asm-20261005.tar.gz.009.csv), [i-module-asm-20261005.tar.gz.010.csv](i-module-asm-20261005.tar.gz.010.csv), [i-module-asm-20261005.tar.gz.011.csv](i-module-asm-20261005.tar.gz.011.csv), [i-module-asm-20261005.tar.gz.012.csv](i-module-asm-20261005.tar.gz.012.csv), [i-module-asm-20261005.tar.gz.013.csv](i-module-asm-20261005.tar.gz.013.csv), [i-module-asm-20261005.tar.gz.014.csv](i-module-asm-20261005.tar.gz.014.csv), [i-module-asm-20261005.tar.gz.015.csv](i-module-asm-20261005.tar.gz.015.csv), [i-module-asm-20261005.tar.gz.016.csv](i-module-asm-20261005.tar.gz.016.csv), [i-module-asm-20261005.tar.gz.017.csv](i-module-asm-20261005.tar.gz.017.csv), [i-module-asm-20261005.tar.gz.018.csv](i-module-asm-20261005.tar.gz.018.csv), [i-module-asm-20261005.tar.gz.019.csv](i-module-asm-20261005.tar.gz.019.csv), [i-module-asm-20261005.tar.gz.020.csv](i-module-asm-20261005.tar.gz.020.csv), [i-module-asm-20261005.tar.gz.021.csv](i-module-asm-20261005.tar.gz.021.csv), [i-module-asm-20261005.tar.gz.022.csv](i-module-asm-20261005.tar.gz.022.csv), [i-module-asm-20261005.tar.gz.023.csv](i-module-asm-20261005.tar.gz.023.csv), [i-module-asm-20261005.tar.gz.024.csv](i-module-asm-20261005.tar.gz.024.csv).
