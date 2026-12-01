# p-binding-target-bulk-20261014

Recorded 2026-10-10 from `results/p-binding-target-bulk-20261014`. Run date 2026-10-14 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/binding-target-bulk-20261014.md](../../../experiments/p-asm-files/binding-target-bulk-20261014.md):

> **245 declared / 186 registered / 59 unavailable**. WK handoff: `.build/p-binding-target-bulk-20261014/image`, bzImage SHA256 `b7928a4c3dfb088c08ea8a8c65cd9ee108feb51c6c9b922111396efc03709e3d`; kernel `e6c841aa0e8e2b0014bda500d5703645cdb7701f` pushed first. Source ABI checks reuse frozen WK `221458Z` prepared input and the checked type plugin from the preceding extern step. Admission/closure counts need WK's next image boundary.

Recorded command/input/tool observations:

- `p-binding-target-bulk-20261014/registration/initcalls.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026
- `p-binding-target-bulk-20261014/registration/kernel.log.gz`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #6 SMP PREEMPT Mon Oct 12 21:05:48 UTC 2026

Observed results (source statements, including failed attempts):

- `p-binding-target-bulk-20261014/thin-archive.log.gz`: llvm-ar-18: error: /workspaces/repository/.build/v-container-kernel-check-20261012/init/main.o: No such file or directory
- `p-binding-target-bulk-20261014/image-build-console.log.gz`: RuntimeError: llvm-ar-18: error: /workspaces/repository/.build/v-container-kernel-check-20261012/init/main.o: No such file or directory
- `p-binding-target-bulk-20261014/image-build-console.log.gz`: raise RuntimeError(result.stderr.decode(errors="replace")[-2000:])
- `p-binding-target-bulk-20261014/final-build/linux-final-link.log.gz`: removed VAR 24109 TRACE_SYSTEM____GFP_NOFAIL_BIT .init.data offset=549272 size=8 source_size=8 matches=0
- `p-binding-target-bulk-20261014/final-build/linux-final-link.log.gz`: kept 59052 types; removed 578 invalid allocation descriptions
- `p-binding-target-bulk-20261014/final-build/linux-zoffset-symbols.log.gz`: 00000000002d6260 t error

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 111 regular files and read 89 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-binding-target-bulk-20261014/member-matches.tsv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [p-binding-target-bulk-20261014.001.csv](p-binding-target-bulk-20261014.001.csv).
