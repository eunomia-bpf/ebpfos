# p-rdmsr-unchecked-20261011

Recorded 2026-10-10 from `results/p-rdmsr-unchecked-20261011`. Run date 2026-10-11 (name); workstream P. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is p rdmsr unchecked 20261011. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `p-rdmsr-unchecked-20261011/family/native-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #3 SMP PREEMPT Sun Oct 11 23:11:10 UTC 2026
- `p-rdmsr-unchecked-20261011/family-final/native-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Sun Oct 11 23:22:17 UTC 2026
- `p-rdmsr-unchecked-20261011/family-final/bpf-kernel.log`: Linux version 7.1.8 (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-56cc4bfb9c-ndtcv) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) #4 SMP PREEMPT Sun Oct 11 23:22:17 UTC 2026

Observed results (source statements, including failed attempts):

- `p-rdmsr-unchecked-20261011/kernel-build.log`: ld.lld-18: error: duplicate symbol: write_closure_driver
- `p-rdmsr-unchecked-20261011/kernel-build.log`: ld.lld-18: error: duplicate symbol: closure_answer
- `p-rdmsr-unchecked-20261011/kernel-build-final.log`: Kernel: arch/x86/boot/bzImage is ready  (#4)
- `p-rdmsr-unchecked-20261011/family-final/bpf-kernel.log`: ACPI Error: Could not remove SCI handler (20251212/evmisc-251)
- `p-rdmsr-unchecked-20261011/family-final/bpf-kernel.log`: unchecked MSR access error: RDMSR from 0xdeadbeef at rIP: 0xffffffffa00000c2 (bpf_prog_61a7d6e61c609075_write_closure_driver+0xb6/0x140)
- `p-rdmsr-unchecked-20261011/family-final/bpf-verifier.log`: processed 328 insns (limit 1000000) max_states_per_insn 3 total_states 24 peak_states 24 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 75 regular files and read 49 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

CSV extracts: [p-rdmsr-unchecked-20261011.001.csv](p-rdmsr-unchecked-20261011.001.csv).
