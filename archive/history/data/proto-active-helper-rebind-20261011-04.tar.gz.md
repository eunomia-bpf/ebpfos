# proto-active-helper-rebind-20261011-04.tar.gz

Recorded 2026-10-10 from `results/proto-active-helper-rebind-20261011-04.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/active-helper-rebind/analysis.md](../../../experiments/proto/archive/runtime/active-helper-rebind/analysis.md):

> The final run is `results/proto-active-helper-rebind-20261011-04/`. Native
> Linux and compiled BPF ran in separate KVM boots, with four CPUs and 1 GiB
> each. CPU 0 runs one caller, CPU 1 changes the helper. IRQs remain enabled so
> stock text patching can complete its CPU rendezvous; the caller holds RCU and
> cannot migrate. A test-only kfunc supplies a bounded pause, with a ten-second
> timeout. No image, verifier, JIT or budget was modified for this experiment.

Recorded command/input/tool observations:

- `proto-active-helper-rebind-20261011-04/bpf-compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-active-helper-rebind-20261011-04/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-active-helper-rebind-20261011-04/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-active-helper-rebind-20261011-04/native-disassembly.log.gz`: 253: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-active-helper-rebind-20261011-04/native-disassembly.log.gz`: 4c1: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-active-helper-rebind-20261011-04/compiled/extension-verifier.log.gz`: processed 8 insns (limit 1000000) max_states_per_insn 0 total_states 0 peak_states 0 mark_read 0
- `proto-active-helper-rebind-20261011-04/native/kernel.log.gz`: [    0.604819] busybox (70) used greatest stack depth: 13848 bytes left
- `proto-active-helper-rebind-20261011-04/native/kernel.log.gz`: [    0.625746] busybox (75) used greatest stack depth: 13800 bytes left
- `proto-active-helper-rebind-20261011-04/native/kernel.log.gz`: [    0.638785] control (77) used greatest stack depth: 13688 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 73 regular files and read 42 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-active-helper-rebind-20261011-04/compiled/base-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-rebind-20261011-04/compiled/publication.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-rebind-20261011-04/compiled/extension-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-rebind-20261011-04/compiled/base-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-rebind-20261011-04/compiled/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-rebind-20261011-04/compiled/extension-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-rebind-20261011-04/native/publication.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-rebind-20261011-04/native/verdict.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [proto-active-helper-rebind-20261011-04.tar.gz.001.csv](proto-active-helper-rebind-20261011-04.tar.gz.001.csv).
