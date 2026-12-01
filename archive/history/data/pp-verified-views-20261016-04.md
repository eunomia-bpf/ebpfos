# pp-verified-views-20261016-04

Recorded 2026-10-10 from `results/pp-verified-views-20261016-04`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

No committed document mentioning this exact run was found. The entry was inspected as a retained experiment artifact; its named subject is pp verified views 20261016 04. The commands, tables and diagnostics below define the recoverable scope.

Recorded command/input/tool observations:

- `pp-verified-views-20261016-04/clang-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `pp-verified-views-20261016-04/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `pp-verified-views-20261016-04/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `pp-verified-views-20261016-04/module-disassembly.log.gz`: 9a9: R_X86_64_PLT32	__stack_chk_fail-0x4
- `pp-verified-views-20261016-04/owner-disassembly.log.gz`: 65b: R_X86_64_PLT32	__stack_chk_fail-0x4
- `pp-verified-views-20261016-04/wrong-return-bytecode.log.gz`: {"argv": ["llvm-objdump-18", "-dr", "/workspaces/repository/.build/pp-verified-views-20261016/wrong-return.o"], "rc": 0}
- `pp-verified-views-20261016-04/wrong-return-bytecode.log.gz`: /workspaces/repository/.build/pp-verified-views-20261016/wrong-return.o:	file format elf64-bpf
- `pp-verified-views-20261016-04/worker-build.log.gz`: {"argv": ["gcc", "-O2", "-static", "/workspaces/repository/archive/experiments/pp-process-versions/process_worker.c", "-o", "/workspaces/repository/.build/pp-verified-views-20261016/worker"], "rc": 0}
- `pp-verified-views-20261016-04/native/kernel.log.gz`: [    3.258399] busybox (77) used greatest stack depth: 13808 bytes left
- `pp-verified-views-20261016-04/native/kernel.log.gz`: [    3.393750] process-worker (85) used greatest stack depth: 13328 bytes left
- `pp-verified-views-20261016-04/native/kernel.log.gz`: [    3.393787] process-worker (84) used greatest stack depth: 13320 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 169 regular files and read 62 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- pp-verified-views-20261016-04/compiled/manager-133.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-verified-views-20261016-04/compiled/manager-124.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-verified-views-20261016-04/compiled/manager-80.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-verified-views-20261016-04/compiled/cases.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-verified-views-20261016-04/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-verified-views-20261016-04/compiled/shared.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-verified-views-20261016-04/compiled/shared.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-verified-views-20261016-04/compiled/costs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

16 limitations in total; large-text/table limitations are recorded in the CSV. The displayed list is abbreviated.

CSV extracts: [pp-verified-views-20261016-04.001.csv](pp-verified-views-20261016-04.001.csv).
