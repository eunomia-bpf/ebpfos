# r-unified-9ac-context-20261005.tar.gz

Recorded 2026-10-10 from `results/r-unified-9ac-context-20261005.tar.gz`. Run date 2026-10-05 (name); lane R; stored allocation 4,407,296 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/runtime-before-end-state/NATIVE-COHORT.md](../../../docs/history/runtime-before-end-state/NATIVE-COHORT.md):

> Raw completed evidence: `results/r-unified-9ac-source-context-20261006.tar.gz`.
> SHA `310029833e769303fb2771cce7b8c792b089c9dae64467c9d167f4234881e0df`;
> 34,472 file payloads and complete gzip stream verified. Objects: 755 files,
> 201,362,474 compressed bytes; immutable units: 970 files, 1,837,619,804 bytes.
> Superseded partial diagnostic: `results/r-unified-9ac-context-20261005.tar.gz`
> (SHA `921d126b84818a81ed1e2ab320fec872f7b46a4dace701a6b1f0905e0679be3c`).
> Final objects and immutable units remain as compressed payload-verified
> archives under `.build/r-9ac-route/unified/`; large IR and images stay out
> of results. Thin reports and verdicts are in `.build/r-9ac-route/round-metadata/`.

Recorded command/input/tool observations:

- `r-unified-9ac-context-20261005/12282-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-9ac-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/r-9ac-route/unified/functions/12282/entry.bc -o /workspaces/repository/.build/r-9ac-route/unified/functions/12282/entry-0.bc
- `r-unified-9ac-context-20261005/12283-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-9ac-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/r-9ac-route/unified/functions/12283/entry.bc -o /workspaces/repository/.build/r-9ac-route/unified/functions/12283/entry-0.bc
- `r-unified-9ac-context-20261005/12630-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-9ac-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/r-9ac-route/unified/functions/12630/entry.bc -o /workspaces/repository/.build/r-9ac-route/unified/functions/12630/entry-0.bc

Observed results (source statements, including failed attempts):

- `r-unified-9ac-context-20261005/1070-codegen.log`: error: kernel-src/arch/x86/kernel/sys_x86_64.c:89:9: in function __x64_sys_mmap void (ptr, ptr): 0x5ecb6bec1d20: i64 = GlobalAddress<ptr @ksys_mmap_pgoff> 0, kernel-src/arch/x86/kernel/sys_x86_64.c:89:9 @[ kernel-src/arch/x86/kernel/sys_x86_64.c:82:1 @[ kernel-src/arch/x86/kernel/sys_x86_64.c:82:1 ] ] too many arguments
- `r-unified-9ac-context-20261005/1072-codegen.log`: error: kernel-src/arch/x86/kernel/sys_x86_64.c:239:9: in function arch_get_unmapped_area_topdown void (ptr): 0x61ca36e18c40: i64 = GlobalAddress<ptr @arch_get_unmapped_area> 0, kernel-src/arch/x86/kernel/sys_x86_64.c:239:9 too many arguments
- `r-unified-9ac-context-20261005/11179-before-entry-0.log`: opt: /workspaces/repository/.build/r-9ac-route/unified/units/units/11179.bc: error: Invalid no_cfi record (Producer: 'LLVM18.1.3' Reader: 'LLVM 18.1.3')
- `r-unified-9ac-context-20261005/whole-0.log`: indirect_candidates	input_pass_values	3614	74	type
- `r-unified-9ac-context-20261005.tar.gz:artifact-counts`: regular_files=8155
- `r-unified-9ac-context-20261005.tar.gz:artifact-counts`: member_bytes=11698553

The extract contains 34,059 observation/field/table rows from 419 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: the observed outputs remain historical facts for this source/tool/image combination. Native/eBPF coexistence, native imports, bytecode rewriting and changed verifier semantics from this era are retired by [the current design](../../design.md). A result using those mechanisms is not current compiler admission or an eBPF kernel boot. No fresh execution or current-version equivalence is inferred here.

Inspection listed 8,155 regular files and read 4,287 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- r-unified-9ac-context-20261005/source-context-diagnostic/pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-unified-9ac-context-20261005.tar.gz.001.csv](r-unified-9ac-context-20261005.tar.gz.001.csv), [r-unified-9ac-context-20261005.tar.gz.002.csv](r-unified-9ac-context-20261005.tar.gz.002.csv), [r-unified-9ac-context-20261005.tar.gz.003.csv](r-unified-9ac-context-20261005.tar.gz.003.csv), [r-unified-9ac-context-20261005.tar.gz.004.csv](r-unified-9ac-context-20261005.tar.gz.004.csv), [r-unified-9ac-context-20261005.tar.gz.005.csv](r-unified-9ac-context-20261005.tar.gz.005.csv).
