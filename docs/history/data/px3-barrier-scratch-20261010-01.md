# px3-barrier-scratch-20261010-01

Recorded 2026-10-10 from `results/px3-barrier-scratch-20261010-01`. Run date 2026-10-10 (name); lane PX3; stored allocation 69,632 bytes.

The existing committed analysis describes the experiment and its inputs:

From [experiments/proto/barrier-scratch-contention/README.md](../../../experiments/proto/barrier-scratch-contention/README.md):

> First run admitted but stopped before timing: guessed `component.data` differed from libbpf's `componen.data`. ELF-section `.data` lookup repaired setup; existing lesson. Failed raw retained; successful compressed raw includes sources/build, native/BPF/JIT disassembly/bytes, consoles, verifier/kernel archives, samples/summary.

Recorded command/input/tool observations:

- `px3-barrier-scratch-20261010-01/build.log.gz`: Ubuntu clang version 18.1.3 (1ubuntu1)
- `px3-barrier-scratch-20261010-01/native/linux-console.log.gz`: Booting from ROM...[    0.000000] Linux version 7.1.8-00269-gb809cfaaf37b-dirty (root@coder-9891a55a-31fa-4b48-941d-935bf61e004b-5c68db5ffd-kxdt5) (gcc (Ubuntu 13.3.0-6ubuntu2~24.04.1) 13.3.0, GNU ld (GNU Binutils for Ubuntu) 2.42) #63 SMP PREEMPT_DYNAMIC Sat Oct  3 23:25:12 UTC 2026

Observed results (source statements, including failed attempts):

- `px3-barrier-scratch-20261010-01/build.log.gz`: 0000000000000328:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-barrier-scratch-20261010-01/build.log.gz`: 00000000000008ed:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-barrier-scratch-20261010-01/native-disassembly.log.gz`: 0000000000000328:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-barrier-scratch-20261010-01/native-disassembly.log.gz`: 00000000000008ed:  R_X86_64_PLT32	__stack_chk_fail-0x4
- `px3-barrier-scratch-20261010-01/native/linux-summary.txt.gz`: PX3_EXIT=1

The extract contains 77 observation/field/table rows from 2 parsed structured files. These observations establish the recorded outputs for the named inputs; counts of log lines are not counts of independent experiments. Success tokens and process exits keep their original meaning and do not replace the workload oracle.

Current assessment: this retains the recorded result, not a rerun of today's compiler. Host builds and source checks are diagnostics; KVM execution requires actual guest evidence. The observations do not enlarge the original experiment's claim or establish whole-kernel boot, universal interleavings or a proof of semantic equivalence.

Inspection listed 8 regular files and read 7 selected text members. Images, IR, BTF and objects were not copied. Logs were streamed in full and selected key lines retain their source line numbers. They preserve key observations rather than large raw logs.

Identical selected lines within one log are stored once with occurrence count and first/last source-line coordinates. Repeated compiler diagnostics are not separate executions. The extract does not preserve the ordering of identical repetitions.

Reader inspection version: 8.

CSV extracts: [px3-barrier-scratch-20261010-01.001.csv](px3-barrier-scratch-20261010-01.001.csv).
