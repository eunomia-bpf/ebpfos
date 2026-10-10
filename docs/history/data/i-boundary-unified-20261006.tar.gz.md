# i-boundary-unified-20261006.tar.gz

Recorded 2026-10-10 from `results/i-boundary-unified-20261006.tar.gz`. Run date 2026-10-06 (name); lane I; stored allocation 18,042,880 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md](../../../docs/history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md):

> Raw exact compiler snapshots, commands, all root verdicts, object hashes,
> paired stage changes and both guest consoles are compressed under
> `results/i-boundary-unified-20261006.tar.gz` (**33,123 hash-verified files /
> 18,041,560 compressed bytes**). All **764** emitted objects are separately
> hash-verified in `results/i-boundary-unified-objects-20261006.tar.gz`
> (**205,372,699 compressed bytes**).
> Only the 21 admitted objects remain in the single reused active variant;
> completed source IR and guest files are retired. Focused address-value and
> stock memory-rejection evidence is independently archived in step 43.

Recorded command/input/tool observations:

- `i-boundary-unified-20261006/10876-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/i-module-asm/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/i-module-asm/unified/functions/10876/entry.bc -o /workspaces/repository/.build/i-module-asm/unified/functions/10876/entry-0.bc
- `i-boundary-unified-20261006/11468-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/i-module-asm/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/i-module-asm/unified/functions/11468/entry.bc -o /workspaces/repository/.build/i-module-asm/unified/functions/11468/entry-0.bc
- `i-boundary-unified-20261006/11469-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/i-module-asm/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/i-module-asm/unified/functions/11469/entry.bc -o /workspaces/repository/.build/i-module-asm/unified/functions/11469/entry-0.bc

Observed results (source statements, including failed attempts):

- `i-boundary-unified-20261006/10535-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `i-boundary-unified-20261006/10592-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `i-boundary-unified-20261006/10661-codegen.log`: error: kernel-src/kernel/events/core.c:14775:16: in function inherit_event void (ptr, ptr, ptr, ptr, ptr): 0x5be3628609d0: i64 = GlobalAddress<ptr @perf_event_alloc> 0, kernel-src/kernel/events/core.c:14775:16 too many arguments
- `i-boundary-unified-20261006.tar.gz:artifact-counts`: regular_files=33124
- `i-boundary-unified-20261006.tar.gz:artifact-counts`: member_bytes=52667018
- `i-boundary-unified-20261006.tar.gz:artifact-counts`: elf_headers.class_2_machine_62_type_3=18

The extract contains 186,420 observation/field/table rows from 1795 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 33,124 regular files and read 17,433 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- i-boundary-unified-20261006/candidate-sites.tsv: no unambiguous named header; cells retained by position, column meanings need review
- i-boundary-unified-20261006/paired-baseline/base-candidate-sites.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [i-boundary-unified-20261006.tar.gz.001.csv](i-boundary-unified-20261006.tar.gz.001.csv), [i-boundary-unified-20261006.tar.gz.002.csv](i-boundary-unified-20261006.tar.gz.002.csv), [i-boundary-unified-20261006.tar.gz.003.csv](i-boundary-unified-20261006.tar.gz.003.csv), [i-boundary-unified-20261006.tar.gz.004.csv](i-boundary-unified-20261006.tar.gz.004.csv), [i-boundary-unified-20261006.tar.gz.005.csv](i-boundary-unified-20261006.tar.gz.005.csv), [i-boundary-unified-20261006.tar.gz.006.csv](i-boundary-unified-20261006.tar.gz.006.csv), [i-boundary-unified-20261006.tar.gz.007.csv](i-boundary-unified-20261006.tar.gz.007.csv), [i-boundary-unified-20261006.tar.gz.008.csv](i-boundary-unified-20261006.tar.gz.008.csv), [i-boundary-unified-20261006.tar.gz.009.csv](i-boundary-unified-20261006.tar.gz.009.csv), [i-boundary-unified-20261006.tar.gz.010.csv](i-boundary-unified-20261006.tar.gz.010.csv), [i-boundary-unified-20261006.tar.gz.011.csv](i-boundary-unified-20261006.tar.gz.011.csv), [i-boundary-unified-20261006.tar.gz.012.csv](i-boundary-unified-20261006.tar.gz.012.csv), [i-boundary-unified-20261006.tar.gz.013.csv](i-boundary-unified-20261006.tar.gz.013.csv), [i-boundary-unified-20261006.tar.gz.014.csv](i-boundary-unified-20261006.tar.gz.014.csv), [i-boundary-unified-20261006.tar.gz.015.csv](i-boundary-unified-20261006.tar.gz.015.csv), [i-boundary-unified-20261006.tar.gz.016.csv](i-boundary-unified-20261006.tar.gz.016.csv), [i-boundary-unified-20261006.tar.gz.017.csv](i-boundary-unified-20261006.tar.gz.017.csv), [i-boundary-unified-20261006.tar.gz.018.csv](i-boundary-unified-20261006.tar.gz.018.csv), [i-boundary-unified-20261006.tar.gz.019.csv](i-boundary-unified-20261006.tar.gz.019.csv), [i-boundary-unified-20261006.tar.gz.020.csv](i-boundary-unified-20261006.tar.gz.020.csv), [i-boundary-unified-20261006.tar.gz.021.csv](i-boundary-unified-20261006.tar.gz.021.csv), [i-boundary-unified-20261006.tar.gz.022.csv](i-boundary-unified-20261006.tar.gz.022.csv), [i-boundary-unified-20261006.tar.gz.023.csv](i-boundary-unified-20261006.tar.gz.023.csv), [i-boundary-unified-20261006.tar.gz.024.csv](i-boundary-unified-20261006.tar.gz.024.csv).
