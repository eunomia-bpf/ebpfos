# px3-nofault-store-permissions-20261010-01.tar.gz

Recorded 2026-10-10 from `results/px3-nofault-store-permissions-20261010-01.tar.gz`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/nofault-store-permissions/README.md](../../../experiments/proto/archive/native-abi/nofault-store-permissions/README.md):

> Raw: `results/px3-nofault-store-permissions-20261010-01/` retains compressed
> module/build/native disassembly, own BPF object, serial, verifier logs,
> admitted bytecode/JIT bytes and JIT disassembly, plus commands and summary.
> This README analyzes that run; its neighboring key CSV
> contains all 384 native and 384 compiled case records, mapping permissions,
> admission/size, recursion and final verdict (784 records, 113,362 bytes).
> The buffers and read values in each case record are the final sample of 16;
> aggregate error counters check every repetition. Raw remains retained.

Recorded command/input/tool observations:

- `px3-nofault-store-permissions-20261010-01/linux-console.log.gz`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-nofault-store-permissions-20261010-01/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `px3-nofault-store-permissions-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-nofault-store-permissions-20261010-01/linux-summary.txt.gz`: PX3_STOREPERM_DONE native_calls=6144 compiled_calls=6144 timer_calls=3072 native_faults=3072 failures=0
- `px3-nofault-store-permissions-20261010-01/build.log.gz`: 0000000000000781:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-nofault-store-permissions-20261010-01/linux-console.log.gz`: PX3_STOREPERM_ADMIT error=0
- `px3-nofault-store-permissions-20261010-01/linux-console.log.gz`: PX3_STOREPERM_MAPPING variant=0 length=1 readonly=0 mapped=1 same_pfn=1 ro_writable=0 rw_writable=1 wp=1 cpu=0 timeout=0 entry_depth=0 exit_depth=0
- `px3-nofault-store-permissions-20261010-01/linux-console.log.gz`: PX3_STOREPERM_MAPPING variant=0 length=1 readonly=1 mapped=1 same_pfn=1 ro_writable=0 rw_writable=1 wp=1 cpu=0 timeout=0 entry_depth=0 exit_depth=0
- `px3-nofault-store-permissions-20261010-01/guest-logs.tar.gz:kernel.log`: [    3.315633] busybox (74) used greatest stack depth: 13800 bytes left
- `px3-nofault-store-permissions-20261010-01/guest-logs.tar.gz:kernel.log`: [   13.916804] control (75) used greatest stack depth: 12616 bytes left
- `px3-nofault-store-permissions-20261010-01/guest-logs.tar.gz:reader.log`: processed 214 insns (limit 1000000) max_states_per_insn 1 total_states 11 peak_states 11 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 16 regular files and read 12 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-nofault-store-permissions-20261010-01/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-nofault-store-permissions-20261010-01.tar.gz.001.csv](px3-nofault-store-permissions-20261010-01.tar.gz.001.csv), [px3-nofault-store-permissions-20261010-01.tar.gz.002.csv](px3-nofault-store-permissions-20261010-01.tar.gz.002.csv).
