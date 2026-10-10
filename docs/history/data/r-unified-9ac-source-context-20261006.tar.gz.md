# r-unified-9ac-source-context-20261006.tar.gz

Recorded 2026-10-10 from `results/r-unified-9ac-source-context-20261006.tar.gz`. Run date 2026-10-06 (name); lane R; stored allocation 16,154,624 bytes.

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

- `r-unified-9ac-source-context-20261006/10877-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-9ac-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/r-9ac-route/unified/functions/10877/entry.bc -o /workspaces/repository/.build/r-9ac-route/unified/functions/10877/entry-0.bc
- `r-unified-9ac-source-context-20261006/11469-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-9ac-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/r-9ac-route/unified/functions/11469/entry.bc -o /workspaces/repository/.build/r-9ac-route/unified/functions/11469/entry-0.bc
- `r-unified-9ac-source-context-20261006/11470-entry-0.log`: 0.	Program arguments: opt -load-pass-plugin=/workspaces/repository/.build/r-9ac-route/compiler/route_publish.so -passes=ebpfos-route-publish-entry,verify /workspaces/repository/.build/r-9ac-route/unified/functions/11470/entry.bc -o /workspaces/repository/.build/r-9ac-route/unified/functions/11470/entry-0.bc

Observed results (source statements, including failed attempts):

- `r-unified-9ac-source-context-20261006/10536-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `r-unified-9ac-source-context-20261006/10593-codegen.log`: <inline asm>:1:2: error: invalid register/token name
- `r-unified-9ac-source-context-20261006/10662-codegen.log`: error: kernel-src/kernel/events/core.c:14775:16: in function inherit_event void (ptr, ptr, ptr, ptr, ptr): 0x5dc6ccf51890: i64 = GlobalAddress<ptr @perf_event_alloc> 0, kernel-src/kernel/events/core.c:14775:16 too many arguments
- `r-unified-9ac-source-context-20261006/summary.json`: failures.lower=3
- `r-unified-9ac-source-context-20261006.tar.gz:artifact-counts`: regular_files=34472
- `r-unified-9ac-source-context-20261006.tar.gz:artifact-counts`: member_bytes=40874874

The extract contains 134,053 observation/field/table rows from 1764 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 34,472 regular files and read 18,120 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Reader inspection version: 9.

Extraction limitations; raw is retained for further review:

- r-unified-9ac-source-context-20261006/context-pairs.tsv: no unambiguous named header; cells retained by position, column meanings need review

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [r-unified-9ac-source-context-20261006.tar.gz.001.csv](r-unified-9ac-source-context-20261006.tar.gz.001.csv), [r-unified-9ac-source-context-20261006.tar.gz.002.csv](r-unified-9ac-source-context-20261006.tar.gz.002.csv), [r-unified-9ac-source-context-20261006.tar.gz.003.csv](r-unified-9ac-source-context-20261006.tar.gz.003.csv), [r-unified-9ac-source-context-20261006.tar.gz.004.csv](r-unified-9ac-source-context-20261006.tar.gz.004.csv), [r-unified-9ac-source-context-20261006.tar.gz.005.csv](r-unified-9ac-source-context-20261006.tar.gz.005.csv), [r-unified-9ac-source-context-20261006.tar.gz.006.csv](r-unified-9ac-source-context-20261006.tar.gz.006.csv), [r-unified-9ac-source-context-20261006.tar.gz.007.csv](r-unified-9ac-source-context-20261006.tar.gz.007.csv), [r-unified-9ac-source-context-20261006.tar.gz.008.csv](r-unified-9ac-source-context-20261006.tar.gz.008.csv), [r-unified-9ac-source-context-20261006.tar.gz.009.csv](r-unified-9ac-source-context-20261006.tar.gz.009.csv), [r-unified-9ac-source-context-20261006.tar.gz.010.csv](r-unified-9ac-source-context-20261006.tar.gz.010.csv), [r-unified-9ac-source-context-20261006.tar.gz.011.csv](r-unified-9ac-source-context-20261006.tar.gz.011.csv), [r-unified-9ac-source-context-20261006.tar.gz.012.csv](r-unified-9ac-source-context-20261006.tar.gz.012.csv), [r-unified-9ac-source-context-20261006.tar.gz.013.csv](r-unified-9ac-source-context-20261006.tar.gz.013.csv), [r-unified-9ac-source-context-20261006.tar.gz.014.csv](r-unified-9ac-source-context-20261006.tar.gz.014.csv), [r-unified-9ac-source-context-20261006.tar.gz.015.csv](r-unified-9ac-source-context-20261006.tar.gz.015.csv), [r-unified-9ac-source-context-20261006.tar.gz.016.csv](r-unified-9ac-source-context-20261006.tar.gz.016.csv), [r-unified-9ac-source-context-20261006.tar.gz.017.csv](r-unified-9ac-source-context-20261006.tar.gz.017.csv), [r-unified-9ac-source-context-20261006.tar.gz.018.csv](r-unified-9ac-source-context-20261006.tar.gz.018.csv), [r-unified-9ac-source-context-20261006.tar.gz.019.csv](r-unified-9ac-source-context-20261006.tar.gz.019.csv).
