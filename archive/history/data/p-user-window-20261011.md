# p-user-window-20261011

Recorded 2026-10-10 from `results/p-user-window-20261011`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p user window 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-user-window-20261011/initial-window-registration-debug.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct 11 22:47:39 UTC 2026
- `p-user-window-20261011/initial-window-registration.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #1 SMP PREEMPT Sun Oct 11 22:47:39 UTC 2026

Observed results (source statements, including failed attempts):

- `p-user-window-20261011/initial-window-registration-debug.log`: VFS: Failed to pivot into new rootfs
- `p-user-window-20261011/host-controls-initial.log.gz`: AssertionError: ('source_ret', 2, 0)
- `p-user-window-20261011/initial-window-registration-debug.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-user-window-20261011/initial-window-registration-debug.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-user-window-20261011/host-controls-final/source_ret.requirements.log.gz`: error: unlowered x86 assembly: opcode=STAC; effect instruction requires its lowering: STAC in window_family
- `p-user-window-20261011/host-controls-final/real_call.requirements.log.gz`: error: unlowered x86 assembly: opcode=STAC; effect instruction requires its lowering: STAC in window_family
- `p-user-window-20261011/host-controls-final/close_only.requirements.log.gz`: error: unlowered x86 assembly: opcode=CLAC; effect instruction requires its lowering: CLAC in window_family

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 125 regular files and read 74 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-user-window-20261011.001.csv](p-user-window-20261011.001.csv).
