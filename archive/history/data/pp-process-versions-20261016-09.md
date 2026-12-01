# pp-process-versions-20261016-09

Recorded 2026-10-10 from `results/pp-process-versions-20261016-09`. Run date 2026-10-16 (name); workstream PP. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [archive/experiments/pp-process-versions/analysis.md](../../archive/experiments/pp-process-versions/analysis.md):

> Raw: `results/pp-process-versions-20261016-09/`; preceding failures and controls:
> `results/pp-process-versions-20261016-01/` through `-08/`, enumerated with their
> full paths in attempts.csv.
> Outcomes, process groups,
> costs, binding cost and
> unchanged RT instructions are the small extracts.
> Run `report.py --run RAW --out EXTRACTS` to regenerate the final guest tables.

Recorded command/input/tool observations:

- `pp-process-versions-20261016-09/clang-version.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `pp-process-versions-20261016-09/compiled/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `pp-process-versions-20261016-09/native/kernel.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `pp-process-versions-20261016-09/module-disassembly.log.gz`: c5e: R_X86_64_PLT32	__stack_chk_fail-0x4
- `pp-process-versions-20261016-09/deny-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-g", "-O2", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/usr/include/x86_64-linux-gnu", "-DSPLIT_RESULT=-22", "-c", "/workspaces/repository/archive/experiments/pp-process-versions/policy.bpf.c", "-o", "/workspaces/repository/.build/pp-process-versions-20261016/deny.o"], "rc": 0}
- `pp-process-versions-20261016-09/wrong-return-build.log.gz`: {"argv": ["clang-18", "-target", "bpf", "-g", "-O2", "-I", "/workspaces/repository/kernel/tools/lib", "-I", "/usr/include/x86_64-linux-gnu", "-DSPLIT_RESULT=-22", "-DRETURN_TYPE=long", "-c", "/workspaces/repository/archive/experiments/pp-process-versions/policy.bpf.c", "-o", "/workspaces/repository/.build/pp-process-versions-20261016/wrong-return.o"], "rc": 0}
- `pp-process-versions-20261016-09/native-serial.log.gz`: RT_COMPONENT_RESULTS_BEGIN
- `pp-process-versions-20261016-09/native/kernel.log.gz`: [    7.724113] busybox (78) used greatest stack depth: 13808 bytes left
- `pp-process-versions-20261016-09/native/kernel.log.gz`: [    8.305798] worker (82) used greatest stack depth: 13360 bytes left
- `pp-process-versions-20261016-09/native/kernel.log.gz`: [    8.307771] worker (85) used greatest stack depth: 13312 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 71 regular files and read 32 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- pp-process-versions-20261016-09/compiled/cases.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-process-versions-20261016-09/compiled/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-process-versions-20261016-09/compiled/costs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-process-versions-20261016-09/native/cases.csv.gz: some rows disagree with the table header; the CSV records the extent
- pp-process-versions-20261016-09/native/cases.csv.gz: no unambiguous named header; cells retained by position, column meanings need review
- pp-process-versions-20261016-09/native/costs.csv.gz: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [pp-process-versions-20261016-09.001.csv](pp-process-versions-20261016-09.001.csv).
