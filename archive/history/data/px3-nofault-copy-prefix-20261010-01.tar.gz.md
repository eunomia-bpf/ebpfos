# px3-nofault-copy-prefix-20261010-01.tar.gz

Recorded 2026-10-10 from `results/px3-nofault-copy-prefix-20261010-01.tar.gz`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/nofault-copy-prefix/README.md](../../../experiments/proto/archive/native-abi/nofault-copy-prefix/README.md):

> Raw: `results/px3-nofault-copy-prefix-20261010-01/` retains compressed build,
> module and native-copy disassembly, serial, verifier logs, own objects,
> admitted bytecode/JIT bytes and JIT disassembly. Key CSV
> contains all 600 native/compiled case records, full 32-byte destination
> snapshots, admission/size records and final verdicts (613 records, under 1 MB).
> Raw remains retained. A report label was corrected using the saved serial;
> the guest execution and measured source were unchanged.

Recorded command/input/tool observations:

- `px3-nofault-copy-prefix-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-nofault-copy-prefix-20261010-01/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `px3-nofault-copy-prefix-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-nofault-copy-prefix-20261010-01/linux-summary.txt.gz`: PX3_COPYPREFIX_DONE native_calls=4800 compiled_calls=4800 timer_calls=2400 native_faults=3008 compiled_faults=3008 differences=3008 prefix_calls=1472 prefix_bytes=16768 failures=0
- `px3-nofault-copy-prefix-20261010-01/build.log.gz`: 000000000000050a:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-nofault-copy-prefix-20261010-01/linux-console.log.gz`: PX3_COPYPREFIX_ADMIT length=8 error=0
- `px3-nofault-copy-prefix-20261010-01/linux-console.log.gz`: PX3_COPYPREFIX_MAPPING length=8 mapped=1 guard_unmapped=1 cpu=0 timeout=0 entry_depth=0 exit_depth=0
- `px3-nofault-copy-prefix-20261010-01/linux-console.log.gz`: PX3_COPYPREFIX_ADMIT length=15 error=0
- `px3-nofault-copy-prefix-20261010-01/guest-logs.tar.gz:kernel.log`: [    1.534500] busybox (70) used greatest stack depth: 13848 bytes left
- `px3-nofault-copy-prefix-20261010-01/guest-logs.tar.gz:kernel.log`: [    1.588470] busybox (75) used greatest stack depth: 13800 bytes left
- `px3-nofault-copy-prefix-20261010-01/guest-logs.tar.gz:kernel.log`: [   10.317995] control (76) used greatest stack depth: 12352 bytes left

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 28 regular files and read 18 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-nofault-copy-prefix-20261010-01/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-nofault-copy-prefix-20261010-01.tar.gz.001.csv](px3-nofault-copy-prefix-20261010-01.tar.gz.001.csv), [px3-nofault-copy-prefix-20261010-01.tar.gz.002.csv](px3-nofault-copy-prefix-20261010-01.tar.gz.002.csv).
