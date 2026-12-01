# p-runtime-capture-20261012

Recorded 2026-10-10 from `results/p-runtime-capture-20261012`. Run date 2026-10-12 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p runtime capture 20261012. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-runtime-capture-20261012/differential-v2/native-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #18 SMP PREEMPT Mon Oct 12 15:56:04 UTC 2026
- `p-runtime-capture-20261012/differential-v2/bpf-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #28 SMP PREEMPT Mon Oct 12 13:06:13 UTC 2026
- `p-runtime-capture-20261012/differential-v1/native-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #17 SMP PREEMPT Mon Oct 12 15:47:19 UTC 2026

Observed results (source statements, including failed attempts):

- `p-runtime-capture-20261012/native-build-v2.log`: WARNING: modpost: vmlinux: section mismatch in reference: write_closure_driver+0x60 (section: .text.write_closure_driver) -> capture (section: .init.text)
- `p-runtime-capture-20261012/native-build-v2.log`: WARNING: modpost: vmlinux: section mismatch in reference: write_closure_driver+0xc2 (section: .text.write_closure_driver) -> capture (section: .init.text)
- `p-runtime-capture-20261012/controls-v1.log`: PASS 11 boot capture and MC refusal controls
- `p-runtime-capture-20261012/differential-v1/bpf-kernel.log`: ACPI Error: AE_BAD_PARAMETER, During Region initialization (20251212/tbxfload-52)
- `p-runtime-capture-20261012/differential-v1/bpf-kernel.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-runtime-capture-20261012/differential-v1/bpf-verifier.log`: processed 99 insns (limit 1000000) max_states_per_insn 0 total_states 4 peak_states 4 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 238 regular files and read 113 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-runtime-capture-20261012.001.csv](p-runtime-capture-20261012.001.csv).
