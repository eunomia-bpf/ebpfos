# p-configured-handoff-20261010.tar.gz

Recorded 2026-10-10 from `results/p-configured-handoff-20261010.tar.gz`. Run date 2026-10-10 (name); lane P. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/p-asm-files/BATCH.md](../../../experiments/p-asm-files/BATCH.md):

> Configured-input CSV, raw
> `results/p-configured-handoff-20261010.tar.gz` (expanded run
> `results/p-configured-handoff-20261010/`): LLVM 18.1.3, frozen WK `162136`
> backend stages, current coherent MC plugins, canonical inputs read in place.
> Only four affected originals received backend/load checks. `sized_strscpy`
> now stops at nullable-pointer arithmetic; both unaligned siphash bodies stop
> at reference-type sizing; `full_name_hash` stops at its MOV64 KOperation call
> without a terminating diagnostic. No original body execution or full-run gain.
> Latest completed replay has no P-owned admission loss.

Recorded command/input/tool observations:

- `p-configured-handoff-20261010/probe-btf-kvm.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sat Oct 10 17:39:28 UTC 2026
- `p-configured-handoff-20261010/probe-standard-kvm.log`: Linux version 7.1.8+ (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #2 SMP PREEMPT Sat Oct 10 17:50:43 UTC 2026

Observed results (source statements, including failed attempts):

- `p-configured-handoff-20261010/configured-report.json`: failure_clusters.call requires a linked scalar C register ABI=1
- `p-configured-handoff-20261010/configured-report.json`: failure_clusters.exception recovery required at offset 3: type/data 1, fixup section .entry.text offset 5196=1
- `p-configured-handoff-20261010/configured-report.json`: failure_clusters.function reads incoming state not bound by its caller ABI: unbound.register.2=1
- `p-configured-handoff-20261010/image-build.log`: ED/workspaces/repository/kernel/include/linux/compiler-context-analysis.hR_:R1168((:_l35To:-c >aIn file included from note: ll/workspaces/repository/kernel/arch/x86/boot/compressed/error.cexpanded from macro '__acquires_ctx_lock'o_:
- `p-configured-handoff-20261010/image-build.log`: Kernel: arch/x86/boot/bzImage is ready  (#1)
- `p-configured-handoff-20261010/loader-selection-check.json`: passed=true

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 306 regular files and read 194 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- p-configured-handoff-20261010/check-standard.log: text exceeded the reader limit; its size is recorded in the CSV

CSV extracts: [p-configured-handoff-20261010.tar.gz.001.csv](p-configured-handoff-20261010.tar.gz.001.csv), [p-configured-handoff-20261010.tar.gz.002.csv](p-configured-handoff-20261010.tar.gz.002.csv).
