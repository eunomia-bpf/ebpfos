# proto-active-helper-close-20261011-01.tar.gz

Recorded 2026-10-10 from `results/proto-active-helper-close-20261011-01.tar.gz`. Run date 2026-10-11 (name); workstream PROTO. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/runtime/active-helper-close/README.md](../../../experiments/proto/archive/runtime/active-helper-close/README.md):

> Analysis, summary, cases,
> stock admission, guest status, and the
> updated destruction lesson.
> Raw: `results/proto-active-helper-close-20261011-01/`, compressed and untracked.
> The first build and both KVM guests succeeded.

Recorded command/input/tool observations:

- `proto-active-helper-close-20261011-01/bpf-compiler.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `proto-active-helper-close-20261011-01/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `proto-active-helper-close-20261011-01/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `proto-active-helper-close-20261011-01/native-disassembly.log.gz`: 19e: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-active-helper-close-20261011-01/native-disassembly.log.gz`: 411: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-active-helper-close-20261011-01/native-disassembly.log.gz`: 583: R_X86_64_PLT32	__stack_chk_fail-0x4
- `proto-active-helper-close-20261011-01/native/kernel.log.gz`: [    1.605156] x86/mm: Checked W+X mappings: passed, no W+X pages found.
- `proto-active-helper-close-20261011-01/native/kernel.log.gz`: [    1.626706] busybox (68) used greatest stack depth: 13840 bytes left
- `proto-active-helper-close-20261011-01/native/kernel.log.gz`: [    1.740099] busybox (73) used greatest stack depth: 13488 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 260 regular files and read 166 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- proto-active-helper-close-20261011-01/compiled/extension-0-8-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-close-20261011-01/compiled/extension-1-5-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-close-20261011-01/compiled/extension-1-0-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-close-20261011-01/compiled/extension-0-12-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-close-20261011-01/compiled/base-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-close-20261011-01/compiled/extension-1-15-admission.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-close-20261011-01/compiled/extension-0-15-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- proto-active-helper-close-20261011-01/compiled/extension-1-7-program.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

68 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [proto-active-helper-close-20261011-01.tar.gz.001.csv](proto-active-helper-close-20261011-01.tar.gz.001.csv).
