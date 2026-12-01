# px3-nested-pagefault-scopes-20261010-02.tar.gz

Recorded 2026-10-10 from `results/px3-nested-pagefault-scopes-20261010-02.tar.gz`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/nested-pagefault-scopes/README.md](../../../experiments/proto/archive/native-abi/nested-pagefault-scopes/README.md):

> Raw: `results/px3-nested-pagefault-scopes-20261010-01/` (failed native oracle)
> and `results/px3-nested-pagefault-scopes-20261010-02/` (corrected oracle).
> Both retain compressed serial, build, verifier, object and machine evidence;
> run 02 also retains its native module and native-copy disassembly in the build
> log. Key CSV contains both runs' complete case records and
> verdicts. Raw remains retained.

Recorded command/input/tool observations:

- `px3-nested-pagefault-scopes-20261010-02/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-nested-pagefault-scopes-20261010-02/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `px3-nested-pagefault-scopes-20261010-02/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-nested-pagefault-scopes-20261010-02/linux-summary.txt.gz`: PX3_PFSCOPE_DONE calls=3072 timer_calls=768 native_faults=768 compiled_faults=1536 failures=0
- `px3-nested-pagefault-scopes-20261010-02/build.log.gz`: 0000000000000110:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-nested-pagefault-scopes-20261010-02/linux-console.log.gz`: PX3_PFSCOPE_ADMIT name=typed error=0
- `px3-nested-pagefault-scopes-20261010-02/linux-console.log.gz`: PX3_PFSCOPE_ADMIT name=helper error=0
- `px3-nested-pagefault-scopes-20261010-02/linux-console.log.gz`: PX3_PFSCOPE_MAPPING mapped=1 guard_unmapped=1 cpu=0 timeout=0 entry_depth=0 exit_depth=0
- `px3-nested-pagefault-scopes-20261010-02/guest-logs.tar.gz:kernel.log`: [    3.971260] busybox (71) used greatest stack depth: 13688 bytes left
- `px3-nested-pagefault-scopes-20261010-02/guest-logs.tar.gz:kernel.log`: [    4.835061] control (77) used greatest stack depth: 12408 bytes left
- `px3-nested-pagefault-scopes-20261010-02/guest-logs.tar.gz:typed.log`: processed 256 insns (limit 1000000) max_states_per_insn 1 total_states 12 peak_states 12 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 22 regular files and read 15 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-nested-pagefault-scopes-20261010-02/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-nested-pagefault-scopes-20261010-02.tar.gz.001.csv](px3-nested-pagefault-scopes-20261010-02.tar.gz.001.csv).
