# px3-fault-conditional-store-20261010-01.tar.gz

Recorded 2026-10-10 from `results/px3-fault-conditional-store-20261010-01.tar.gz`. Run date 2026-10-10 (name); workstream PX3. Storage and raw availability are recorded in the [inventory](INDEX.md).

The existing committed document records experiment context and inputs:

From [experiments/proto/archive/native-abi/fault-conditional-store/README.md](../../../experiments/proto/archive/native-abi/fault-conditional-store/README.md):

> Raw: `results/px3-fault-conditional-store-20261010-01/` contains compressed
> build/object disassembly, serial, verifier logs, own objects, admitted
> machine bytes and JIT disassembly. The committed
> CSV extract retains admission, sizes and every native
> and compiled count/value/status record. Measured negative controls had zero unexpected errors.

Recorded command/input/tool observations:

- `px3-fault-conditional-store-20261010-01/linux-console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026
- `px3-fault-conditional-store-20261010-01/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `px3-fault-conditional-store-20261010-01/guest-logs.tar.gz:kernel.log`: [    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-fault-conditional-store-20261010-01/linux-console.log.gz`: PX3_STORE_MAPPING mapped=1 guard_unmapped=1 native_failures=0
- `px3-fault-conditional-store-20261010-01/linux-summary.txt.gz`: PX3_STORE_MAPPING mapped=1 guard_unmapped=1 native_failures=0
- `px3-fault-conditional-store-20261010-01/linux-console.log.gz`: PX3_STORE_ADMIT name=status error=0
- `px3-fault-conditional-store-20261010-01/linux-console.log.gz`: PX3_STORE_ADMIT name=admitted error=0
- `px3-fault-conditional-store-20261010-01/linux-console.log.gz`: PX3_STORE_PROGRAM name=admitted insns=38 jit_bytes=209
- `px3-fault-conditional-store-20261010-01/guest-logs.tar.gz:status.log`: processed 52 insns (limit 1000000) max_states_per_insn 0 total_states 3 peak_states 3 mark_read 0
- `px3-fault-conditional-store-20261010-01/guest-logs.tar.gz:unchanged.log`: processed 58 insns (limit 1000000) max_states_per_insn 0 total_states 4 peak_states 4 mark_read 0
- `px3-fault-conditional-store-20261010-01/guest-logs.tar.gz:zero.log`: processed 57 insns (limit 1000000) max_states_per_insn 0 total_states 4 peak_states 4 mark_read 0

The linked CSV extracts retain observations, fields and table summaries. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 35 regular files and read 20 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Stored artifact counts and ELF header classifications are build/input diagnostics. They do not establish stock admission or guest execution; missing invocation and outcome logs remain missing. No object instructions, images or canonical input bytes were copied.

Key-data format revision: 2.

Reader inspection version: 11.

Table format revision: 2.

Extraction limitations (current raw availability is recorded in the inventory):

- px3-fault-conditional-store-20261010-01/measurements.csv: no unambiguous named header; cells retained by position, column meanings need review

CSV extracts: [px3-fault-conditional-store-20261010-01.tar.gz.001.csv](px3-fault-conditional-store-20261010-01.tar.gz.001.csv).
