# px3-private-stack-entry-20261010-01

Recorded 2026-10-10 from `results/px3-private-stack-entry-20261010-01`. Run date 2026-10-10 (name); workstream PX3; stored allocation 12,288 bytes.

The existing committed analysis describes the experiment and its inputs:

From [docs/lessons/bare-tracepoint-name-suffix.md](../../../docs/lessons/bare-tracepoint-name-suffix.md):

> The private-stack entry prototype
> on 2026-10-10 initially declared a module's bare hooks with
> `DECLARE_TRACE(px3_private_task, ...)` and called `trace_px3_private_task`.
> GCC Kbuild rejected the call as an implicit declaration, suggesting
> `trace_px3_private_task_tp`. The compressed build failure is retained under
> `results/px3-private-stack-entry-20261010-01/`; no guest execution occurred
> in that attempt.
> c5596337
> records GCC 13.3.0 Kbuild for Linux
> `7.1.8-00269-gb809cfaaf37b-dirty` #63 and the later four-vCPU KVM run.

No explicit invocation was recovered from the selected text; the existing analysis and member names identify inputs where available. Tool/image identity is unknown unless present in the CSV.

Observed results (source statements, including failed attempts):

- `px3-private-stack-entry-20261010-01/build.log.gz`: probe.c:49:3: error: implicit declaration of function ‘trace_px3_private_task’; did you mean ‘trace_px3_private_task_tp’? [-Werror=implicit-function-declaration]
- `px3-private-stack-entry-20261010-01/build.log.gz`: probe.c:51:3: error: implicit declaration of function ‘trace_px3_private_timer’; did you mean ‘trace_px3_private_timer_tp’? [-Werror=implicit-function-declaration]
- `px3-private-stack-entry-20261010-01/build.log.gz`: make[3]: *** [/workspaces/repository/kernel/scripts/Makefile.build:289: probe.o] Error 1
- `px3-private-stack-entry-20261010-01/build.log.gz`: make: *** [Makefile:248: __sub-make] Error 2
- `px3-private-stack-entry-20261010-01:artifact-counts`: regular_files=2
- `px3-private-stack-entry-20261010-01:artifact-counts`: member_bytes=627

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 2 regular files and read 3 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 9.

Table format revision: 2.

This review streamed the retained raw again after the reader correction. It replaces the earlier bounded extract; the earlier report remains in Git history. Any adjacent header-audit CSV records the correction to that earlier extract, not a loss of the raw reread performed here.

CSV extracts: [px3-private-stack-entry-20261010-01.001.csv](px3-private-stack-entry-20261010-01.001.csv).
